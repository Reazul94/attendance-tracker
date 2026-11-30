"""Pure calculation logic for AttendX (no UI or DB side effects)."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Optional
from zoneinfo import ZoneInfo

from app.holidays import resolve_active_holidays
from app.models import (
    AppSettings,
    ComputedDayRow,
    DailyEntry,
    HolidayItem,
    MonthlyPeriodSummary,
    OverallKPIs,
    ResolvedHoliday,
)

START_DATE = "2026-11-13"
END_DATE = "2027-11-12"
DHAKA_TZ = ZoneInfo("Asia/Dhaka")

PERIODS: list[dict[str, str]] = [
    {"key": "2026-11", "label_en": "Nov 2026 (13–30)", "label_bn": "নভে ২০২৬ (১৩–৩০)", "start": "2026-11-13", "end": "2026-11-30"},
    {"key": "2026-12", "label_en": "Dec 2026", "label_bn": "ডিসে ২০২৬", "start": "2026-12-01", "end": "2026-12-31"},
    {"key": "2027-01", "label_en": "Jan 2027", "label_bn": "জানু ২০২৭", "start": "2027-01-01", "end": "2027-01-31"},
    {"key": "2027-02", "label_en": "Feb 2027", "label_bn": "ফেব্রু ২০২৭", "start": "2027-02-01", "end": "2027-02-28"},
    {"key": "2027-03", "label_en": "Mar 2027", "label_bn": "মার্চ ২০২৭", "start": "2027-03-01", "end": "2027-03-31"},
    {"key": "2027-04", "label_en": "Apr 2027", "label_bn": "এপ্রিল ২০২৭", "start": "2027-04-01", "end": "2027-04-30"},
    {"key": "2027-05", "label_en": "May 2027", "label_bn": "মে ২০২৭", "start": "2027-05-01", "end": "2027-05-31"},
    {"key": "2027-06", "label_en": "Jun 2027", "label_bn": "জুন ২০২৭", "start": "2027-06-01", "end": "2027-06-30"},
    {"key": "2027-07", "label_en": "Jul 2027", "label_bn": "জুলাই ২০২৭", "start": "2027-07-01", "end": "2027-07-31"},
    {"key": "2027-08", "label_en": "Aug 2027", "label_bn": "আগস্ট ২০২৭", "start": "2027-08-01", "end": "2027-08-31"},
    {"key": "2027-09", "label_en": "Sep 2027", "label_bn": "সেপ্টে ২০২৭", "start": "2027-09-01", "end": "2027-09-30"},
    {"key": "2027-10", "label_en": "Oct 2027", "label_bn": "অক্টো ২০২৭", "start": "2027-10-01", "end": "2027-10-31"},
    {"key": "2027-11", "label_en": "Nov 2027 (1–12)", "label_bn": "নভে ২০২৭ (১–১২)", "start": "2027-11-01", "end": "2027-11-12"},
]

MONTH_ABBR = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
DAY_NAMES_EN = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


def to_bangla_digits(text: str) -> str:
    """Convert ASCII digits 0-9 to Bangla digits."""
    return str(text).translate(BN_DIGITS)


def format_num(value: object, bangla_digits: bool = False) -> str:
    """Format a value with optional Bangla digits."""
    s = str(value)
    return to_bangla_digits(s) if bangla_digits else s


def all_tracking_dates() -> list[str]:
    """Return the 365 YYYY-MM-DD dates from START_DATE to END_DATE inclusive."""
    start = date.fromisoformat(START_DATE)
    end = date.fromisoformat(END_DATE)
    out: list[str] = []
    cur = start
    while cur <= end:
        out.append(cur.isoformat())
        cur += timedelta(days=1)
    return out


ALL_DATES: list[str] = all_tracking_dates()


def get_dhaka_now() -> datetime:
    """Return current datetime in Asia/Dhaka."""
    return datetime.now(DHAKA_TZ)


def get_dhaka_today() -> str:
    """Return today's date in Asia/Dhaka as YYYY-MM-DD."""
    return get_dhaka_now().date().isoformat()


def get_dhaka_now_hhmm() -> str:
    """Return current time in Asia/Dhaka as HH:MM (24-hour)."""
    return get_dhaka_now().strftime("%H:%M")


def parse_hhmm_to_minutes(hhmm: str) -> Optional[int]:
    """Parse HH:MM into minutes since midnight, or None if invalid."""
    if not hhmm or len(hhmm) != 5 or hhmm[2] != ":":
        return None
    try:
        h, m = int(hhmm[:2]), int(hhmm[3:])
        if 0 <= h <= 23 and 0 <= m <= 59:
            return h * 60 + m
    except ValueError:
        return None
    return None


def format_12h(hhmm: str, bangla_digits: bool = False) -> str:
    """Format HH:MM (24h) as hh:mm AM/PM."""
    mins = parse_hhmm_to_minutes(hhmm)
    if mins is None:
        return ""
    h24, m = divmod(mins, 60)
    ampm = "PM" if h24 >= 12 else "AM"
    h12 = 12 if h24 % 12 == 0 else h24 % 12
    out = f"{h12:02d}:{m:02d} {ampm}"
    return to_bangla_digits(out) if bangla_digits else out


def format_duration_hmm(total_minutes: Optional[int], bangla_digits: bool = False) -> str:
    """Format minutes as h:mm."""
    if total_minutes is None:
        return ""
    abs_m = max(0, int(round(total_minutes)))
    h, m = divmod(abs_m, 60)
    out = f"{h}:{m:02d}"
    return to_bangla_digits(out) if bangla_digits else out


def month_year_label(ymd: str) -> str:
    """Return Mon-YYYY label for a YYYY-MM-DD date."""
    y, m, _ = map(int, ymd.split("-"))
    return f"{MONTH_ABBR[m - 1]}-{y}"


def compute_day_row(
    ymd: str,
    entry: Optional[DailyEntry],
    holiday_map: dict[str, list[ResolvedHoliday]],
    settings: AppSettings,
) -> ComputedDayRow:
    """Compute all derived fields for a single date."""
    dt = date.fromisoformat(ymd)
    wday = dt.weekday()  # Mon=0 .. Fri=4, Sat=5, Sun=6
    is_weekend = wday in settings.weekend_days
    hols = holiday_map.get(ymd, [])
    is_holiday = len(hols) > 0
    hol_names_en = " / ".join(h.name_en for h in hols)
    hol_names_bn = " / ".join(h.name_bn for h in hols)

    if is_holiday:
        day_type = "Govt Holiday"
    elif is_weekend:
        day_type = "Weekend"
    else:
        day_type = "Working Day"

    # Overlap rule: holiday-on-weekend counts once under Weekend in summaries
    if is_weekend:
        summary_bucket = "weekend"
    elif is_holiday:
        summary_bucket = "holiday"
    else:
        summary_bucket = "working"

    e_time = entry.entry_time if entry else ""
    o_time = entry.out_time if entry else ""

    e_min = parse_hhmm_to_minutes(e_time)
    o_min = parse_hhmm_to_minutes(o_time)
    work_minutes: Optional[int] = None
    is_overnight = False
    if e_min is not None and o_min is not None:
        if o_min >= e_min:
            work_minutes = o_min - e_min
        else:
            work_minutes = (o_min + 1440) - e_min
            is_overnight = True

    std_e = parse_hhmm_to_minutes(settings.standard_entry)
    std_e = 540 if std_e is None else std_e
    std_o = parse_hhmm_to_minutes(settings.standard_out)
    std_o = 1020 if std_o is None else std_o
    grace = max(0, int(settings.grace_minutes or 0))

    is_late = e_min is not None and e_min > (std_e + grace)
    late_minutes = (e_min - std_e) if is_late and e_min is not None else 0
    is_early_out = o_min is not None and not is_overnight and o_min < std_o
    early_out_minutes = (std_o - o_min) if is_early_out and o_min is not None else 0

    punctuality_key = ""
    punctuality_tone = ""
    if e_min is not None or o_min is not None:
        if is_late and is_early_out:
            punctuality_key = "late_and_early"
            punctuality_tone = "red"
        elif is_late:
            punctuality_key = "late"
            punctuality_tone = "amber"
        elif is_early_out:
            punctuality_key = "early_out"
            punctuality_tone = "orange"
        elif e_min is not None and o_min is not None:
            punctuality_key = "on_time"
            punctuality_tone = "green"
        elif e_min is not None:
            punctuality_key = "on_time_in"
            punctuality_tone = "green"
        else:
            punctuality_key = "on_time_out"
            punctuality_tone = "green"

    if day_type == "Govt Holiday":
        status = "Holiday"
        status_locked = True
    elif day_type == "Weekend":
        status = "Weekend"
        status_locked = True
    else:
        status = entry.status if entry else ""
        status_locked = False

    if day_type == "Govt Holiday":
        reason = hol_names_bn if settings.lang == "bn" else hol_names_en
    else:
        reason = entry.reason if entry else ""

    notes = entry.notes if entry else ""

    return ComputedDayRow(
        date=ymd,
        month_year=month_year_label(ymd),
        day_name=DAY_NAMES_EN[wday],
        weekday_idx=wday,
        is_weekend=is_weekend,
        is_holiday=is_holiday,
        also_holiday=is_weekend and is_holiday,
        holiday_names_en=hol_names_en,
        holiday_names_bn=hol_names_bn,
        day_type=day_type,
        summary_bucket=summary_bucket,
        entry_time=e_time,
        out_time=o_time,
        work_minutes=work_minutes,
        is_overnight=is_overnight,
        is_late=is_late,
        late_minutes=late_minutes,
        is_early_out=is_early_out,
        early_out_minutes=early_out_minutes,
        punctuality_key=punctuality_key,
        punctuality_tone=punctuality_tone,
        status=status,
        status_locked=status_locked,
        reason=reason,
        notes=notes,
    )


def compute_all_rows(
    entries_map: dict[str, DailyEntry],
    holidays: list[HolidayItem],
    settings: AppSettings,
) -> list[ComputedDayRow]:
    """Compute derived rows for all 365 days."""
    hol_map = resolve_active_holidays(holidays, settings.moon_offsets)
    return [compute_day_row(d, entries_map.get(d), hol_map, settings) for d in ALL_DATES]


def compute_monthly_summaries(
    rows: list[ComputedDayRow],
    today_str: str,
) -> list[MonthlyPeriodSummary]:
    """Aggregate 13 monthly period summaries from computed daily rows."""
    summaries: list[MonthlyPeriodSummary] = []
    for p in PERIODS:
        p_rows = [r for r in rows if p["start"] <= r.date <= p["end"]]
        weekends = sum(1 for r in p_rows if r.summary_bucket == "weekend")
        holidays = sum(1 for r in p_rows if r.summary_bucket == "holiday")
        working_days = sum(1 for r in p_rows if r.summary_bucket == "working")
        elapsed_working = sum(1 for r in p_rows if r.summary_bucket == "working" and r.date <= today_str)

        present = 0.0
        cl = 0.0
        sl = 0.0
        el_other = 0.0
        late = 0
        early_out = 0
        work_mins: list[int] = []

        for r in p_rows:
            if r.status in ("Present", "Work From Home"):
                present += 1.0
            elif r.status == "Half Day":
                present += 0.5
                el_other += 0.5
            elif r.status == "Casual Leave":
                cl += 1.0
            elif r.status == "Sick Leave":
                sl += 1.0
            elif r.status == "Earned Leave":
                el_other += 1.0

            if r.is_late:
                late += 1
            if r.is_early_out:
                early_out += 1
            if r.work_minutes is not None:
                work_mins.append(r.work_minutes)

        total_leave = cl + sl + el_other
        avg_mins = round(sum(work_mins) / len(work_mins)) if work_mins else None
        att_pct = (present / elapsed_working) * 100.0 if elapsed_working > 0 else None

        summaries.append(
            MonthlyPeriodSummary(
                key=p["key"],
                label_en=p["label_en"],
                label_bn=p["label_bn"],
                start=p["start"],
                end=p["end"],
                total_days=len(p_rows),
                weekends=weekends,
                holidays=holidays,
                working_days=working_days,
                elapsed_working_days=elapsed_working,
                present=present,
                late=late,
                early_out=early_out,
                avg_minutes=avg_mins,
                casual_leave=cl,
                sick_leave=sl,
                earned_other_leave=el_other,
                total_leave=total_leave,
                attendance_pct=att_pct,
            )
        )
    return summaries


def compute_overall_kpis(
    rows: list[ComputedDayRow],
    summaries: list[MonthlyPeriodSummary],
    today_str: str,
) -> OverallKPIs:
    """Compute overall KPIs, on-time streak, and next-holiday countdown."""
    total_present = sum(s.present for s in summaries)
    elapsed_working = sum(s.elapsed_working_days for s in summaries)
    total_leave = sum(s.total_leave for s in summaries)
    late_count = sum(s.late for s in summaries)
    early_out_count = sum(s.early_out for s in summaries)

    logged_mins = [r.work_minutes for r in rows if r.work_minutes is not None]
    avg_minutes = round(sum(logged_mins) / len(logged_mins)) if logged_mins else None
    overall_att_pct = (total_present / elapsed_working) * 100.0 if elapsed_working > 0 else None

    cur_period = next((s for s in summaries if s.start <= today_str <= s.end), None)
    cur_pct = cur_period.attendance_pct if cur_period else None
    cur_lbl_en = cur_period.label_en if cur_period else "Outside range"
    cur_lbl_bn = cur_period.label_bn if cur_period else "সময়সীমার বাইরে"

    # On-time streak (consecutive working days up to today that were Present/WFH and not late)
    streak = 0
    for r in reversed([x for x in rows if x.date <= today_str and x.summary_bucket == "working"]):
        if r.status in ("Present", "Work From Home") and not r.is_late and r.entry_time:
            streak += 1
        elif r.status == "" and r.date == today_str:
            continue
        else:
            break

    # Next holiday countdown
    next_hol = next((r for r in rows if r.date >= today_str and r.is_holiday), None)
    if next_hol:
        days_left = (date.fromisoformat(next_hol.date) - date.fromisoformat(today_str)).days
        nh_en = next_hol.holiday_names_en
        nh_bn = next_hol.holiday_names_bn
        nh_date = next_hol.date
    else:
        days_left = None
        nh_en = "None in range"
        nh_bn = "কোনো ছুটি নেই"
        nh_date = ""

    return OverallKPIs(
        overall_att_pct=overall_att_pct,
        current_month_pct=cur_pct,
        current_month_label_en=cur_lbl_en,
        current_month_label_bn=cur_lbl_bn,
        total_present=total_present,
        elapsed_working_days=elapsed_working,
        total_leave=total_leave,
        avg_minutes=avg_minutes,
        late_count=late_count,
        early_out_count=early_out_count,
        on_time_streak=streak,
        next_holiday_name_en=nh_en,
        next_holiday_name_bn=nh_bn,
        next_holiday_date=nh_date,
        next_holiday_days=days_left,
    )
