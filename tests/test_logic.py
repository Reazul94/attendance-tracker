"""Unit tests for AttendX pure logic, holidays, DB persistence, and QR security."""

from __future__ import annotations

from pathlib import Path

from app.db import Database
from app.holidays import default_holidays, resolve_active_holidays
from app.logic import (
    ALL_DATES,
    compute_all_rows,
    compute_monthly_summaries,
    compute_overall_kpis,
    format_12h,
    format_duration_hmm,
)
from app.models import AppSettings, DailyEntry
from app.qr import QrSecurityManager, process_qr_scan


def test_365_days_range() -> None:
    assert len(ALL_DATES) == 365
    assert ALL_DATES[0] == "2026-11-13"
    assert ALL_DATES[-1] == "2027-11-12"


def test_eid_moon_offset_shifts_dates() -> None:
    hols = default_holidays()
    base_map = resolve_active_holidays(hols, {"eid_ul_fitr": 0})
    assert "2027-03-08" in base_map
    shifted_map = resolve_active_holidays(hols, {"eid_ul_fitr": 1})
    assert "2027-03-08" not in shifted_map
    assert "2027-03-09" in shifted_map
    assert any("Eid-ul-Fitr" in h.name_en for h in shifted_map["2027-03-09"])


def test_holiday_overlap_and_weekend_priority() -> None:
    hols = default_holidays()
    s = AppSettings()
    # 2027-05-20 has both Eid-ul-Azha Day 6 and Buddha Purnima
    hol_map = resolve_active_holidays(hols, s.moon_offsets)
    assert len(hol_map["2027-05-20"]) == 2
    rows = compute_all_rows({}, hols, s)
    may20 = next(r for r in rows if r.date == "2027-05-20")
    assert "Eid-ul-Azha" in may20.holiday_names_en
    assert "Buddha Purnima" in may20.holiday_names_en

    # 2027-05-15 is Saturday (Weekend) + Eid-ul-Azha Day 1 (Holiday)
    may15 = next(r for r in rows if r.date == "2027-05-15")
    assert may15.day_type == "Govt Holiday"
    assert may15.also_holiday is True
    assert may15.summary_bucket == "weekend"


def test_punctuality_and_grace_recalculation() -> None:
    hols = default_holidays()
    entries = {"2026-11-30": DailyEntry(date="2026-11-30", entry_time="09:10", out_time="17:00", status="Present")}
    s1 = AppSettings(standard_entry="09:00", standard_out="17:00", grace_minutes=0)
    r1 = next(r for r in compute_all_rows(entries, hols, s1) if r.date == "2026-11-30")
    assert r1.is_late is True
    assert r1.late_minutes == 10
    assert r1.work_minutes == 470

    s2 = AppSettings(standard_entry="09:00", standard_out="17:00", grace_minutes=15)
    r2 = next(r for r in compute_all_rows(entries, hols, s2) if r.date == "2026-11-30")
    assert r2.is_late is False
    assert r2.punctuality_key == "on_time"


def test_monthly_summary_reconciles_365_days() -> None:
    hols = default_holidays()
    s = AppSettings()
    entries = {
        "2026-11-16": DailyEntry(date="2026-11-16", entry_time="09:00", out_time="17:00", status="Present"),
        "2026-11-17": DailyEntry(date="2026-11-17", status="Half Day"),
        "2026-11-18": DailyEntry(date="2026-11-18", status="Casual Leave"),
    }
    rows = compute_all_rows(entries, hols, s)
    summaries = compute_monthly_summaries(rows, today_str="2026-11-30")
    assert len(summaries) == 13
    tot_days = sum(x.total_days for x in summaries)
    tot_parts = sum(x.weekends + x.holidays + x.working_days for x in summaries)
    assert tot_days == 365
    assert tot_parts == 365

    nov26 = summaries[0]
    assert nov26.present == 1.5
    assert nov26.casual_leave == 1.0
    assert nov26.earned_other_leave == 0.5
    assert nov26.total_leave == 1.5

    kpis = compute_overall_kpis(rows, summaries, today_str="2026-11-30")
    assert kpis.total_present == 1.5


def test_db_persistence_and_json_roundtrip(tmp_path: Path) -> None:
    db_file = tmp_path / "test.db"
    db = Database(db_file)
    entries = db.get_entries_map()
    assert len(entries) == 365

    db.save_entry(DailyEntry(date="2026-11-30", entry_time="09:05", out_time="17:15", status="Present", notes="OK"))
    snap = db.export_snapshot()

    db2 = Database(tmp_path / "test2.db")
    db2.import_snapshot(snap)
    restored = db2.get_entries_map()["2026-11-30"]
    assert restored.entry_time == "09:05"
    assert restored.notes == "OK"


def test_qr_security_and_dedupe() -> None:
    sec = QrSecurityManager()
    s = AppSettings(qr_secret="secret123", qr_expiry_seconds=120)
    nonce = sec.issue_nonce(120)

    bad = process_qr_scan("auto", "wrong", nonce, "10.0.0.2", s, None, sec)
    assert bad.status_code == 403

    r1 = process_qr_scan("auto", "secret123", nonce, "10.0.0.2", s, None, sec)
    assert r1.ok and r1.field == "entry"

    # Second scan within 30s should dedupe
    r2 = process_qr_scan("auto", "secret123", "", "10.0.0.2", s, None, sec)
    assert r2.ok and r2.already_recorded is True


def test_formatting_helpers() -> None:
    assert format_12h("09:05") == "09:05 AM"
    assert format_12h("17:30") == "05:30 PM"
    assert format_duration_hmm(495) == "8:15"
