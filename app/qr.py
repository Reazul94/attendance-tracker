"""QR code generation, LAN IP detection, token security, rate limiting, and dedupe."""

from __future__ import annotations

import io
import secrets
import socket
import time
from dataclasses import dataclass
from typing import Optional

import segno

from app.logic import get_dhaka_now_hhmm, get_dhaka_today
from app.models import AppSettings, DailyEntry


def detect_lan_ip() -> str:
    """Detect the local LAN IPv4 address without sending network traffic."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        ip = sock.getsockname()[0]
        return ip or "127.0.0.1"
    except OSError:
        return "127.0.0.1"
    finally:
        sock.close()


def get_effective_host(settings: AppSettings) -> str:
    """Return host string for QR URLs based on LAN mode and override."""
    if not settings.lan_mode:
        return "127.0.0.1"
    if settings.lan_ip_override.strip():
        return settings.lan_ip_override.strip()
    return detect_lan_ip()


def build_qr_url(settings: AppSettings, mode: str, nonce: str = "") -> str:
    """Build the QR check-in/out endpoint URL."""
    scheme = "https" if settings.https_mode else "http"
    host = get_effective_host(settings)
    url = f"{scheme}://{host}:{settings.port}/qr/{mode}?token={settings.qr_secret}"
    if nonce:
        url += f"&n={nonce}"
    return url


def generate_qr_svg(url: str, scale: int = 6) -> str:
    """Generate a crisp SVG QR code string."""
    qr = segno.make(url, error="m")
    buf = io.BytesIO()
    qr.save(buf, kind="svg", scale=scale, dark="#0F172A", light="#FFFFFF", border=2)
    return buf.getvalue().decode("utf-8")


def generate_qr_png_bytes(url: str, scale: int = 8) -> bytes:
    """Generate PNG bytes for a QR code."""
    qr = segno.make(url, error="m")
    buf = io.BytesIO()
    qr.save(buf, kind="png", scale=scale, dark="#0F172A", light="#FFFFFF", border=2)
    return buf.getvalue()


@dataclass
class ScanResult:
    """Outcome of a QR scan request."""

    ok: bool
    status_code: int
    reason: str
    field: str = ""  # "entry" | "out"
    time_hhmm: str = ""
    already_recorded: bool = False


class QrSecurityManager:
    """Manages pop-up nonces, rate limiting, and 30-second dedupe."""

    def __init__(self) -> None:
        self._nonces: dict[str, float] = {}  # nonce -> expires_at
        self._rate: dict[str, list[float]] = {}  # client_ip -> timestamps
        self._last_stamp: dict[str, tuple[float, str, str]] = {}  # date -> (monotonic_ts, field, hhmm)

    def issue_nonce(self, expiry_seconds: int = 120) -> str:
        """Issue a short-lived single-use nonce for the active pop-up QR."""
        now = time.monotonic()
        self._nonces = {k: v for k, v in self._nonces.items() if v > now}
        if expiry_seconds <= 0:
            return ""
        nonce = secrets.token_urlsafe(8)
        self._nonces[nonce] = now + expiry_seconds
        return nonce

    def check_rate_limit(self, client_ip: str, max_requests: int = 12, window_s: float = 60.0) -> bool:
        """Return True if client_ip is within rate limits."""
        now = time.monotonic()
        hits = [ts for ts in self._rate.get(client_ip, []) if now - ts < window_s]
        if len(hits) >= max_requests:
            self._rate[client_ip] = hits
            return False
        hits.append(now)
        self._rate[client_ip] = hits
        return True

    def validate_and_consume_nonce(self, nonce: str) -> bool:
        """Validate optional single-use nonce if provided."""
        if not nonce:
            return True
        now = time.monotonic()
        exp = self._nonces.pop(nonce, None)
        return exp is not None and exp >= now

    def check_dedupe(self, date_str: str, window_s: float = 30.0) -> Optional[tuple[str, str]]:
        """If stamped within window_s, return (field, hhmm); else None."""
        rec = self._last_stamp.get(date_str)
        if not rec:
            return None
        ts, field, hhmm = rec
        if time.monotonic() - ts <= window_s:
            return (field, hhmm)
        return None

    def record_stamp(self, date_str: str, field: str, hhmm: str) -> None:
        """Record timestamp for 30s dedupe."""
        self._last_stamp[date_str] = (time.monotonic(), field, hhmm)


def process_qr_scan(
    mode: str,
    token: str,
    nonce: str,
    client_ip: str,
    settings: AppSettings,
    existing_entry: Optional[DailyEntry],
    security: QrSecurityManager,
) -> ScanResult:
    """Validate token/rate/dedupe and compute the stamp action."""
    if mode not in ("auto", "in", "out"):
        return ScanResult(False, 400, "Invalid mode")
    if not security.check_rate_limit(client_ip):
        return ScanResult(False, 429, "Too many requests")
    if not settings.qr_secret or not secrets.compare_digest(token, settings.qr_secret):
        return ScanResult(False, 403, "Invalid or rotated secret token")
    if not security.validate_and_consume_nonce(nonce):
        return ScanResult(False, 410, "QR code expired or already used")

    today = get_dhaka_today()
    dup = security.check_dedupe(today)
    if dup:
        dup_field, dup_hhmm = dup
        return ScanResult(
            ok=True,
            status_code=200,
            reason="deduped",
            field=dup_field,
            time_hhmm=dup_hhmm,
            already_recorded=True,
        )

    if mode == "in":
        field = "entry"
    elif mode == "out":
        field = "out"
    else:
        field = "out" if (existing_entry and existing_entry.entry_time) else "entry"

    now_hhmm = get_dhaka_now_hhmm()
    security.record_stamp(today, field, now_hhmm)
    return ScanResult(ok=True, status_code=200, reason="stamped", field=field, time_hhmm=now_hhmm)
