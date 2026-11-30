# AttendX – Personal Attendance Tracker (v2)

A modern, bilingual (**English / বাংলা**) Python + NiceGUI application for tracking personal office attendance in Bangladesh for **13 Nov 2026 – 12 Nov 2027** (365 days), backed by local SQLite.

## Features
- **Dashboard**: Hero Today card with Check-In/Out buttons & live timer (`Asia/Dhaka`), gradient KPI cards, on-time streak counter, next-holiday countdown, and a full-year ECharts calendar heatmap.
- **Daily Log (365 Days)**: Collapsible Month-Year groups (`Nov-2026`–`Nov-2027`) with persistent collapse state, **Expand All / Collapse All**, **Jump to Today**, clock time-pickers + **Now** buttons, bulk status/time tools, single-level **Undo**, and global office-hours config.
- **Holidays & Moon-Sighting Panel**: Pre-populated 2026–2027 Bangladesh holidays with 5 moon-sighting offset controls (`-1 / 0 / +1`), custom holidays, and weekend-holiday overlap handling.
- **Reports (Monthly Summary)**: 13-period summary table + Grand Total, grouped column chart, hours trend line, status donut, and **Excel / PDF** export.
- **QR Code Check-In / Check-Out**: Smart Auto / Check-In / Check-Out QR codes with LAN IP detection, secret token + single-use nonce expiry, 30s dedupe, real-time websocket **auto-close** of the PC pop-up when scanned from a phone, and an in-app camera scanner (`BarcodeDetector` + local `jsQR`).
- **Bilingual (EN / বাংলা) & Bangla Digits**: Instant language toggle (`L`) and optional Bangla digits (`০১২৩৪৫৬৭৮৯`).
- **Guide & Data Storage**: In-app workflow diagram (`assets/guide-workflow.jpg`), FAQ, and SQLite path viewer.

## Screenshots
- *Dashboard & Heatmap*: `docs/screenshot-dashboard.png` (placeholder)
- *Daily Log (Collapsible Months)*: `docs/screenshot-daily.png` (placeholder)
- *QR Check-In Modal*: `docs/screenshot-qr.png` (placeholder)

## Install & Run
```bash
pip install -r requirements.txt
python -m app.main
```
To open as a native desktop window:
```bash
python -m app.main --native
```

## How Your Data Is Saved
- All attendance entries, settings, and holidays are stored locally in **`attendx.db`** (SQLite) and auto-saved on every edit.
- Daily automatic backups are created in **`backups/`** (retaining the last 14 backups).
- Both `*.db` and `backups/` are excluded in `.gitignore` so your private records are never pushed to GitHub.
- Use **Export JSON** regularly to keep an extra backup or move to another PC.

## QR Setup (Phone on Same Wi-Fi)
1. Open **Settings → Network, QR Security & Reminders**.
2. Enable **LAN Mode** (`0.0.0.0`) and click **Save Network & Security**, then restart `python -m app.main`.
3. Allow Python through Windows Firewall if prompted.
4. Click **QR Check-In** and scan the QR code from your phone—your attendance is stamped in SQLite and the PC pop-up closes automatically.

## Git & GitHub
```bash
git init
git branch -M main
git add .
git commit -m "Build AttendX v2 (Python + NiceGUI + SQLite)"
git remote add origin https://github.com/Reazul94/attendance-tracker.git
git push -u origin main
```

For later updates:
```bash
git add .
git commit -m "Update AttendX"
git push
```
