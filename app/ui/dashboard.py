"""Dashboard page: Hero Today card, KPI cards, streak, countdown, and calendar heatmap."""

from __future__ import annotations

from typing import Callable

from nicegui import ui

from app.i18n import t, tr_day_name, tr_day_type, tr_punctuality, tr_status
from app.logic import (
    START_DATE,
    END_DATE,
    format_12h,
    format_duration_hmm,
    format_num,
    get_dhaka_now_hhmm,
    get_dhaka_today,
    parse_hhmm_to_minutes,
)
from app.models import AppSettings, ComputedDayRow, MonthlyPeriodSummary, OverallKPIs


def render_dashboard(
    container: ui.column,
    rows: list[ComputedDayRow],
    summaries: list[MonthlyPeriodSummary],
    kpis: OverallKPIs,
    settings: AppSettings,
    on_stamp: Callable[[str, str], None],
    on_open_qr: Callable[[], None],
) -> None:
    """Render the Dashboard page inside container."""
    lang = settings.lang
    bd = settings.bangla_digits
    today = get_dhaka_today()
    today_row = next((r for r in rows if r.date == today), None)

    container.clear()
    with container:
        # Hero Today Card
        with ui.card().classes(
            "w-full p-5 rounded-2xl border border-teal-200 dark:border-teal-800 "
            "bg-gradient-to-r from-teal-50 via-white to-slate-50 "
            "dark:from-teal-950/60 dark:via-slate-900 dark:to-slate-900 shadow-sm"
        ):
            with ui.row().classes("w-full items-center justify-between flex-wrap gap-4"):
                with ui.column().classes("gap-1"):
                    if today_row:
                        with ui.row().classes("items-center gap-2 flex-wrap"):
                            ui.label(
                                f"{t('today', lang)} • {format_num(today_row.date, bd)} ({tr_day_name(today_row.day_name, lang)})"
                            ).classes("text-lg font-bold")
                            ui.badge(tr_day_type(today_row.day_type, lang), color="teal")
                            if today_row.status:
                                ui.badge(tr_status(today_row.status, lang), color="slate")

                        e_txt = format_12h(today_row.entry_time, bd) or t("not_checked_in", lang)
                        o_txt = format_12h(today_row.out_time, bd) or t("not_checked_out", lang)
                        with ui.row().classes("items-center gap-4 text-sm text-slate-600 dark:text-slate-300 flex-wrap tabular-nums"):
                            ui.label(f"{t('col_entry', lang)}: {e_txt}")
                            ui.label(f"{t('col_out', lang)}: {o_txt}")
                            if today_row.punctuality_key:
                                dur = format_duration_hmm(
                                    today_row.late_minutes if today_row.is_late else today_row.early_out_minutes,
                                    bd,
                                )
                                tone_map = {"green": "positive", "amber": "warning", "orange": "orange", "red": "negative"}
                                ui.badge(
                                    tr_punctuality(today_row.punctuality_key, dur, lang),
                                    color=tone_map.get(today_row.punctuality_tone, "primary"),
                                )
                    else:
                        ui.label(f"{t('today', lang)}: {format_num(today, bd)}").classes("text-lg font-bold")
                        ui.label("Outside tracking range (2026-11-13 – 2027-11-12)").classes("text-sm text-slate-500")

                with ui.row().classes("items-center gap-2 flex-wrap"):
                    timer_txt = "—"
                    if today_row:
                        if today_row.work_minutes is not None:
                            timer_txt = f"{format_duration_hmm(today_row.work_minutes, bd)} {t('logged', lang)}"
                        elif today_row.entry_time and not today_row.out_time:
                            em = parse_hhmm_to_minutes(today_row.entry_time)
                            nm = parse_hhmm_to_minutes(get_dhaka_now_hhmm())
                            if em is not None and nm is not None and nm >= em:
                                timer_txt = f"{format_duration_hmm(nm - em, bd)} {t('elapsed', lang)}"
                    ui.chip(timer_txt, icon="schedule").props("outline color=teal").classes("tabular-nums font-semibold")
                    ui.button(
                        t("check_in_now", lang),
                        icon="login",
                        on_click=lambda: on_stamp("in", "dashboard"),
                    ).props("color=teal unelevated")
                    ui.button(
                        t("check_out_now", lang),
                        icon="logout",
                        on_click=lambda: on_stamp("out", "dashboard"),
                    ).props("outline color=teal")
                    ui.button(
                        t("nav_qr", lang),
                        icon="qr_code_2",
                        on_click=on_open_qr,
                    ).props("outline color=primary")

        # KPI Grid
        att_str = format_num(f"{kpis.overall_att_pct:.1f}%", bd) if kpis.overall_att_pct is not None else "—"
        nh_name = kpis.next_holiday_name_bn if lang == "bn" else kpis.next_holiday_name_en
        nh_sub = (
            f"{format_num(kpis.next_holiday_days, bd)} {t('days', lang)} ({format_num(kpis.next_holiday_date, bd)})"
            if kpis.next_holiday_days is not None
            else "—"
        )

        kpi_items = [
            (t("kpi_overall_att", lang), att_str, f"{format_num(kpis.total_present, bd)} / {format_num(kpis.elapsed_working_days, bd)}", "verified", "teal"),
            (t("kpi_present_days", lang), format_num(kpis.total_present, bd), kpis.current_month_label_bn if lang == "bn" else kpis.current_month_label_en, "event_available", "emerald"),
            (t("kpi_leaves", lang), format_num(kpis.total_leave, bd), "CL / SL / EL / Half", "beach_access", "rose"),
            (t("kpi_avg_hours", lang), format_duration_hmm(kpis.avg_minutes, bd) or "—", t("col_hours", lang), "schedule", "sky"),
            (t("kpi_late", lang), format_num(kpis.late_count, bd), f"{t('kpi_early', lang)}: {format_num(kpis.early_out_count, bd)}", "warning_amber", "amber"),
            (t("kpi_streak", lang), f"{format_num(kpis.on_time_streak, bd)} {t('days', lang)}", "On-time working days", "local_fire_department", "orange"),
            (t("kpi_next_holiday", lang), nh_name, nh_sub, "celebration", "indigo"),
        ]

        with ui.grid(columns="repeat(auto-fit, minmax(210px, 1fr))").classes("w-full gap-3"):
            for title, val, sub, icon_name, tone in kpi_items:
                with ui.card().classes("p-4 rounded-xl shadow-sm border border-slate-200 dark:border-slate-800"):
                    with ui.row().classes("w-full items-center justify-between no-wrap"):
                        with ui.column().classes("gap-0"):
                            ui.label(title).classes("text-xs font-semibold uppercase tracking-wide text-slate-500")
                            ui.label(val).classes("text-xl font-bold tabular-nums mt-1")
                            ui.label(sub).classes("text-xs text-slate-500 mt-0.5 truncate max-w-[180px]")
                        ui.icon(icon_name).classes(f"text-3xl text-{tone}-600 dark:text-{tone}-400")

        # Full-Year Calendar Heatmap via ECharts
        heatmap_data: list[list[object]] = []
        for r in rows:
            # 0=Weekend, 1=Holiday, 2=Unmarked, 3=Leave, 4=Late/Early, 5=OnTime Present
            if r.day_type == "Govt Holiday":
                code = 1
            elif r.day_type == "Weekend":
                code = 0
            elif r.status in ("Casual Leave", "Sick Leave", "Earned Leave", "Half Day"):
                code = 3
            elif r.is_late or r.is_early_out:
                code = 4
            elif r.status in ("Present", "Work From Home"):
                code = 5
            else:
                code = 2
            heatmap_data.append([r.date, code])

        with ui.card().classes("w-full p-4 rounded-xl shadow-sm border border-slate-200 dark:border-slate-800"):
            ui.label(t("heatmap_title", lang)).classes("text-sm font-bold mb-2")
            ui.echart(
                {
                    "tooltip": {"position": "top"},
                    "visualMap": {
                        "type": "piecewise",
                        "orient": "horizontal",
                        "left": "center",
                        "bottom": 0,
                        "pieces": [
                            {"value": 5, "label": "On Time", "color": "#0F766E"},
                            {"value": 4, "label": "Late / Early", "color": "#F59E0B"},
                            {"value": 3, "label": "Leave", "color": "#F43F5E"},
                            {"value": 1, "label": "Holiday", "color": "#0EA5E9"},
                            {"value": 0, "label": "Weekend", "color": "#94A3B8"},
                            {"value": 2, "label": "Unmarked", "color": "#E2E8F0"},
                        ],
                    },
                    "calendar": {
                        "top": 28,
                        "left": 32,
                        "right": 16,
                        "bottom": 45,
                        "cellSize": ["auto", 14],
                        "range": [START_DATE, END_DATE],
                        "itemStyle": {"borderWidth": 2, "borderColor": "#ffffff"},
                        "splitLine": {"show": True},
                    },
                    "series": [
                        {
                            "type": "heatmap",
                            "coordinateSystem": "calendar",
                            "data": heatmap_data,
                        }
                    ],
                }
            ).classes("w-full h-56")
