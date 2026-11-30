"""Holidays & Moon-Sighting Control Panel page."""

from __future__ import annotations

import time
from datetime import date
from typing import Callable

from nicegui import ui

from app.holidays import MOON_GROUPS, add_days_ymd
from app.i18n import t, tr_day_name
from app.logic import DAY_NAMES_EN, END_DATE, START_DATE, format_num
from app.models import AppSettings, HolidayItem


def render_holidays_page(
    container: ui.column,
    holidays: list[HolidayItem],
    settings: AppSettings,
    on_set_offset: Callable[[str, int], None],
    on_reset_offsets: Callable[[], None],
    on_upsert_holiday: Callable[[HolidayItem], None],
    on_delete_holiday: Callable[[str], None],
) -> None:
    """Render the Holidays & Moon-Sighting Control Panel inside container."""
    lang = settings.lang
    bd = settings.bangla_digits

    container.clear()
    with container:
        # Moon-Sighting Panel
        with ui.card().classes("w-full p-5 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm"):
            with ui.row().classes("w-full items-center justify-between flex-wrap gap-2 mb-3"):
                with ui.column().classes("gap-0.5"):
                    ui.label(t("moon_title", lang)).classes("text-base font-bold")
                    ui.label(t("moon_note", lang)).classes("text-xs text-slate-500")
                ui.button(t("reset_offsets", lang), icon="restart_alt", on_click=on_reset_offsets).props("outline dense")

            with ui.grid(columns="repeat(auto-fit, minmax(210px, 1fr))").classes("w-full gap-3"):
                for grp in MOON_GROUPS:
                    gid = grp["id"]
                    lbl = grp["label_bn"] if lang == "bn" else grp["label_en"]
                    cur_val = int(settings.moon_offsets.get(gid, 0))
                    with ui.card().classes("p-3 bg-slate-50 dark:bg-slate-800/70 rounded-lg border border-slate-200 dark:border-slate-700"):
                        ui.label(lbl).classes("text-xs font-bold mb-2")
                        ui.toggle(
                            {-1: format_num("-1", bd), 0: format_num("0", bd), 1: format_num("+1", bd)},
                            value=cur_val,
                            on_change=lambda e, g=gid: on_set_offset(g, int(e.value)),
                        ).props("dense spread color=teal")

        # Holiday Table Card
        def open_add_dialog() -> None:
            dlg = ui.dialog()
            with dlg, ui.card().classes("w-full max-w-md p-5 gap-3"):
                ui.label(t("add_custom_holiday", lang)).classes("text-base font-bold")
                d_in = ui.input("Date (YYYY-MM-DD)", value="2027-01-01").props("type=date dense outlined").classes("w-full")
                en_in = ui.input("Holiday Name (English)").props("dense outlined").classes("w-full")
                bn_in = ui.input("Holiday Name (বাংলা)").props("dense outlined").classes("w-full")

                def save_custom() -> None:
                    if not d_in.value or not en_in.value:
                        ui.notify("Date and English name required", type="warning")
                        return
                    item = HolidayItem(
                        id=f"h_custom_{int(time.time() * 1000)}",
                        base_date=d_in.value,
                        name_en=en_in.value.strip(),
                        name_bn=(bn_in.value or en_in.value).strip(),
                        category="Custom Holiday",
                        moon_group=None,
                        enabled=True,
                        custom=True,
                    )
                    dlg.close()
                    on_upsert_holiday(item)

                with ui.row().classes("w-full justify-end gap-2 mt-2"):
                    ui.button("Cancel", on_click=dlg.close).props("flat dense")
                    ui.button("Add", on_click=save_custom).props("color=teal dense")
            dlg.open()

        with ui.card().classes("w-full p-4 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm"):
            with ui.row().classes("w-full items-center justify-between mb-3"):
                ui.label(t("holidays_title", lang)).classes("text-base font-bold")
                ui.button(t("add_custom_holiday", lang), icon="add", on_click=open_add_dialog).props("color=teal dense unelevated")

            for h in sorted(holidays, key=lambda x: x.base_date):
                offset = int(settings.moon_offsets.get(h.moon_group, 0)) if h.moon_group else 0
                final_date = add_days_ymd(h.base_date, offset)
                out_of_range = final_date < START_DATE or final_date > END_DATE
                dt_obj = date.fromisoformat(final_date)
                d_name = tr_day_name(DAY_NAMES_EN[dt_obj.weekday()], lang)
                h_name = h.name_bn if lang == "bn" else h.name_en

                row_cls = "opacity-55" if not h.enabled else ""
                with ui.row().classes(f"w-full items-center gap-3 p-2 border-b border-slate-200 dark:border-slate-800 flex-wrap text-xs {row_cls}"):
                    ui.checkbox(
                        value=h.enabled,
                        on_change=lambda e, item=h: on_upsert_holiday(
                            HolidayItem(
                                id=item.id,
                                base_date=item.base_date,
                                name_en=item.name_en,
                                name_bn=item.name_bn,
                                category=item.category,
                                moon_group=item.moon_group,
                                enabled=bool(e.value),
                                custom=item.custom,
                            )
                        ),
                    ).props("dense")

                    b_in = ui.input(value=h.base_date).props("type=date dense outlined").classes("w-36 tabular-nums")
                    b_in.on(
                        "change",
                        lambda e, item=h: on_upsert_holiday(
                            HolidayItem(
                                id=item.id,
                                base_date=e.sender.value or item.base_date,
                                name_en=item.name_en,
                                name_bn=item.name_bn,
                                category=item.category,
                                moon_group=item.moon_group,
                                enabled=item.enabled,
                                custom=item.custom,
                            )
                        )
                        if e.sender.value
                        else None,
                    )

                    off_txt = (f"+{offset}" if offset > 0 else str(offset)) if h.moon_group else "—"
                    ui.label(format_num(off_txt, bd)).classes("w-12 text-center font-semibold tabular-nums")

                    with ui.row().classes("items-center gap-1 w-40"):
                        ui.label(format_num(final_date, bd)).classes("font-bold tabular-nums")
                        if out_of_range:
                            ui.badge("Outside range", color="warning").props("dense")

                    ui.label(d_name).classes("w-24")
                    ui.label(h_name).classes("flex-1 min-w-[180px] font-semibold")
                    ui.badge(h.category, color="teal" if h.moon_group else ("info" if h.custom else "slate"))
                    if h.custom:
                        ui.button(icon="delete", on_click=lambda _, hid=h.id: on_delete_holiday(hid)).props("flat dense round color=negative size=sm")
