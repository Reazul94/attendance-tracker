"""Reports (Monthly Summary) page with 13-period table, ECharts, and Excel/PDF export."""

from __future__ import annotations

from nicegui import ui

from app.export import export_excel_bytes, export_pdf_bytes
from app.i18n import t
from app.logic import format_duration_hmm, format_num, get_dhaka_today
from app.models import AppSettings, ComputedDayRow, MonthlyPeriodSummary, OverallKPIs


def render_reports_page(
    container: ui.column,
    rows: list[ComputedDayRow],
    summaries: list[MonthlyPeriodSummary],
    kpis: OverallKPIs,
    settings: AppSettings,
) -> None:
    """Render the Monthly Summary Reports page inside container."""
    lang = settings.lang
    bd = settings.bangla_digits
    today = get_dhaka_today()

    container.clear()
    with container:
        with ui.row().classes("w-full items-center justify-between flex-wrap gap-2"):
            ui.label(t("rep_title", lang)).classes("text-lg font-bold")
            with ui.row().classes("gap-2"):
                ui.button(
                    t("export_excel", lang),
                    icon="table_view",
                    on_click=lambda: ui.download(export_excel_bytes(rows, summaries, settings), f"attendx-report-{today}.xlsx"),
                ).props("outline color=teal dense")
                ui.button(
                    t("export_pdf", lang),
                    icon="picture_as_pdf",
                    on_click=lambda: ui.download(export_pdf_bytes(summaries, kpis, settings), f"attendx-report-{today}.pdf"),
                ).props("color=teal dense unelevated")

        # ECharts: Grouped Column + Hours Trend + Status Donut
        x_labels = [s.label_bn if lang == "bn" else s.label_en for s in summaries]
        working_vals = [s.working_days for s in summaries]
        present_vals = [s.present for s in summaries]
        leave_vals = [s.total_leave for s in summaries]
        avg_hrs_vals = [round(s.avg_minutes / 60.0, 2) if s.avg_minutes is not None else None for s in summaries]

        with ui.grid(columns="repeat(auto-fit, minmax(320px, 1fr))").classes("w-full gap-3"):
            with ui.card().classes("p-4 rounded-xl border border-slate-200 dark:border-slate-800"):
                ui.echart(
                    {
                        "tooltip": {"trigger": "axis"},
                        "legend": {"bottom": 0},
                        "xAxis": {"type": "category", "data": x_labels, "axisLabel": {"rotate": 30, "fontSize": 10}},
                        "yAxis": {"type": "value"},
                        "series": [
                            {"name": t("rep_working", lang), "type": "bar", "data": working_vals, "itemStyle": {"color": "#94A3B8"}},
                            {"name": t("rep_present", lang), "type": "bar", "data": present_vals, "itemStyle": {"color": "#0F766E"}},
                            {"name": t("rep_total_leave", lang), "type": "bar", "data": leave_vals, "itemStyle": {"color": "#F43F5E"}},
                        ],
                    }
                ).classes("w-full h-64")

            with ui.card().classes("p-4 rounded-xl border border-slate-200 dark:border-slate-800"):
                ui.echart(
                    {
                        "tooltip": {"trigger": "axis"},
                        "legend": {"bottom": 0},
                        "xAxis": {"type": "category", "data": x_labels, "axisLabel": {"rotate": 30, "fontSize": 10}},
                        "yAxis": {"type": "value", "min": 0, "max": 12},
                        "series": [
                            {
                                "name": t("rep_avg_hrs", lang),
                                "type": "line",
                                "smooth": True,
                                "connectNulls": True,
                                "data": avg_hrs_vals,
                                "itemStyle": {"color": "#14B8A6"},
                            }
                        ],
                    }
                ).classes("w-full h-64")

            # Status Donut
            p_cnt = sum(1 for r in rows if r.status == "Present")
            wfh_cnt = sum(1 for r in rows if r.status == "Work From Home")
            hd_cnt = sum(1 for r in rows if r.status == "Half Day")
            lv_cnt = sum(1 for r in rows if r.status in ("Casual Leave", "Sick Leave", "Earned Leave"))
            with ui.card().classes("p-4 rounded-xl border border-slate-200 dark:border-slate-800"):
                ui.echart(
                    {
                        "tooltip": {"trigger": "item"},
                        "legend": {"bottom": 0},
                        "series": [
                            {
                                "type": "pie",
                                "radius": ["42%", "70%"],
                                "data": [
                                    {"name": "Present", "value": p_cnt, "itemStyle": {"color": "#0F766E"}},
                                    {"name": "WFH", "value": wfh_cnt, "itemStyle": {"color": "#0EA5E9"}},
                                    {"name": "Half Day", "value": hd_cnt, "itemStyle": {"color": "#F59E0B"}},
                                    {"name": "Leave", "value": lv_cnt, "itemStyle": {"color": "#F43F5E"}},
                                ],
                            }
                        ],
                    }
                ).classes("w-full h-64")

        # 13-Period Summary Table + Grand Total
        tot_days = sum(s.total_days for s in summaries)
        tot_wknd = sum(s.weekends for s in summaries)
        tot_hol = sum(s.holidays for s in summaries)
        tot_work = sum(s.working_days for s in summaries)
        tot_pres = sum(s.present for s in summaries)
        tot_late = sum(s.late for s in summaries)
        tot_early = sum(s.early_out for s in summaries)
        tot_cl = sum(s.casual_leave for s in summaries)
        tot_sl = sum(s.sick_leave for s in summaries)
        tot_el = sum(s.earned_other_leave for s in summaries)
        tot_lv = sum(s.total_leave for s in summaries)

        columns = [
            {"name": "period", "label": t("rep_period", lang), "field": "period", "align": "left"},
            {"name": "total", "label": t("rep_total", lang), "field": "total", "align": "center"},
            {"name": "weekends", "label": t("rep_weekends", lang), "field": "weekends", "align": "center"},
            {"name": "holidays", "label": t("rep_holidays", lang), "field": "holidays", "align": "center"},
            {"name": "working", "label": t("rep_working", lang), "field": "working", "align": "center"},
            {"name": "present", "label": t("rep_present", lang), "field": "present", "align": "center"},
            {"name": "late", "label": t("rep_late", lang), "field": "late", "align": "center"},
            {"name": "early", "label": t("rep_early", lang), "field": "early", "align": "center"},
            {"name": "avg", "label": t("rep_avg_hrs", lang), "field": "avg", "align": "center"},
            {"name": "cl", "label": t("rep_cl", lang), "field": "cl", "align": "center"},
            {"name": "sl", "label": t("rep_sl", lang), "field": "sl", "align": "center"},
            {"name": "el", "label": t("rep_el", lang), "field": "el", "align": "center"},
            {"name": "leave", "label": t("rep_total_leave", lang), "field": "leave", "align": "center"},
            {"name": "pct", "label": t("rep_att_pct", lang), "field": "pct", "align": "center"},
        ]

        table_rows = []
        for s in summaries:
            pct_str = format_num(f"{s.attendance_pct:.1f}%", bd) if s.attendance_pct is not None else t("upcoming", lang)
            tier = "none"
            if s.attendance_pct is not None:
                tier = "green" if s.attendance_pct >= 90 else ("amber" if s.attendance_pct >= 75 else "red")
            table_rows.append(
                {
                    "period": s.label_bn if lang == "bn" else s.label_en,
                    "total": format_num(s.total_days, bd),
                    "weekends": format_num(s.weekends, bd),
                    "holidays": format_num(s.holidays, bd),
                    "working": format_num(s.working_days, bd),
                    "present": format_num(s.present, bd),
                    "late": format_num(s.late, bd),
                    "early": format_num(s.early_out, bd),
                    "avg": format_duration_hmm(s.avg_minutes, bd) or "—",
                    "cl": format_num(s.casual_leave, bd),
                    "sl": format_num(s.sick_leave, bd),
                    "el": format_num(s.earned_other_leave, bd),
                    "leave": format_num(s.total_leave, bd),
                    "pct": pct_str,
                    "tier": tier,
                }
            )

        ov_tier = "none"
        if kpis.overall_att_pct is not None:
            ov_tier = "green" if kpis.overall_att_pct >= 90 else ("amber" if kpis.overall_att_pct >= 75 else "red")
        table_rows.append(
            {
                "period": t("grand_total", lang),
                "total": format_num(tot_days, bd),
                "weekends": format_num(tot_wknd, bd),
                "holidays": format_num(tot_hol, bd),
                "working": format_num(tot_work, bd),
                "present": format_num(tot_pres, bd),
                "late": format_num(tot_late, bd),
                "early": format_num(tot_early, bd),
                "avg": format_duration_hmm(kpis.avg_minutes, bd) or "—",
                "cl": format_num(tot_cl, bd),
                "sl": format_num(tot_sl, bd),
                "el": format_num(tot_el, bd),
                "leave": format_num(tot_lv, bd),
                "pct": format_num(f"{kpis.overall_att_pct:.1f}%", bd) if kpis.overall_att_pct is not None else "—",
                "tier": ov_tier,
            }
        )

        with ui.card().classes("w-full p-2 rounded-xl border border-slate-200 dark:border-slate-800 overflow-x-auto"):
            tbl = ui.table(columns=columns, rows=table_rows, row_key="period").props("dense flat bordered").classes("w-full tabular-nums")
            tbl.add_slot(
                "body-cell-pct",
                """
                <q-td :props="props">
                    <q-badge :color="props.row.tier === 'green' ? 'positive' : (props.row.tier === 'amber' ? 'warning' : (props.row.tier === 'red' ? 'negative' : 'grey'))">
                        {{ props.value }}
                    </q-badge>
                </q-td>
                """,
            )
