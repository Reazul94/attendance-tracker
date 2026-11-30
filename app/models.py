"""Data models for AttendX – Personal Attendance Tracker."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class AppSettings:
    """Global application settings persisted in SQLite."""

    standard_entry: str = "09:00"
    standard_out: str = "17:00"
    grace_minutes: int = 0
    theme: str = "system"  # "light" | "dark" | "system"
    lang: str = "en"  # "en" | "bn"
    bangla_digits: bool = False
    weekend_days: list[int] = field(default_factory=lambda: [4, 5])  # Python weekday: Mon=0 .. Fri=4, Sat=5
    lan_mode: bool = False
    port: int = 8085
    lan_ip_override: str = ""
    https_mode: bool = False
    qr_secret: str = ""
    qr_expiry_seconds: int = 120
    pin_hash: str = ""
    collapsed_months: list[str] = field(
        default_factory=lambda: [
            "Dec-2026", "Jan-2027", "Feb-2027", "Mar-2027", "Apr-2027",
            "May-2027", "Jun-2027", "Jul-2027", "Aug-2027", "Sep-2027",
            "Oct-2027", "Nov-2027",
        ]
    )
    desktop_reminders: bool = False
    moon_offsets: dict[str, int] = field(
        default_factory=lambda: {
            "shab_e_barat": 0,
            "shab_e_qadr": 0,
            "eid_ul_fitr": 0,
            "eid_ul_azha": 0,
            "ashura_milad": 0,
        }
    )


@dataclass
class HolidayItem:
    """A configured holiday entry (gazette or custom)."""

    id: str
    base_date: str
    name_en: str
    name_bn: str
    category: str  # "Fixed Govt Holiday" | "Moon-Dependent Muslim" | "Custom Holiday"
    moon_group: Optional[str] = None
    enabled: bool = True
    custom: bool = False


@dataclass
class ResolvedHoliday:
    """A holiday resolved to its final active date after moon offset."""

    id: str
    base_date: str
    final_date: str
    offset: int
    name_en: str
    name_bn: str
    category: str
    moon_group: Optional[str]
    enabled: bool
    custom: bool


@dataclass
class DailyEntry:
    """User-entered attendance data for a single date."""

    date: str
    entry_time: str = ""
    out_time: str = ""
    status: str = ""
    reason: str = ""
    notes: str = ""


@dataclass
class ComputedDayRow:
    """Derived attendance row for display and reporting."""

    date: str
    month_year: str
    day_name: str
    weekday_idx: int
    is_weekend: bool
    is_holiday: bool
    also_holiday: bool
    holiday_names_en: str
    holiday_names_bn: str
    day_type: str  # "Working Day" | "Weekend" | "Govt Holiday"
    summary_bucket: str  # "working" | "weekend" | "holiday"
    entry_time: str
    out_time: str
    work_minutes: Optional[int]
    is_overnight: bool
    is_late: bool
    late_minutes: int
    is_early_out: bool
    early_out_minutes: int
    punctuality_key: str  # "" | "on_time" | "on_time_in" | "on_time_out" | "late" | "early_out" | "late_and_early"
    punctuality_tone: str  # "" | "green" | "amber" | "orange" | "red"
    status: str
    status_locked: bool
    reason: str
    notes: str


@dataclass
class MonthlyPeriodSummary:
    """Aggregated summary for one reporting period."""

    key: str
    label_en: str
    label_bn: str
    start: str
    end: str
    total_days: int
    weekends: int
    holidays: int
    working_days: int
    elapsed_working_days: int
    present: float
    late: int
    early_out: int
    avg_minutes: Optional[int]
    casual_leave: float
    sick_leave: float
    earned_other_leave: float
    total_leave: float
    attendance_pct: Optional[float]


@dataclass
class OverallKPIs:
    """Dashboard-level KPI metrics."""

    overall_att_pct: Optional[float]
    current_month_pct: Optional[float]
    current_month_label_en: str
    current_month_label_bn: str
    total_present: float
    elapsed_working_days: int
    total_leave: float
    avg_minutes: Optional[int]
    late_count: int
    early_out_count: int
    on_time_streak: int
    next_holiday_name_en: str
    next_holiday_name_bn: str
    next_holiday_date: str
    next_holiday_days: Optional[int]
