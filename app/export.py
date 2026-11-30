"""Export utilities: JSON, CSV, Excel (openpyxl), and PDF (reportlab with Bangla support)."""

from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Optional

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.db import Database
from app.i18n import t, tr_day_name, tr_day_type, tr_month_year, tr_punctuality, tr_status
from app.logic import format_12h, format_duration_hmm, format_num
from app.models import AppSettings, ComputedDayRow, MonthlyPeriodSummary, OverallKPIs

STATIC_DIR = Path(__file__).resolve().parent / "static"


def export_json_bytes(db: Database) -> bytes:
    """Serialize full database snapshot to UTF-8 JSON bytes."""
    snap = db.export_snapshot()
    return json.dumps(snap, indent=2, ensure_ascii=False).encode("utf-8")


def _daily_dataframe(rows: list[ComputedDayRow], settings: AppSettings) -> pd.DataFrame:
    lang = settings.lang
    bd = settings.bangla_digits
    records = []
    for r in rows:
        dur = format_duration_hmm(r.late_minutes if r.is_late else r.early_out_minutes, bd)
        records.append(
            {
                t("col_date", lang): format_num(r.date, bd),
                t("col_month_year", lang): tr_month_year(r.month_year, lang, bd),
                t("col_day", lang): tr_day_name(r.day_name, lang),
                t("col_day_type", lang): tr_day_type(r.day_type, lang),
                t("col_entry", lang): format_12h(r.entry_time, bd),
                t("col_out", lang): format_12h(r.out_time, bd),
                t("col_hours", lang): format_duration_hmm(r.work_minutes, bd),
                t("col_punct", lang): tr_punctuality(r.punctuality_key, dur, lang),
                t("col_status", lang): tr_status(r.status, lang) if r.status else "",
                t("col_reason", lang): r.reason,
                t("col_notes", lang): r.notes,
            }
        )
    return pd.DataFrame(records)


def _summary_dataframe(summaries: list[MonthlyPeriodSummary], settings: AppSettings) -> pd.DataFrame:
    lang = settings.lang
    bd = settings.bangla_digits
    records = []
    for s in summaries:
        records.append(
            {
                t("rep_period", lang): s.label_bn if lang == "bn" else s.label_en,
                t("rep_total", lang): format_num(s.total_days, bd),
                t("rep_weekends", lang): format_num(s.weekends, bd),
                t("rep_holidays", lang): format_num(s.holidays, bd),
                t("rep_working", lang): format_num(s.working_days, bd),
                t("rep_present", lang): format_num(s.present, bd),
                t("rep_late", lang): format_num(s.late, bd),
                t("rep_early", lang): format_num(s.early_out, bd),
                t("rep_avg_hrs", lang): format_duration_hmm(s.avg_minutes, bd) or "—",
                t("rep_cl", lang): format_num(s.casual_leave, bd),
                t("rep_sl", lang): format_num(s.sick_leave, bd),
                t("rep_el", lang): format_num(s.earned_other_leave, bd),
                t("rep_total_leave", lang): format_num(s.total_leave, bd),
                t("rep_att_pct", lang): (
                    format_num(f"{s.attendance_pct:.1f}%", bd)
                    if s.attendance_pct is not None
                    else t("upcoming", lang)
                ),
            }
        )
    return pd.DataFrame(records)


def export_csv_bytes(rows: list[ComputedDayRow], settings: AppSettings) -> bytes:
    """Export daily log to UTF-8-BOM CSV bytes."""
    df = _daily_dataframe(rows, settings)
    return df.to_csv(index=False).encode("utf-8-sig")


def export_excel_bytes(
    rows: list[ComputedDayRow],
    summaries: list[MonthlyPeriodSummary],
    settings: AppSettings,
) -> bytes:
    """Export Daily Log and Monthly Summary to an Excel workbook."""
    buf = io.BytesIO()
    df_daily = _daily_dataframe(rows, settings)
    df_sum = _summary_dataframe(summaries, settings)
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df_daily.to_excel(writer, index=False, sheet_name="Daily Log")
        df_sum.to_excel(writer, index=False, sheet_name="Monthly Summary")
    return buf.getvalue()


def _register_bangla_font() -> Optional[str]:
    """Register a local or Windows system Bangla TTF font for ReportLab."""
    candidates = [
        STATIC_DIR / "fonts" / "NotoSansBengali-Regular.ttf",
        STATIC_DIR / "fonts" / "HindSiliguri-Regular.ttf",
        Path("C:/Windows/Fonts/Nirmala.ttc"),
        Path("C:/Windows/Fonts/vrinda.ttf"),
    ]
    for path in candidates:
        if path.exists():
            try:
                name = "AttendXBangla"
                pdfmetrics.registerFont(TTFont(name, str(path)))
                return name
            except Exception:
                continue
    return None


def export_pdf_bytes(
    summaries: list[MonthlyPeriodSummary],
    kpis: OverallKPIs,
    settings: AppSettings,
) -> bytes:
    """Generate a landscape A4 PDF report of the Monthly Summary."""
    buf = io.BytesIO()
    lang = settings.lang
    bd = settings.bangla_digits
    font_name = _register_bangla_font() if lang == "bn" else None
    active_font = font_name or "Helvetica"

    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=24, rightMargin=24, topMargin=24, bottomMargin=24)
    styles = getSampleStyleSheet()
    title_style = styles["Title"]
    title_style.fontName = active_font
    normal_style = styles["Normal"]
    normal_style.fontName = active_font

    elements = [
        Paragraph(t("rep_title", lang), title_style),
        Paragraph(
            f"{t('kpi_overall_att', lang)}: {format_num(f'{kpis.overall_att_pct:.1f}%', bd) if kpis.overall_att_pct is not None else '—'} | "
            f"{t('kpi_present_days', lang)}: {format_num(kpis.total_present, bd)} | "
            f"{t('kpi_leaves', lang)}: {format_num(kpis.total_leave, bd)}",
            normal_style,
        ),
        Spacer(1, 12),
    ]

    df = _summary_dataframe(summaries, settings)
    table_data = [list(df.columns)] + df.values.tolist()
    tbl = Table(table_data, repeatRows=1)
    tbl.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, -1), active_font),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F766E")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("ALIGN", (1, 1), (-1, -1), "CENTER"),
            ]
        )
    )
    elements.append(tbl)
    doc.build(elements)
    return buf.getvalue()
