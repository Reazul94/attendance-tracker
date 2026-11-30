"""SQLite persistence layer, automatic daily backups, undo, and PIN hashing."""

from __future__ import annotations

import hashlib
import json
import os
import secrets
import shutil
import sqlite3
from pathlib import Path
from typing import Any, Optional

from app.holidays import default_holidays
from app.logic import ALL_DATES, get_dhaka_today
from app.models import AppSettings, DailyEntry, HolidayItem

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BASE_DIR / "attendx.db"
BACKUP_DIR = BASE_DIR / "backups"


class Database:
    """Thread-safe SQLite wrapper for AttendX."""

    def __init__(self, db_path: Path = DEFAULT_DB_PATH) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()
        self._seed_defaults()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS holidays (
                    id TEXT PRIMARY KEY,
                    base_date TEXT NOT NULL,
                    name_en TEXT NOT NULL,
                    name_bn TEXT NOT NULL,
                    category TEXT NOT NULL,
                    moon_group TEXT,
                    enabled INTEGER NOT NULL DEFAULT 1,
                    custom INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS entries (
                    date TEXT PRIMARY KEY,
                    entry_time TEXT NOT NULL DEFAULT '',
                    out_time TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT '',
                    reason TEXT NOT NULL DEFAULT '',
                    notes TEXT NOT NULL DEFAULT '',
                    updated_at TEXT NOT NULL DEFAULT ''
                );
                CREATE TABLE IF NOT EXISTS undo_stack (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    snapshot TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS qr_tokens (
                    token TEXT PRIMARY KEY,
                    expires_at REAL NOT NULL,
                    used INTEGER NOT NULL DEFAULT 0
                );
                """
            )

    def _seed_defaults(self) -> None:
        with self._connect() as conn:
            # Ensure 365 daily rows exist
            existing_dates = {
                row["date"] for row in conn.execute("SELECT date FROM entries").fetchall()
            }
            missing = [(d,) for d in ALL_DATES if d not in existing_dates]
            if missing:
                conn.executemany(
                    "INSERT OR IGNORE INTO entries (date) VALUES (?)", missing
                )

            # Seed default holidays if empty
            cnt = conn.execute("SELECT COUNT(*) AS c FROM holidays").fetchone()["c"]
            if cnt == 0:
                for h in default_holidays():
                    conn.execute(
                        """
                        INSERT INTO holidays (id, base_date, name_en, name_bn, category, moon_group, enabled, custom)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (h.id, h.base_date, h.name_en, h.name_bn, h.category, h.moon_group, int(h.enabled), int(h.custom)),
                    )

            # Seed qr_secret if missing
            row = conn.execute("SELECT value FROM settings WHERE key='qr_secret'").fetchone()
            if not row or not json.loads(row["value"]):
                secret = secrets.token_urlsafe(12)
                conn.execute(
                    "INSERT OR REPLACE INTO settings (key, value) VALUES ('qr_secret', ?)",
                    (json.dumps(secret),),
                )

    def get_settings(self) -> AppSettings:
        """Load AppSettings from SQLite."""
        s = AppSettings()
        with self._connect() as conn:
            rows = conn.execute("SELECT key, value FROM settings").fetchall()
        data = {r["key"]: json.loads(r["value"]) for r in rows}
        for field_name in s.__dataclass_fields__:
            if field_name in data:
                setattr(s, field_name, data[field_name])
        return s

    def save_settings(self, settings: AppSettings) -> None:
        """Persist AppSettings to SQLite."""
        with self._connect() as conn:
            for field_name in settings.__dataclass_fields__:
                val = getattr(settings, field_name)
                conn.execute(
                    "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
                    (field_name, json.dumps(val)),
                )

    def get_holidays(self) -> list[HolidayItem]:
        """Return all holidays ordered by base_date."""
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM holidays ORDER BY base_date ASC").fetchall()
        return [
            HolidayItem(
                id=r["id"],
                base_date=r["base_date"],
                name_en=r["name_en"],
                name_bn=r["name_bn"],
                category=r["category"],
                moon_group=r["moon_group"],
                enabled=bool(r["enabled"]),
                custom=bool(r["custom"]),
            )
            for r in rows
        ]

    def upsert_holiday(self, h: HolidayItem) -> None:
        """Insert or update a holiday."""
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO holidays (id, base_date, name_en, name_bn, category, moon_group, enabled, custom)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (h.id, h.base_date, h.name_en, h.name_bn, h.category, h.moon_group, int(h.enabled), int(h.custom)),
            )

    def delete_holiday(self, holiday_id: str) -> None:
        """Delete a custom holiday by ID."""
        with self._connect() as conn:
            conn.execute("DELETE FROM holidays WHERE id = ? AND custom = 1", (holiday_id,))

    def get_entries_map(self) -> dict[str, DailyEntry]:
        """Return all daily entries keyed by YYYY-MM-DD."""
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM entries ORDER BY date ASC").fetchall()
        return {
            r["date"]: DailyEntry(
                date=r["date"],
                entry_time=r["entry_time"],
                out_time=r["out_time"],
                status=r["status"],
                reason=r["reason"],
                notes=r["notes"],
            )
            for r in rows
        }

    def save_entry(self, entry: DailyEntry, record_undo: bool = True) -> None:
        """Save a single DailyEntry to SQLite."""
        if record_undo:
            self.push_undo()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO entries (date, entry_time, out_time, status, reason, notes, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    entry.date,
                    entry.entry_time,
                    entry.out_time,
                    entry.status,
                    entry.reason,
                    entry.notes,
                    get_dhaka_today(),
                ),
            )

    def bulk_save_entries(self, entries: list[DailyEntry], record_undo: bool = True) -> None:
        """Save multiple DailyEntry rows atomically."""
        if record_undo:
            self.push_undo()
        today = get_dhaka_today()
        with self._connect() as conn:
            conn.executemany(
                """
                INSERT OR REPLACE INTO entries (date, entry_time, out_time, status, reason, notes, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                [(e.date, e.entry_time, e.out_time, e.status, e.reason, e.notes, today) for e in entries],
            )

    def push_undo(self) -> None:
        """Store a single-level snapshot for Undo."""
        snap = self.export_snapshot()
        with self._connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO undo_stack (id, snapshot) VALUES (1, ?)",
                (json.dumps(snap),),
            )

    def has_undo(self) -> bool:
        """Return True if an undo snapshot exists."""
        with self._connect() as conn:
            row = conn.execute("SELECT 1 FROM undo_stack WHERE id = 1").fetchone()
        return row is not None

    def pop_undo(self) -> bool:
        """Restore the last undo snapshot and clear it."""
        with self._connect() as conn:
            row = conn.execute("SELECT snapshot FROM undo_stack WHERE id = 1").fetchone()
            if not row:
                return False
            snap = json.loads(row["snapshot"])
            conn.execute("DELETE FROM undo_stack WHERE id = 1")
        self.import_snapshot(snap, record_undo=False)
        return True

    def export_snapshot(self) -> dict[str, Any]:
        """Export full state as a versioned dict."""
        s = self.get_settings()
        hols = self.get_holidays()
        entries = self.get_entries_map()
        return {
            "schema_version": 2,
            "settings": {k: getattr(s, k) for k in s.__dataclass_fields__},
            "holidays": [
                {
                    "id": h.id,
                    "base_date": h.base_date,
                    "name_en": h.name_en,
                    "name_bn": h.name_bn,
                    "category": h.category,
                    "moon_group": h.moon_group,
                    "enabled": h.enabled,
                    "custom": h.custom,
                }
                for h in hols
            ],
            "entries": {
                d: {
                    "entry_time": e.entry_time,
                    "out_time": e.out_time,
                    "status": e.status,
                    "reason": e.reason,
                    "notes": e.notes,
                }
                for d, e in entries.items()
                if e.entry_time or e.out_time or e.status or e.reason or e.notes
            },
        }

    def import_snapshot(self, data: dict[str, Any], record_undo: bool = True) -> None:
        """Validate and restore a full JSON snapshot."""
        if not isinstance(data, dict) or "entries" not in data:
            raise ValueError("Invalid backup file: missing 'entries'.")
        if record_undo:
            self.push_undo()

        s_dict = data.get("settings", {})
        s = AppSettings()
        for k in s.__dataclass_fields__:
            if k in s_dict:
                setattr(s, k, s_dict[k])
        if not s.qr_secret:
            s.qr_secret = secrets.token_urlsafe(12)
        self.save_settings(s)

        hols = data.get("holidays")
        if isinstance(hols, list) and hols:
            with self._connect() as conn:
                conn.execute("DELETE FROM holidays")
                for h in hols:
                    conn.execute(
                        """
                        INSERT INTO holidays (id, base_date, name_en, name_bn, category, moon_group, enabled, custom)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            h["id"],
                            h["base_date"],
                            h.get("name_en", h.get("name", "")),
                            h.get("name_bn", h.get("name_en", h.get("name", ""))),
                            h.get("category", "Fixed Govt Holiday"),
                            h.get("moon_group"),
                            int(h.get("enabled", True)),
                            int(h.get("custom", False)),
                        ),
                    )

        raw_entries = data.get("entries", {})
        with self._connect() as conn:
            conn.execute(
                "UPDATE entries SET entry_time='', out_time='', status='', reason='', notes=''"
            )
            for d, vals in raw_entries.items():
                if d in ALL_DATES and isinstance(vals, dict):
                    conn.execute(
                        """
                        INSERT OR REPLACE INTO entries (date, entry_time, out_time, status, reason, notes, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            d,
                            vals.get("entry_time", vals.get("entry", "")),
                            vals.get("out_time", vals.get("out", "")),
                            vals.get("status", ""),
                            vals.get("reason", ""),
                            vals.get("notes", ""),
                            get_dhaka_today(),
                        ),
                    )

    def reset_all(self) -> None:
        """Reset all entries, holidays, and settings to defaults."""
        self.push_undo()
        with self._connect() as conn:
            conn.execute("DELETE FROM settings")
            conn.execute("DELETE FROM holidays")
            conn.execute("DELETE FROM entries")
        self._seed_defaults()
        self.save_settings(AppSettings(qr_secret=secrets.token_urlsafe(12)))

    def create_daily_backup(self, keep_last: int = 14) -> Optional[Path]:
        """Create a daily SQLite backup in backups/ and prune older files."""
        if not self.db_path.exists():
            return None
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        today = get_dhaka_today()
        target = BACKUP_DIR / f"attendx-{today}.db"
        if not target.exists():
            shutil.copy2(self.db_path, target)
        backups = sorted(BACKUP_DIR.glob("attendx-*.db"), reverse=True)
        for old in backups[keep_last:]:
            try:
                old.unlink()
            except OSError:
                pass
        return target

    # PIN helpers
    @staticmethod
    def hash_pin(pin: str) -> str:
        """Hash a numeric PIN with PBKDF2-HMAC-SHA256."""
        salt = os.urandom(16)
        dk = hashlib.pbkdf2_hmac("sha256", pin.encode("utf-8"), salt, 100_000)
        return f"{salt.hex()}:{dk.hex()}"

    @staticmethod
    def verify_pin(pin: str, stored: str) -> bool:
        """Verify a PIN against a stored PBKDF2 hash."""
        if not stored or ":" not in stored:
            return False
        salt_hex, dk_hex = stored.split(":", 1)
        dk = hashlib.pbkdf2_hmac("sha256", pin.encode("utf-8"), bytes.fromhex(salt_hex), 100_000)
        return secrets.compare_digest(dk.hex(), dk_hex)
