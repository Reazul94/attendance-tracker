"""Main entry point for AttendX – Personal Attendance Tracker (v2)."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from fastapi import Request
from fastapi.responses import HTMLResponse
from nicegui import app as nicegui_app, ui

from app.db import BASE_DIR, Database
from app.holidays import resolve_active_holidays
from app.i18n import t
from app.logic import (
    ALL_DATES,
    compute_all_rows,
    compute_day_row,
    compute_monthly_summaries,
    compute_overall_kpis,
    format_12h,
    format_num,
    get_dhaka_now,
    get_dhaka_now_hhmm,
    get_dhaka_today,
    month_year_label,
)
from app.models import AppSettings, DailyEntry, HolidayItem
from app.qr import QrSecurityManager, process_qr_scan
from app.ui.daily_log import render_daily_log
from app.ui.dashboard import render_dashboard
from app.ui.guide_page import render_guide_page
from app.ui.holidays_page import render_holidays_page
from app.ui.qr_dialog import QrModalController
from app.ui.reports import render_reports_page
from app.ui.settings_page import render_settings_page

LOG_PATH = BASE_DIR / "attendx.log"
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler(LOG_PATH, encoding="utf-8"), logging.StreamHandler()],
)
logger = logging.getLogger("attendx")

STATIC_DIR = Path(__file__).resolve().parent / "static"
nicegui_app.add_static_files("/static", str(STATIC_DIR))

db = Database()
db.create_daily_backup(keep_last=14)
qr_security = QrSecurityManager()

active_refresh_callbacks: list = []


def _stamp_today(mode: str, source: str = "ui") -> tuple[str, str, bool]:
    """Stamp Entry or Out for today in Asia/Dhaka and return (field, hhmm, already_recorded)."""
    today = get_dhaka_today()
    settings = db.get_settings()
    entries = db.get_entries_map()
    existing = entries.get(today) or DailyEntry(date=today)

    if mode == "in":
        field = "entry_time"
    elif mode == "out":
        field = "out_time"
    else:
        field = "out_time" if existing.entry_time else "entry_time"

    now_hhmm = get_dhaka_now_hhmm()
    if field == "entry_time":
        existing.entry_time = now_hhmm
        if not existing.status:
            hol_map = resolve_active_holidays(db.get_holidays(), settings.moon_offsets)
            row = compute_day_row(today, existing, hol_map, settings)
            if row.day_type == "Working Day":
                existing.status = "Present"
    else:
        existing.out_time = now_hhmm

    db.save_entry(existing, record_undo=True)
    logger.info("Stamped %s=%s for %s via %s", field, now_hhmm, today, source)
    return field, now_hhmm, False


def _broadcast_refresh() -> None:
    for cb in list(active_refresh_callbacks):
        try:
            cb()
        except Exception:
            pass


qr_controller = QrModalController(
    db=db,
    security=qr_security,
    on_stamp=lambda mode, src: (_stamp_today(mode, src), _broadcast_refresh()),
    on_refresh=_broadcast_refresh,
)


@nicegui_app.get("/qr/{mode}")
async def qr_endpoint(mode: str, request: Request, token: str = "", n: str = "") -> HTMLResponse:
    """HTTP endpoint hit when scanning a QR code from a phone or browser."""
    settings = db.get_settings()
    lang = settings.lang
    bd = settings.bangla_digits
    today = get_dhaka_today()
    entries = db.get_entries_map()
    existing = entries.get(today)
    client_ip = request.client.host if request.client else "unknown"

    res = process_qr_scan(mode, token, n, client_ip, settings, existing, qr_security)
    if not res.ok:
        return HTMLResponse(
            f"<html><body style='font-family:sans-serif;text-align:center;padding:3rem;'>"
            f"<h2 style='color:#b91c1c;'>Error {res.status_code}</h2><p>{res.reason}</p></body></html>",
            status_code=res.status_code,
        )

    if not res.already_recorded:
        entry_obj = existing or DailyEntry(date=today)
        if res.field == "entry":
            entry_obj.entry_time = res.time_hhmm
            if not entry_obj.status:
                hol_map = resolve_active_holidays(db.get_holidays(), settings.moon_offsets)
                row = compute_day_row(today, entry_obj, hol_map, settings)
                if row.day_type == "Working Day":
                    entry_obj.status = "Present"
        else:
            entry_obj.out_time = res.time_hhmm
        db.save_entry(entry_obj, record_undo=True)
        logger.info("QR scan stamped %s=%s from %s", res.field, res.time_hhmm, client_ip)

    disp_time = format_12h(res.time_hhmm, bd)
    field_lbl = t("col_entry" if res.field == "entry" else "col_out", lang)
    msg = (
        f"{t('qr_already', lang)} {disp_time}"
        if res.already_recorded
        else f"{t('qr_confirm_title', lang)}: {field_lbl} {disp_time}"
    )

    # Push real-time close & refresh to any open PC QR dialog
    qr_controller.notify_external_scan(msg)

    html = f"""
    <!DOCTYPE html>
    <html lang="{lang}">
    <head>
      <meta charset="utf-8"/>
      <meta name="viewport" content="width=device-width,initial-scale=1"/>
      <title>AttendX QR</title>
      <style>
        body {{ font-family: system-ui, sans-serif; background:#f8fafc; color:#0f172a;
               display:grid; place-items:center; min-height:100vh; margin:0; padding:1rem; }}
        .card {{ background:#fff; border-radius:16px; padding:2rem; max-width:380px; width:100%;
                 text-align:center; box-shadow:0 12px 28px rgba(15,23,42,.1); border:1px solid #e2e8f0; }}
        .check {{ width:64px; height:64px; border-radius:50%; background:#ccfbf1; color:#0f766e;
                  display:grid; place-items:center; margin:0 auto 1rem; font-size:2rem; animation:pop .35s ease; }}
        @keyframes pop {{ from {{ transform:scale(.6); opacity:0; }} to {{ transform:scale(1); opacity:1; }} }}
      </style>
    </head>
    <body>
      <div class="card">
        <div class="check">&#10003;</div>
        <h2 style="margin:0 0 .5rem;color:#0f766e;">{t('qr_confirm_title', lang)}</h2>
        <p style="font-size:1.1rem;font-weight:700;margin:.5rem 0;">{field_lbl}: {disp_time}</p>
        <p style="font-size:.85rem;color:#64748b;margin:0;">{format_num(today, bd)} &bull; Asia/Dhaka</p>
      </div>
    </body>
    </html>
    """
    return HTMLResponse(html)


@ui.page("/")
def index_page() -> None:
    """Main AttendX SPA page."""
    ui.add_head_html('<script src="/static/jsQR.min.js"></script>')
    ui.add_head_html('<script src="/static/scanner.js"></script>')
    ui.colors(primary="#0F766E", secondary="#14B8A6", accent="#14B8A6")

    settings = db.get_settings()
    dark_mode = ui.dark_mode()
    if settings.theme == "dark":
        dark_mode.enable()
    elif settings.theme == "light":
        dark_mode.disable()
    else:
        dark_mode.auto()

    page_state = {"tab": "dashboard", "unlocked": not bool(settings.pin_hash)}

    main_col = ui.column().classes("w-full max-w-7xl mx-auto p-4 gap-4")

    def refresh_current() -> None:
        s = db.get_settings()
        entries = db.get_entries_map()
        hols = db.get_holidays()
        rows = compute_all_rows(entries, hols, s)
        today = get_dhaka_today()
        summaries = compute_monthly_summaries(rows, today)
        kpis = compute_overall_kpis(rows, summaries, today)

        tab = page_state["tab"]
        if tab == "dashboard":
            render_dashboard(
                main_col,
                rows,
                summaries,
                kpis,
                s,
                on_stamp=lambda m, src: (_stamp_today(m, src), refresh_current(), ui.notify(t("saved", s.lang), type="positive")),
                on_open_qr=lambda: qr_controller.open_dialog(db.get_settings()),
            )
        elif tab == "daily":
            render_daily_log(
                main_col,
                rows,
                entries,
                s,
                has_undo=db.has_undo(),
                on_update_entry=update_entry,
                on_bulk_update=bulk_update,
                on_update_config=update_config,
                on_toggle_month=toggle_month,
                on_expand_all=expand_all_months,
                on_collapse_all=collapse_all_months,
                on_undo=do_undo,
            )
        elif tab == "holidays":
            render_holidays_page(
                main_col,
                hols,
                s,
                on_set_offset=set_moon_offset,
                on_reset_offsets=reset_offsets,
                on_upsert_holiday=upsert_holiday,
                on_delete_holiday=delete_holiday,
            )
        elif tab == "reports":
            render_reports_page(main_col, rows, summaries, kpis, s)
        elif tab == "guide":
            render_guide_page(main_col, db, s)
        elif tab == "settings":
            render_settings_page(
                main_col,
                db,
                s,
                rows,
                summaries,
                kpis,
                on_save_settings=save_settings_and_refresh,
                on_reset_all=reset_all_data,
                on_imported=refresh_current,
            )

    def update_entry(ymd: str, patch: dict[str, str]) -> None:
        s = db.get_settings()
        entries = db.get_entries_map()
        cur = entries.get(ymd) or DailyEntry(date=ymd)
        for k, v in patch.items():
            setattr(cur, k, v)
        if patch.get("entry_time") and not cur.status:
            hol_map = resolve_active_holidays(db.get_holidays(), s.moon_offsets)
            row = compute_day_row(ymd, cur, hol_map, s)
            if row.day_type == "Working Day":
                cur.status = "Present"
        db.save_entry(cur, record_undo=True)
        ui.notify(t("saved", s.lang), type="positive")
        refresh_current()

    def bulk_update(dates: list[str], patch: dict[str, str]) -> None:
        if not dates or not patch:
            return
        s = db.get_settings()
        entries = db.get_entries_map()
        hol_map = resolve_active_holidays(db.get_holidays(), s.moon_offsets)
        to_save: list[DailyEntry] = []
        for d in dates:
            cur = entries.get(d) or DailyEntry(date=d)
            row = compute_day_row(d, cur, hol_map, s)
            if row.status_locked and "status" in patch:
                continue
            for k, v in patch.items():
                setattr(cur, k, v)
            if patch.get("entry_time") and not cur.status and row.day_type == "Working Day":
                cur.status = "Present"
            to_save.append(cur)
        db.bulk_save_entries(to_save, record_undo=True)
        ui.notify(f"Updated {len(to_save)} rows", type="positive")
        refresh_current()

    def update_config(entry_t: str, out_t: str, grace: int) -> None:
        s = db.get_settings()
        s.standard_entry = entry_t
        s.standard_out = out_t
        s.grace_minutes = max(0, grace)
        db.save_settings(s)
        ui.notify(t("saved", s.lang), type="positive")
        refresh_current()

    def toggle_month(month_year: str) -> None:
        s = db.get_settings()
        if month_year in s.collapsed_months:
            s.collapsed_months.remove(month_year)
        else:
            s.collapsed_months.append(month_year)
        db.save_settings(s)
        refresh_current()

    def expand_all_months() -> None:
        s = db.get_settings()
        s.collapsed_months = []
        db.save_settings(s)
        refresh_current()

    def collapse_all_months() -> None:
        s = db.get_settings()
        s.collapsed_months = list(dict.fromkeys(month_year_label(d) for d in ALL_DATES))
        db.save_settings(s)
        refresh_current()

    def do_undo() -> None:
        s = db.get_settings()
        if db.pop_undo():
            ui.notify(t("undid", s.lang), type="info")
            refresh_current()

    def set_moon_offset(group: str, val: int) -> None:
        s = db.get_settings()
        s.moon_offsets[group] = val
        db.save_settings(s)
        ui.notify(t("saved", s.lang), type="positive")
        refresh_current()

    def reset_offsets() -> None:
        s = db.get_settings()
        s.moon_offsets = {k: 0 for k in s.moon_offsets}
        db.save_settings(s)
        ui.notify("Offsets reset", type="info")
        refresh_current()

    def upsert_holiday(item: HolidayItem) -> None:
        db.upsert_holiday(item)
        ui.notify(t("saved", db.get_settings().lang), type="positive")
        refresh_current()

    def delete_holiday(hid: str) -> None:
        db.delete_holiday(hid)
        ui.notify("Deleted", type="info")
        refresh_current()

    def save_settings_and_refresh(new_s: AppSettings) -> None:
        db.save_settings(new_s)
        if new_s.theme == "dark":
            dark_mode.enable()
        elif new_s.theme == "light":
            dark_mode.disable()
        else:
            dark_mode.auto()
        ui.notify(t("saved", new_s.lang), type="positive")
        ui.navigate.to("/")

    def reset_all_data() -> None:
        db.reset_all()
        ui.notify("All data reset", type="info")
        ui.navigate.to("/")

    def toggle_language() -> None:
        s = db.get_settings()
        s.lang = "bn" if s.lang == "en" else "en"
        db.save_settings(s)
        ui.navigate.to("/")

    def toggle_theme() -> None:
        s = db.get_settings()
        s.theme = "light" if dark_mode.value else "dark"
        db.save_settings(s)
        if s.theme == "dark":
            dark_mode.enable()
        else:
            dark_mode.disable()

    # Header & Sidebar
    with ui.header().classes("bg-teal-700 text-white shadow-sm items-center justify-between px-4"):
        with ui.row().classes("items-center gap-2"):
            ui.button(icon="menu", on_click=lambda: drawer.toggle()).props("flat round color=white")
            ui.label(t("app_name", settings.lang)).classes("text-lg font-bold tracking-tight")

        with ui.row().classes("items-center gap-2 flex-wrap"):
            header_clock = ui.label("").classes("text-xs font-semibold bg-white/15 px-2.5 py-1 rounded-lg tabular-nums")
            ui.button(t("nav_qr", settings.lang), icon="qr_code_2", on_click=lambda: qr_controller.open_dialog(db.get_settings())).props("flat color=white dense")
            ui.button("English" if settings.lang == "bn" else "বাংলা", on_click=toggle_language).props("outline color=white dense")
            ui.button(icon="dark_mode", on_click=toggle_theme).props("flat round color=white dense")

    def _update_header_clock() -> None:
        s_cur = db.get_settings()
        dt_str = get_dhaka_now().strftime("%a, %d %b %Y • %I:%M:%S %p")
        header_clock.set_text(format_num(dt_str, s_cur.bangla_digits))

    _update_header_clock()
    ui.timer(1.0, _update_header_clock)

    with ui.left_drawer(value=True).classes("bg-slate-50 dark:bg-slate-900 border-r border-slate-200 dark:border-slate-800 p-2") as drawer:
        def _nav_click(k: str) -> None:
            page_state.update({"tab": k})
            refresh_current()
            ui.run_javascript("if (window.innerWidth < 1024) { const d = document.querySelector('.q-drawer'); }")
            drawer.run_method("hide") if False else None

        nav_items = [
            ("dashboard", "dashboard", t("nav_dashboard", settings.lang)),
            ("daily", "calendar_month", t("nav_daily", settings.lang)),
            ("holidays", "celebration", t("nav_holidays", settings.lang)),
            ("reports", "bar_chart", t("nav_reports", settings.lang)),
            ("guide", "menu_book", t("nav_guide", settings.lang)),
            ("settings", "settings", t("nav_settings", settings.lang)),
        ]
        for key, icon, label in nav_items:
            def make_handler(k: str):
                async def handler() -> None:
                    page_state.update({"tab": k})
                    refresh_current()
                    is_mobile = await ui.run_javascript("window.innerWidth < 1024")
                    if is_mobile:
                        drawer.hide()
                return handler

            ui.button(
                label,
                icon=icon,
                on_click=make_handler(key),
            ).props("flat align=left color=teal").classes("w-full justify-start mb-1")

        async def _qr_nav() -> None:
            is_mobile = await ui.run_javascript("window.innerWidth < 1024")
            if is_mobile:
                drawer.hide()
            qr_controller.open_dialog(db.get_settings())

        ui.button(
            t("nav_qr", settings.lang),
            icon="qr_code_2",
            on_click=_qr_nav,
        ).props("flat align=left color=teal").classes("w-full justify-start mb-1")

    # Keyboard shortcuts
    def on_key(e) -> None:
        if not e.action.keydown or e.modifiers.ctrl or e.modifiers.alt or e.modifiers.meta:
            return
        if e.key == "t" or e.key == "T":
            page_state["tab"] = "daily"
            refresh_current()
        elif e.key == "n" and not e.modifiers.shift:
            _stamp_today("in", "shortcut")
            refresh_current()
        elif e.key == "N" and e.modifiers.shift:
            _stamp_today("out", "shortcut")
            refresh_current()
        elif e.key == "l" or e.key == "L":
            toggle_language()

    ui.keyboard(on_key=on_key, ignore=["input", "textarea", "select"])

    active_refresh_callbacks.append(refresh_current)
    ui.context.client.on_disconnect(
        lambda: active_refresh_callbacks.remove(refresh_current) if refresh_current in active_refresh_callbacks else None
    )

    if not page_state["unlocked"]:
        with main_col:
            with ui.card().classes("max-w-sm mx-auto mt-12 p-6 gap-3 items-center"):
                ui.icon("lock", size="lg").classes("text-teal-700")
                ui.label("Enter PIN to Unlock AttendX").classes("font-bold text-base")
                pin_in = ui.input("PIN", password=True).props("dense outlined").classes("w-full")

                def unlock() -> None:
                    if db.verify_pin(pin_in.value or "", settings.pin_hash):
                        page_state["unlocked"] = True
                        refresh_current()
                    else:
                        ui.notify("Incorrect PIN", type="negative")

                ui.button("Unlock", on_click=unlock).props("color=teal unelevated w-full")
    else:
        refresh_current()


def main() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description="AttendX – Personal Attendance Tracker")
    parser.add_argument("--native", action="store_true", help="Open in a native desktop window")
    parser.add_argument("--port", type=int, default=None, help="Override server port")
    args = parser.parse_args()

    s = db.get_settings()
    host = "0.0.0.0" if s.lan_mode else "127.0.0.1"
    port = args.port or s.port or 8085
    logger.info("Starting AttendX on %s:%s (native=%s)", host, port, args.native)
    ui.run(host=host, port=port, native=args.native, reload=False, title="AttendX – Personal Attendance Tracker")


if __name__ in {"__main__", "__mp_main__"}:
    main()
