# Personal Attendance Tracker (13 Nov 2026 – 12 Nov 2027)

A zero-dependency, single-file (`index.html`) web application for tracking personal office attendance in Bangladesh. Runs offline from disk (`file://`) or hosted on GitHub Pages.

## Features
- **365-Day Daily Attendance Log (`2026-11-13` to `2027-11-12`)**:
  - Sticky global office hours bar (Standard Entry, Standard Out, Grace Period in minutes) with instant recalculation.
  - Quick **Today** card with one-click Check-In / Check-Out and live elapsed work timer (`Asia/Dhaka`).
  - Click-to-pick time inputs, **Now** buttons, overnight shift detection, punctuality badges (`On Time`, `Late`, `Early Out`, `Late & Early Out`), and auto-suggestion of `Present` on Working Days.
  - Filters by Month, Day Type, Attendance Status, text search, and "Only exceptions", plus **Jump to Today**.
  - Multi-select bulk tools for setting leave/status or filling Entry/Out times.
  - Single-level **Undo**, Light/Dark mode (system preference + manual toggle), and responsive mobile card layout.
- **Holiday List & Moon-Sighting Control Panel**:
  - Pre-populated 2026–2027 Bangladesh holidays.
  - Five moon-sighting offset selectors (`-1`, `0`, `+1`) for Shab-e-Barat, Shab-e-Qadr, Eid-ul-Fitr, Eid-ul-Azha, and Ashura & Eid-e-Miladunnabi.
  - Editable base dates, enable/disable toggles, and custom holiday creation.
  - Proper overlap handling: Govt Holiday overrides Weekend display while counting holiday-on-weekend under Weekends in Monthly Summary without double counting.
- **Monthly Summary Dashboard**:
  - KPI cards with progress rings, 13-period breakdown table + Grand Total, print-friendly stylesheet, and pure inline SVG charts (Working Days vs Present & Leave, and Average Working Hours trend).

## Keyboard Shortcuts
- `T`: Jump to today's row
- `N`: Stamp **Now** on today's Entry Time
- `Shift + N`: Stamp **Now** on today's Out Time

## Data & Backup Tips
> **Important:** All data is stored locally in your browser's `LocalStorage`. `LocalStorage` is per-browser and per-device (and clearing browser site data will erase it). Use **Export JSON** regularly to keep a full backup, or **Export CSV** for spreadsheets.

## How to Deploy on GitHub Pages
1. Create a new repository on GitHub (e.g., `attendance-tracker`).
2. Upload `index.html`, `README.md`, `.gitignore`, and `LICENSE` to the repository's `main` branch.
3. Go to **Settings** → **Pages**.
4. Under **Build and deployment**, select **Deploy from a branch**, choose branch `main` and folder `/ (root)`, then click **Save**.
5. After a minute, open `https://<username>.github.io/<repo>/`.
