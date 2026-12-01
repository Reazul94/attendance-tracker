"""Daily Attendance Log page with fast HTML rendering, collapsible Month-Year groups, filters, bulk tools, and clock pickers."""

from __future__ import annotations

import html
import json
from typing import Callable

from nicegui import ui

from app.i18n import t, tr_day_name, tr_day_type, tr_month_year, tr_punctuality, tr_status
from app.logic import (
    PERIODS,
    format_12h,
    format_duration_hmm,
    format_num,
    get_dhaka_now_hhmm,
    get_dhaka_today,
)
from app.models import AppSettings, ComputedDayRow, DailyEntry


def render_daily_log(
    container: ui.column,
    rows: list[ComputedDayRow],
    entries_map: dict[str, DailyEntry],
    settings: AppSettings,
    has_undo: bool,
    on_update_entry: Callable[[str, dict[str, str]], None],
    on_bulk_update: Callable[[list[str], dict[str, str]], None],
    on_update_config: Callable[[str, str, int], None],
    on_toggle_month: Callable[[str], None],
    on_expand_all: Callable[[], None],
    on_collapse_all: Callable[[], None],
    on_undo: Callable[[], None],
) -> None:
    """Render the Daily Attendance Log inside container."""
    lang = settings.lang
    bd = settings.bangla_digits
    today = get_dhaka_today()

    filter_state = {
        "month": "",
        "day_type": "",
        "status": "",
        "search": "",
        "exceptions": False,
    }
    selected_dates: set[str] = set()

    container.clear()
    with container:
        # Sticky Global Config Bar
        with ui.card().classes("w-full p-3 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm"):
            with ui.row().classes("w-full items-center justify-between flex-wrap gap-3"):
                with ui.row().classes("items-center gap-3 flex-wrap"):
                    entry_in = ui.input(t("std_entry", lang), value=settings.standard_entry).props("type=time dense outlined").classes("w-32")
                    out_in = ui.input(t("std_out", lang), value=settings.standard_out).props("type=time dense outlined").classes("w-32")
                    grace_in = ui.number(t("grace_min", lang), value=settings.grace_minutes, min=0, max=180).props("dense outlined").classes("w-28")

                    def apply_cfg() -> None:
                        on_update_config(
                            entry_in.value or "09:00",
                            out_in.value or "17:00",
                            int(grace_in.value or 0),
                        )

                    entry_in.on("change", lambda: apply_cfg())
                    out_in.on("change", lambda: apply_cfg())
                    grace_in.on("change", lambda: apply_cfg())

                with ui.row().classes("items-center gap-2"):
                    undo_btn = ui.button(t("undo", lang), icon="undo", on_click=on_undo).props("outline dense")
                    if not has_undo:
                        undo_btn.disable()

        # Filters Bar
        month_opts = {"": t("all_months", lang)} | {
            p["key"]: (p["label_bn"] if lang == "bn" else p["label_en"]) for p in PERIODS
        }
        dt_opts = {
            "": t("all_day_types", lang),
            "Working Day": tr_day_type("Working Day", lang),
            "Weekend": tr_day_type("Weekend", lang),
            "Govt Holiday": tr_day_type("Govt Holiday", lang),
        }
        st_opts = {
            "": t("all_statuses", lang),
            "Present": tr_status("Present", lang),
            "Work From Home": tr_status("Work From Home", lang),
            "Half Day": tr_status("Half Day", lang),
            "Casual Leave": tr_status("Casual Leave", lang),
            "Sick Leave": tr_status("Sick Leave", lang),
            "Earned Leave": tr_status("Earned Leave", lang),
            "Weekend": tr_status("Weekend", lang),
            "Holiday": tr_status("Holiday", lang),
        }

        with ui.row().classes("w-full items-center gap-2 flex-wrap"):
            f_month = ui.select(month_opts, value="").props("dense outlined").classes("w-40")
            f_dt = ui.select(dt_opts, value="").props("dense outlined").classes("w-36")
            f_st = ui.select(st_opts, value="").props("dense outlined").classes("w-40")
            f_search = ui.input(placeholder=t("search_ph", lang)).props("dense outlined clearable").classes("w-44")
            f_exc = ui.checkbox(t("only_exceptions", lang))
            count_lbl = ui.label("").classes("text-xs font-semibold text-slate-500 ml-auto tabular-nums")

        with ui.row().classes("w-full items-center gap-2 flex-wrap"):
            ui.button(t("jump_today", lang), icon="today", on_click=lambda: jump_to_today()).props("color=teal dense unelevated")
            ui.button(t("expand_all", lang), icon="unfold_more", on_click=on_expand_all).props("outline dense")
            ui.button(t("collapse_all", lang), icon="unfold_less", on_click=on_collapse_all).props("outline dense")
            ui.button(t("clear_filters", lang), icon="filter_alt_off", on_click=lambda: clear_filters()).props("outline dense")

        # Bulk Bar
        bulk_row = ui.row().classes("w-full items-center gap-2 p-2 rounded-lg bg-teal-50 dark:bg-teal-950/50 border border-teal-300 hidden flex-wrap")
        with bulk_row:
            bulk_count_lbl = ui.label("0 selected").classes("text-xs font-bold")
            bulk_status_sel = ui.select(
                {
                    "Present": tr_status("Present", lang),
                    "Work From Home": tr_status("Work From Home", lang),
                    "Half Day": tr_status("Half Day", lang),
                    "Casual Leave": tr_status("Casual Leave", lang),
                    "Sick Leave": tr_status("Sick Leave", lang),
                    "Earned Leave": tr_status("Earned Leave", lang),
                    "": t("clear", lang),
                },
                value="Present",
            ).props("dense outlined").classes("w-40")
            ui.button(
                t("bulk_apply_status", lang),
                on_click=lambda: on_bulk_update(list(selected_dates), {"status": bulk_status_sel.value or ""}),
            ).props("color=teal dense")
            bulk_e = ui.input(t("col_entry", lang)).props("type=time dense outlined").classes("w-28")
            bulk_o = ui.input(t("col_out", lang)).props("type=time dense outlined").classes("w-28")
            ui.button(
                t("bulk_fill_times", lang),
                on_click=lambda: on_bulk_update(
                    list(selected_dates),
                    {k: v for k, v in [("entry_time", bulk_e.value), ("out_time", bulk_o.value)] if v},
                ),
            ).props("outline dense")

        table_html = ui.html("", sanitize=False).classes("w-full")

        def open_clock_picker(ymd: str, field: str, current_val: str) -> None:
            dlg = ui.dialog()
            with dlg, ui.card().classes("p-4 items-center gap-3"):
                ui.label(f"{ymd} — {t('col_entry' if field == 'entry_time' else 'col_out', lang)}").classes("font-bold")
                tp = ui.time(value=current_val or "09:00")

                def on_tp_update(e) -> None:
                    args = e.args
                    if isinstance(args, list) and len(args) >= 2 and isinstance(args[1], dict):
                        if args[1].get("changed") == "minute":
                            val = args[0]
                            dlg.close()
                            on_update_entry(ymd, {field: val})

                tp.on("update:model-value", on_tp_update)
                with ui.row().classes("w-full justify-between gap-2"):
                    ui.button(t("now", lang), on_click=lambda: (dlg.close(), on_update_entry(ymd, {field: get_dhaka_now_hhmm()}))).props("outline color=teal dense")
                    ui.button("Cancel", on_click=dlg.close).props("flat dense")
            dlg.open()

        def open_row_editor(ymd: str) -> None:
            target = next((x for x in rows if x.date == ymd), None)
            if not target:
                return
            dlg = ui.dialog()
            with dlg, ui.card().classes("w-full max-w-md p-4 gap-3"):
                ui.label(f"{ymd} ({tr_day_name(target.day_name, lang)})").classes("font-bold text-base")
                if not target.status_locked:
                    st_sel = ui.select(
                        {
                            "": tr_status("", lang),
                            "Present": tr_status("Present", lang),
                            "Work From Home": tr_status("Work From Home", lang),
                            "Half Day": tr_status("Half Day", lang),
                            "Casual Leave": tr_status("Casual Leave", lang),
                            "Sick Leave": tr_status("Sick Leave", lang),
                            "Earned Leave": tr_status("Earned Leave", lang),
                        },
                        value=target.status,
                        label=t("col_status", lang),
                    ).props("dense outlined").classes("w-full")
                else:
                    st_sel = None
                rs_in = ui.input(t("col_reason", lang), value=target.reason).props("dense outlined").classes("w-full")
                if target.day_type == "Govt Holiday":
                    rs_in.disable()
                nt_in = ui.input(t("col_notes", lang), value=target.notes).props("dense outlined").classes("w-full")
                with ui.row().classes("w-full justify-end gap-2 mt-2"):
                    ui.button("Cancel", on_click=dlg.close).props("flat dense")
                    ui.button(
                        "Save",
                        on_click=lambda: (
                            dlg.close(),
                            on_update_entry(
                                ymd,
                                {
                                    **({"status": st_sel.value or ""} if st_sel is not None else {}),
                                    **({"reason": rs_in.value or ""} if target.day_type != "Govt Holiday" else {}),
                                    "notes": nt_in.value or "",
                                },
                            ),
                        ),
                    ).props("color=teal dense")
            dlg.open()

        def get_filtered() -> list[ComputedDayRow]:
            m = filter_state["month"]
            dt = filter_state["day_type"]
            st = filter_state["status"]
            q = (filter_state["search"] or "").strip().lower()
            exc = filter_state["exceptions"]

            out: list[ComputedDayRow] = []
            for r in rows:
                if m:
                    p = next((x for x in PERIODS if x["key"] == m), None)
                    if p and not (p["start"] <= r.date <= p["end"]):
                        continue
                if dt and r.day_type != dt:
                    continue
                if st and r.status != st:
                    continue
                if q and q not in f"{r.reason} {r.notes} {r.date}".lower():
                    continue
                if exc:
                    is_leave = r.status in ("Casual Leave", "Sick Leave", "Earned Leave", "Half Day")
                    if not (r.is_late or r.is_early_out or is_leave):
                        continue
                out.append(r)
            return out

        def render_groups() -> None:
            filtered = get_filtered()
            count_lbl.set_text(f"{format_num(len(filtered), bd)} / {format_num(len(rows), bd)}")

            if not filtered:
                table_html.set_content('<div class="p-6 text-center text-slate-500">No matching days found.</div>')
                return

            groups: list[tuple[str, list[ComputedDayRow]]] = []
            gmap: dict[str, list[ComputedDayRow]] = {}
            for r in filtered:
                if r.month_year not in gmap:
                    gmap[r.month_year] = []
                    groups.append((r.month_year, gmap[r.month_year]))
                gmap[r.month_year].append(r)

            collapsed_set = set(settings.collapsed_months)
            parts: list[str] = [
                '<div class="overflow-x-auto rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-sm">',
                '<table class="w-full text-left border-collapse text-xs tabular-nums">',
                '<thead class="bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 sticky top-0 z-10">',
                '<tr>'
                '<th class="p-2 w-8"></th>'
                f'<th class="p-2">{html.escape(t("col_date", lang))}</th>'
                f'<th class="p-2">{html.escape(t("col_day", lang))}</th>'
                f'<th class="p-2">{html.escape(t("col_day_type", lang))}</th>'
                f'<th class="p-2">{html.escape(t("col_entry", lang))}</th>'
                f'<th class="p-2">{html.escape(t("col_out", lang))}</th>'
                f'<th class="p-2">{html.escape(t("col_hours", lang))}</th>'
                f'<th class="p-2">{html.escape(t("col_punct", lang))}</th>'
                f'<th class="p-2">{html.escape(t("col_status", lang))}</th>'
                f'<th class="p-2">{html.escape(t("col_reason", lang))}</th>'
                f'<th class="p-2">{html.escape(t("col_notes", lang))}</th>'
                '</tr></thead><tbody>',
            ]

            for my, g_rows in groups:
                is_col = my in collapsed_set
                p_cnt = sum(1 for r in g_rows if r.status in ("Present", "Work From Home")) + 0.5 * sum(1 for r in g_rows if r.status == "Half Day")
                l_cnt = sum(1 for r in g_rows if r.status in ("Casual Leave", "Sick Leave", "Earned Leave")) + 0.5 * sum(1 for r in g_rows if r.status == "Half Day")
                late_cnt = sum(1 for r in g_rows if r.is_late)
                has_today = any(r.date == today for r in g_rows)
                chev = "&#9654;" if is_col else "&#9660;"

                badges = f'<span class="px-2 py-0.5 rounded-full bg-slate-200 dark:bg-slate-700 text-[11px]">{format_num(len(g_rows), bd)} {html.escape(t("days", lang))}</span>'
                if p_cnt > 0:
                    badges += f' <span class="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 text-[11px]">P: {format_num(p_cnt, bd)}</span>'
                if l_cnt > 0:
                    badges += f' <span class="px-2 py-0.5 rounded-full bg-rose-100 text-rose-800 text-[11px]">L: {format_num(l_cnt, bd)}</span>'
                if late_cnt > 0:
                    badges += f' <span class="px-2 py-0.5 rounded-full bg-amber-100 text-amber-800 text-[11px]">Late: {format_num(late_cnt, bd)}</span>'

                today_badge = f' <span class="px-2 py-0.5 rounded-full bg-teal-600 text-white text-[10px]">{html.escape(t("today", lang))}</span>' if has_today else ""

                parts.append(
                    f'<tr class="bg-slate-100 dark:bg-slate-800 border-y border-slate-300 dark:border-slate-700 cursor-pointer hover:bg-slate-200/70" '
                    f'data-month="{html.escape(my)}" onclick="window.emitAttendx(\'toggle_month\', \'{html.escape(my)}\')">'
                    f'<td colspan="11" class="p-2.5 font-bold">'
                    f'<div class="flex items-center justify-between flex-wrap gap-2">'
                    f'<span><span class="text-teal-600 mr-1.5">{chev}</span>{html.escape(tr_month_year(my, lang, bd))}{today_badge}</span>'
                    f'<span class="flex items-center gap-1.5">{badges}</span>'
                    f'</div></td></tr>'
                )

                if is_col:
                    continue

                for r in g_rows:
                    row_bg = ""
                    if r.day_type == "Govt Holiday":
                        row_bg = "bg-emerald-50/70 dark:bg-emerald-950/20"
                    elif r.day_type == "Weekend":
                        row_bg = "bg-slate-50/80 dark:bg-slate-800/40"
                    elif r.status in ("Casual Leave", "Sick Leave", "Earned Leave"):
                        row_bg = "bg-rose-50/70 dark:bg-rose-950/20"
                    elif r.is_late or r.is_early_out:
                        row_bg = "bg-amber-50/70 dark:bg-amber-950/20"

                    today_ring = "outline outline-2 outline-teal-500" if r.date == today else ""
                    dt_cls = "bg-emerald-100 text-emerald-800" if r.day_type == "Govt Holiday" else ("bg-slate-200 text-slate-700" if r.day_type == "Weekend" else "bg-sky-100 text-sky-800")
                    also_html = f'<div class="mt-0.5"><span class="px-1.5 py-0.5 rounded border border-teal-500 text-teal-700 text-[10px]">{html.escape(t("also_holiday", lang))}</span></div>' if r.also_holiday else ""

                    e_disp = format_12h(r.entry_time, bd) or "— : —"
                    o_disp = format_12h(r.out_time, bd) or "— : —"
                    e_clr = f'<button type="button" class="text-slate-400 hover:text-rose-600 px-1" onclick="window.emitAttendx(\'clear\', \'{r.date}\', \'entry_time\')">&times;</button>' if r.entry_time else ""
                    o_clr = f'<button type="button" class="text-slate-400 hover:text-rose-600 px-1" onclick="window.emitAttendx(\'clear\', \'{r.date}\', \'out_time\')">&times;</button>' if r.out_time else ""

                    hrs_disp = format_duration_hmm(r.work_minutes, bd)
                    if r.is_overnight:
                        hrs_disp += ' <span class="text-amber-600" title="Overnight">&#9888;</span>'

                    dur = format_duration_hmm(r.late_minutes if r.is_late else r.early_out_minutes, bd)
                    p_lbl = tr_punctuality(r.punctuality_key, dur, lang)
                    p_cls = {"green": "bg-emerald-100 text-emerald-800", "amber": "bg-amber-100 text-amber-800", "orange": "bg-orange-100 text-orange-800", "red": "bg-rose-100 text-rose-800"}.get(r.punctuality_tone, "")
                    p_html = f'<span class="px-2 py-0.5 rounded-full text-[11px] font-semibold {p_cls}">{html.escape(p_lbl)}</span>' if p_lbl else ""

                    st_lbl = tr_status(r.status, lang) if r.status else "—"
                    st_html = (
                        f'<span class="px-2 py-0.5 rounded bg-slate-200 dark:bg-slate-700 text-[11px]">{html.escape(st_lbl)}</span>'
                        if r.status_locked
                        else f'<span class="px-2 py-0.5 rounded border border-teal-500/50 text-teal-700 dark:text-teal-300 cursor-pointer hover:bg-teal-50" onclick="window.emitAttendx(\'edit_row\', \'{r.date}\')">{html.escape(st_lbl)}</span>'
                    )

                    checked = "checked" if r.date in selected_dates else ""
                    today_tag = f' <span class="px-1.5 py-0.5 rounded bg-teal-600 text-white text-[10px]">{html.escape(t("today", lang))}</span>' if r.date == today else ""

                    parts.append(
                        f'<tr id="day-row-{r.date}" class="border-b border-slate-200 dark:border-slate-800 {row_bg} {today_ring}">'
                        f'<td class="p-2"><input type="checkbox" {checked} onchange="window.emitAttendx(\'sel\', \'{r.date}\', this.checked)" /></td>'
                        f'<td class="p-2 font-bold whitespace-nowrap">{html.escape(format_num(r.date, bd))}{today_tag}</td>'
                        f'<td class="p-2 whitespace-nowrap">{html.escape(tr_day_name(r.day_name, lang))}</td>'
                        f'<td class="p-2"><span class="px-2 py-0.5 rounded-full text-[11px] font-semibold {dt_cls}">{html.escape(tr_day_type(r.day_type, lang))}</span>{also_html}</td>'
                        f'<td class="p-2 whitespace-nowrap"><span class="cursor-pointer hover:underline" onclick="window.emitAttendx(\'pick\', \'{r.date}\', \'entry_time\', \'{r.entry_time}\')">{html.escape(e_disp)}</span> '
                        f'<button type="button" class="px-1.5 py-0.5 rounded bg-teal-700 text-white text-[10px] font-semibold" onclick="window.emitAttendx(\'now\', \'{r.date}\', \'entry_time\')">{html.escape(t("now", lang))}</button>{e_clr}</td>'
                        f'<td class="p-2 whitespace-nowrap"><span class="cursor-pointer hover:underline" onclick="window.emitAttendx(\'pick\', \'{r.date}\', \'out_time\', \'{r.out_time}\')">{html.escape(o_disp)}</span> '
                        f'<button type="button" class="px-1.5 py-0.5 rounded border border-teal-700 text-teal-700 text-[10px] font-semibold" onclick="window.emitAttendx(\'now\', \'{r.date}\', \'out_time\')">{html.escape(t("now", lang))}</button>{o_clr}</td>'
                        f'<td class="p-2 font-bold text-center">{hrs_disp}</td>'
                        f'<td class="p-2 whitespace-nowrap">{p_html}</td>'
                        f'<td class="p-2 whitespace-nowrap">{st_html}</td>'
                        f'<td class="p-2 cursor-pointer" onclick="window.emitAttendx(\'edit_row\', \'{r.date}\')">{html.escape(r.reason or "—")}</td>'
                        f'<td class="p-2 cursor-pointer" onclick="window.emitAttendx(\'edit_row\', \'{r.date}\')">{html.escape(r.notes or "—")}</td>'
                        f'</tr>'
                    )

            parts.append("</tbody></table></div>")
            table_html.set_content("".join(parts))

        def handle_action(e) -> None:
            args = e.args or {}
            act = args.get("act")
            d = args.get("d", "")
            extra = args.get("extra", "")
            val = args.get("val", "")
            if act == "toggle_month":
                on_toggle_month(d)
            elif act == "now":
                on_update_entry(d, {extra: get_dhaka_now_hhmm()})
            elif act == "clear":
                on_update_entry(d, {extra: ""})
            elif act == "pick":
                open_clock_picker(d, extra, str(val))
            elif act == "edit_row":
                open_row_editor(d)
            elif act == "sel":
                if extra:
                    selected_dates.add(d)
                else:
                    selected_dates.discard(d)
                bulk_count_lbl.set_text(f"{len(selected_dates)} selected")
                bulk_row.classes(remove="hidden") if selected_dates else bulk_row.classes(add="hidden")

        ui.on("attendx_daily", handle_action)
        ui.run_javascript(
            """
            window.emitAttendx = (act, d, extra, val) => {
                emitEvent('attendx_daily', {act, d, extra: extra ?? '', val: val ?? ''});
            };
            """
        )

        def jump_to_today() -> None:
            today_row = next((r for r in rows if r.date == today), None)
            if today_row and today_row.month_year in settings.collapsed_months:
                on_toggle_month(today_row.month_year)
            ui.run_javascript(
                f"""
                setTimeout(() => {{
                    const el = document.getElementById('day-row-{today}');
                    if (el) {{
                        el.scrollIntoView({{behavior: 'smooth', block: 'center'}});
                        el.classList.add('bg-teal-100');
                        setTimeout(() => el.classList.remove('bg-teal-100'), 1800);
                    }}
                }}, 100);
                """
            )

        def clear_filters() -> None:
            f_month.value = ""
            f_dt.value = ""
            f_st.value = ""
            f_search.value = ""
            f_exc.value = False
            filter_state.update({"month": "", "day_type": "", "status": "", "search": "", "exceptions": False})
            render_groups()

        f_month.on_value_change(lambda e: (filter_state.update({"month": e.value or ""}), render_groups()))
        f_dt.on_value_change(lambda e: (filter_state.update({"day_type": e.value or ""}), render_groups()))
        f_st.on_value_change(lambda e: (filter_state.update({"status": e.value or ""}), render_groups()))
        f_search.on_value_change(lambda e: (filter_state.update({"search": e.value or ""}), render_groups()))
        f_exc.on_value_change(lambda e: (filter_state.update({"exceptions": bool(e.value)}), render_groups()))

        render_groups()
