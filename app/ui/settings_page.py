"""Settings & Data Management page."""

from __future__ import annotations

import json
import secrets
from typing import Callable

from nicegui import ui

from app.db import Database
from app.export import export_csv_bytes, export_excel_bytes, export_json_bytes, export_pdf_bytes
from app.i18n import t
from app.logic import get_dhaka_today
from app.models import AppSettings, ComputedDayRow, MonthlyPeriodSummary, OverallKPIs
from app.qr import detect_lan_ip


def render_settings_page(
    container: ui.column,
    db: Database,
    settings: AppSettings,
    rows: list[ComputedDayRow],
    summaries: list[MonthlyPeriodSummary],
    kpis: OverallKPIs,
    on_save_settings: Callable[[AppSettings], None],
    on_reset_all: Callable[[], None],
    on_imported: Callable[[], None],
) -> None:
    """Render Settings & Data Management inside container."""
    lang = settings.lang
    today = get_dhaka_today()

    container.clear()
    with container:
        ui.label(t("settings_title", lang)).classes("text-lg font-bold")

        with ui.grid(columns="repeat(auto-fit, minmax(320px, 1fr))").classes("w-full gap-4"):
            # Office Hours & Localization
            with ui.card().classes("p-4 rounded-xl border border-slate-200 dark:border-slate-800 gap-3"):
                ui.label(t("set_office", lang)).classes("text-sm font-bold text-teal-700 dark:text-teal-300")
                e_in = ui.input(t("std_entry", lang), value=settings.standard_entry).props("type=time dense outlined").classes("w-full")
                o_in = ui.input(t("std_out", lang), value=settings.standard_out).props("type=time dense outlined").classes("w-full")
                g_in = ui.number(t("grace_min", lang), value=settings.grace_minutes, min=0, max=180).props("dense outlined").classes("w-full")
                lang_sel = ui.select({"en": "English", "bn": "বাংলা"}, value=settings.lang, label="Language").props("dense outlined").classes("w-full")
                theme_sel = ui.select({"system": "System", "light": "Light", "dark": "Dark"}, value=settings.theme, label="Theme").props("dense outlined").classes("w-full")
                bn_dig = ui.switch("Bangla digits (০১২৩৪৫৬৭৮৯)", value=settings.bangla_digits)

                wday_opts = {0: "Mon", 1: "Tue", 2: "Wed", 3: "Thu", 4: "Fri", 5: "Sat", 6: "Sun"}
                wk_sel = ui.select(wday_opts, value=settings.weekend_days, multiple=True, label="Weekend Days").props("dense outlined use-chips").classes("w-full")

                def save_office() -> None:
                    settings.standard_entry = e_in.value or "09:00"
                    settings.standard_out = o_in.value or "17:00"
                    settings.grace_minutes = int(g_in.value or 0)
                    settings.lang = lang_sel.value or "en"
                    settings.theme = theme_sel.value or "system"
                    settings.bangla_digits = bool(bn_dig.value)
                    settings.weekend_days = list(wk_sel.value or [4, 5])
                    on_save_settings(settings)

                ui.button("Save Office & Display", on_click=save_office).props("color=teal dense unelevated")

            # Network, QR Security & PIN
            with ui.card().classes("p-4 rounded-xl border border-slate-200 dark:border-slate-800 gap-3"):
                ui.label(t("set_network", lang)).classes("text-sm font-bold text-teal-700 dark:text-teal-300")
                lan_sw = ui.switch(f"LAN Mode (bind 0.0.0.0 — detected IP: {detect_lan_ip()})", value=settings.lan_mode)
                port_in = ui.number("Server Port (restart required)", value=settings.port, min=1024, max=65535).props("dense outlined").classes("w-full")
                ip_in = ui.input("Manual LAN IP Override (optional)", value=settings.lan_ip_override).props("dense outlined").classes("w-full")
                https_sw = ui.switch("Self-signed HTTPS Mode (restart required)", value=settings.https_mode)
                exp_in = ui.number("QR Pop-up Expiry (seconds, 0 = no expiry)", value=settings.qr_expiry_seconds, min=0, max=3600).props("dense outlined").classes("w-full")
                rem_sw = ui.switch("Windows Desktop Reminders (opt-in)", value=settings.desktop_reminders)

                pin_in = ui.input("Set / Change PIN Lock (leave blank to keep)", password=True).props("dense outlined").classes("w-full")

                def regen_secret() -> None:
                    settings.qr_secret = secrets.token_urlsafe(12)
                    on_save_settings(settings)
                    ui.notify("QR secret regenerated. Old QR codes are now invalid.", type="info")

                def save_net() -> None:
                    settings.lan_mode = bool(lan_sw.value)
                    settings.port = int(port_in.value or 8085)
                    settings.lan_ip_override = (ip_in.value or "").strip()
                    settings.https_mode = bool(https_sw.value)
                    settings.qr_expiry_seconds = int(exp_in.value or 0)
                    settings.desktop_reminders = bool(rem_sw.value)
                    if pin_in.value:
                        settings.pin_hash = db.hash_pin(pin_in.value.strip())
                    on_save_settings(settings)

                with ui.row().classes("gap-2 flex-wrap"):
                    ui.button("Save Network & Security", on_click=save_net).props("color=teal dense unelevated")
                    ui.button("Regenerate QR Secret", icon="key", on_click=regen_secret).props("outline dense")

            # Backup, Restore & Reset
            with ui.card().classes("p-4 rounded-xl border border-slate-200 dark:border-slate-800 gap-3"):
                ui.label(t("set_backup", lang)).classes("text-sm font-bold text-teal-700 dark:text-teal-300")
                with ui.row().classes("gap-2 flex-wrap"):
                    ui.button(t("export_json", lang), icon="download", on_click=lambda: ui.download(export_json_bytes(db), f"attendx-backup-{today}.json")).props("outline dense")
                    ui.button(t("export_csv", lang), icon="csv", on_click=lambda: ui.download(export_csv_bytes(rows, settings), f"attendx-log-{today}.csv")).props("outline dense")
                    ui.button(t("export_excel", lang), icon="table_view", on_click=lambda: ui.download(export_excel_bytes(rows, summaries, settings), f"attendx-report-{today}.xlsx")).props("outline dense")
                    ui.button(t("export_pdf", lang), icon="picture_as_pdf", on_click=lambda: ui.download(export_pdf_bytes(summaries, kpis, settings), f"attendx-report-{today}.pdf")).props("outline dense")

                async def handle_upload(e) -> None:
                    try:
                        raw = await e.file.read()
                        parsed = json.loads(raw.decode("utf-8"))
                        cnt = len(parsed.get("entries", {}))

                        dlg = ui.dialog()
                        with dlg, ui.card().classes("p-4 gap-3"):
                            ui.label("Confirm JSON Import").classes("font-bold text-base")
                            ui.label(f"Schema v{parsed.get('schema_version', '?')} • {cnt} logged day entries detected. Overwrite current data?").classes("text-sm")
                            with ui.row().classes("justify-end gap-2 w-full"):
                                ui.button("Cancel", on_click=dlg.close).props("flat dense")
                                ui.button(
                                    "Overwrite & Import",
                                    on_click=lambda: (db.import_snapshot(parsed), dlg.close(), on_imported(), ui.notify("Backup imported", type="positive")),
                                ).props("color=teal dense")
                        dlg.open()
                    except Exception as exc:
                        ui.notify(f"Import failed: {exc}", type="negative")

                ui.upload(label=t("import_json", lang), on_upload=handle_upload, auto_upload=True).props("accept=.json flat bordered").classes("w-full")

                def confirm_reset_1() -> None:
                    dlg1 = ui.dialog()
                    with dlg1, ui.card().classes("p-4 gap-3"):
                        ui.label("Reset All Data? (Step 1 of 2)").classes("font-bold text-rose-600")
                        ui.label("This will erase all logged times, leaves, notes, and custom holidays.").classes("text-sm")
                        with ui.row().classes("justify-end gap-2 w-full"):
                            ui.button("Cancel", on_click=dlg1.close).props("flat dense")
                            ui.button("Continue", on_click=lambda: (dlg1.close(), confirm_reset_2())).props("color=negative dense")
                    dlg1.open()

                def confirm_reset_2() -> None:
                    dlg2 = ui.dialog()
                    with dlg2, ui.card().classes("p-4 gap-3"):
                        ui.label("Final Confirmation (Step 2 of 2)").classes("font-bold text-rose-600")
                        ui.label("Are you absolutely sure you want to reset everything?").classes("text-sm")
                        with ui.row().classes("justify-end gap-2 w-full"):
                            ui.button("Cancel", on_click=dlg2.close).props("flat dense")
                            ui.button("Yes, Reset Everything", on_click=lambda: (dlg2.close(), on_reset_all())).props("color=negative dense")
                    dlg2.open()

                ui.button(t("reset_all", lang), icon="delete_forever", on_click=confirm_reset_1).props("color=negative outline dense")
