"""Bilingual (English / বাংলা) translation dictionary and helpers for AttendX."""

from __future__ import annotations

from app.logic import format_num

STRINGS: dict[str, dict[str, str]] = {
    "en": {
        "app_name": "AttendX",
        "app_sub": "Personal Attendance Tracker (13 Nov 2026 – 12 Nov 2027)",
        "nav_dashboard": "Dashboard",
        "nav_daily": "Daily Log",
        "nav_holidays": "Holidays",
        "nav_reports": "Reports",
        "nav_qr": "QR Check-In",
        "nav_guide": "Guide & Data",
        "nav_settings": "Settings",
        "today": "Today",
        "check_in_now": "Check-In Now",
        "check_out_now": "Check-Out Now",
        "not_checked_in": "Not checked in",
        "not_checked_out": "Not checked out",
        "logged": "logged",
        "elapsed": "elapsed",
        "kpi_overall_att": "Overall Attendance",
        "kpi_present_days": "Present Days",
        "kpi_leaves": "Leaves Taken",
        "kpi_avg_hours": "Avg Working Hours",
        "kpi_late": "Late Entries",
        "kpi_early": "Early Departures",
        "kpi_streak": "On-Time Streak",
        "kpi_next_holiday": "Next Holiday",
        "days": "days",
        "heatmap_title": "Full-Year Attendance Heatmap (Nov 2026 – Nov 2027)",
        "std_entry": "Standard Entry",
        "std_out": "Standard Out",
        "grace_min": "Grace (min)",
        "all_months": "All Months",
        "all_day_types": "All Day Types",
        "all_statuses": "All Statuses",
        "search_ph": "Search notes or reason...",
        "only_exceptions": "Only exceptions (late/early/leave)",
        "jump_today": "Jump to Today",
        "expand_all": "Expand All",
        "collapse_all": "Collapse All",
        "clear_filters": "Clear Filters",
        "undo": "Undo",
        "saved": "Saved",
        "undid": "Undid last change",
        "col_date": "Date",
        "col_month_year": "Month-Year",
        "col_day": "Day",
        "col_day_type": "Day Type",
        "col_entry": "Entry Time",
        "col_out": "Out Time",
        "col_hours": "Hours",
        "col_punct": "Punctuality",
        "col_status": "Attendance Status",
        "col_reason": "Holiday / Leave Reason",
        "col_notes": "Notes",
        "now": "Now",
        "clear": "Clear",
        "also_holiday": "Also holiday",
        "overnight_warn": "Overnight shift",
        "bulk_apply_status": "Apply Status",
        "bulk_fill_times": "Fill Times",
        "moon_title": "Moon-Sighting Offset Control Panel",
        "moon_note": "Moon-dependent Islamic holiday dates are provisional until the official Bangladesh gazette. Adjusting an offset updates all pages immediately.",
        "reset_offsets": "Reset Offsets",
        "holidays_title": "Bangladesh Holidays (2026 – 2027)",
        "add_custom_holiday": "+ Add Custom Holiday",
        "col_active": "Active",
        "col_base_date": "Base Gazette Date",
        "col_offset": "Moon Offset",
        "col_final_date": "Final Active Date",
        "col_hol_name": "Holiday Name",
        "col_category": "Category",
        "col_actions": "Actions",
        "rep_title": "Monthly Summary Dashboard",
        "rep_period": "Month / Period",
        "rep_total": "Total Days",
        "rep_weekends": "Weekends",
        "rep_holidays": "Govt Holidays",
        "rep_working": "Working Days",
        "rep_present": "Present (P)",
        "rep_late": "Late",
        "rep_early": "Early Out",
        "rep_avg_hrs": "Avg Hours",
        "rep_cl": "Casual Leave",
        "rep_sl": "Sick Leave",
        "rep_el": "Earned/Other",
        "rep_total_leave": "Total Leave",
        "rep_att_pct": "Attendance %",
        "grand_total": "Grand Total / Average",
        "upcoming": "Upcoming",
        "export_json": "Export JSON",
        "export_csv": "Export CSV",
        "export_excel": "Export Excel",
        "export_pdf": "Export PDF",
        "import_json": "Import JSON",
        "qr_title": "QR Code Check-In / Check-Out",
        "qr_desc": "Scan from your phone (same Wi-Fi with LAN mode enabled) or use the built-in camera scanner. Scanning stamps Asia/Dhaka time in SQLite and auto-closes this pop-up.",
        "qr_mode_auto": "Smart Auto (In/Out)",
        "qr_mode_in": "Check-In Only",
        "qr_mode_out": "Check-Out Only",
        "qr_download_svg": "Download SVG",
        "qr_download_png": "Download PNG",
        "qr_copy_link": "Copy Link",
        "qr_scan_cam": "Scan QR (Camera)",
        "qr_stop_cam": "Stop Camera",
        "qr_wifi_warn": "Security: Anyone on the same Wi-Fi with this link & secret token can stamp your attendance.",
        "qr_lan_off_warn": "LAN Mode is currently OFF (bound to 127.0.0.1). Enable LAN Mode in Settings for phone scanning.",
        "qr_confirm_title": "Attendance Recorded",
        "qr_already": "Already recorded at",
        "settings_title": "Settings & Data Management",
        "set_office": "Office Hours & Calendar",
        "set_network": "Network, QR Security & Reminders",
        "set_backup": "Backup, Restore & Reset",
        "open_db_folder": "Open DB Folder",
        "reset_all": "Reset All Data",
        "guide_title": "AttendX Guide & How Your Data Is Saved",
        "guide_saved_title": "How Your Data Is Saved (SQLite & Backups)",
    },
    "bn": {
        "app_name": "AttendX",
        "app_sub": "ব্যক্তিগত হাজিরা ট্র্যাকার (১৩ নভে ২০২৬ – ১২ নভে ২০২৭)",
        "nav_dashboard": "ড্যাশবোর্ড",
        "nav_daily": "দৈনিক লগ",
        "nav_holidays": "ছুটির তালিকা",
        "nav_reports": "রিপোর্ট",
        "nav_qr": "QR চেক-ইন",
        "nav_guide": "নির্দেশিকা ও ডেটা",
        "nav_settings": "সেটিংস",
        "today": "আজ",
        "check_in_now": "এখনই চেক-ইন",
        "check_out_now": "এখনই চেক-আউট",
        "not_checked_in": "চেক-ইন করা হয়নি",
        "not_checked_out": "চেক-আউট করা হয়নি",
        "logged": "মোট সময়",
        "elapsed": "চলমান",
        "kpi_overall_att": "মোট উপস্থিতি",
        "kpi_present_days": "উপস্থিত দিন",
        "kpi_leaves": "মোট ছুটি",
        "kpi_avg_hours": "গড় কর্মঘণ্টা",
        "kpi_late": "দেরি প্রবেশ",
        "kpi_early": "আগে প্রস্থান",
        "kpi_streak": "সময়মতো ধারা",
        "kpi_next_holiday": "পরবর্তী ছুটি",
        "days": "দিন",
        "heatmap_title": "পূর্ণ বছরের উপস্থিতি হিটম্যাপ (নভে ২০২৬ – নভে ২০২৭)",
        "std_entry": "অফিস শুরুর সময়",
        "std_out": "অফিস শেষের সময়",
        "grace_min": "গ্রেস (মিনিট)",
        "all_months": "সব মাস",
        "all_day_types": "সব ধরনের দিন",
        "all_statuses": "সব অবস্থা",
        "search_ph": "নোট বা কারণ খুঁজুন...",
        "only_exceptions": "শুধু ব্যতিক্রম (দেরি/আগে/ছুটি)",
        "jump_today": "আজকের দিনে যান",
        "expand_all": "সব খুলুন",
        "collapse_all": "সব গুটিয়ে রাখুন",
        "clear_filters": "ফিল্টার মুছুন",
        "undo": "পূর্বাবস্থায় ফেরান",
        "saved": "সংরক্ষিত হয়েছে",
        "undid": "শেষ পরিবর্তন বাতিল হয়েছে",
        "col_date": "তারিখ",
        "col_month_year": "মাস-বছর",
        "col_day": "বার",
        "col_day_type": "দিনের ধরন",
        "col_entry": "প্রবেশের সময়",
        "col_out": "বের হওয়ার সময়",
        "col_hours": "ঘণ্টা",
        "col_punct": "সময়ানুবর্তিতা",
        "col_status": "হাজিরার অবস্থা",
        "col_reason": "ছুটি / অনুপস্থিতির কারণ",
        "col_notes": "নোট",
        "now": "এখন",
        "clear": "মুছুন",
        "also_holiday": "সরকারি ছুটিও",
        "overnight_warn": "রাতের শিফট",
        "bulk_apply_status": "স্ট্যাটাস দিন",
        "bulk_fill_times": "সময় বসান",
        "moon_title": "চাঁদ দেখা অনুযায়ী ছুটি সমন্বয় প্যানেল",
        "moon_note": "চাঁদ দেখার ওপর নির্ভরশীল ইসলামিক ছুটির তারিখ সরকারি গেজেট না আসা পর্যন্ত সম্ভাব্য। অফসেট বদলালে সব পেজ সাথে সাথে আপডেট হবে।",
        "reset_offsets": "অফসেট রিসেট",
        "holidays_title": "বাংলাদেশের সরকারি ছুটি (২০২৬ – ২০২৭)",
        "add_custom_holiday": "+ কাস্টম ছুটি যোগ করুন",
        "col_active": "সক্রিয়",
        "col_base_date": "গেজেট তারিখ",
        "col_offset": "চাঁদের অফসেট",
        "col_final_date": "চূড়ান্ত তারিখ",
        "col_hol_name": "ছুটির নাম",
        "col_category": "ধরন",
        "col_actions": "অ্যাকশন",
        "rep_title": "মাসিক সারসংক্ষেপ ড্যাশবোর্ড",
        "rep_period": "মাস / সময়কাল",
        "rep_total": "মোট দিন",
        "rep_weekends": "সাপ্তাহিক ছুটি",
        "rep_holidays": "সরকারি ছুটি",
        "rep_working": "কর্মদিবস",
        "rep_present": "উপস্থিত (P)",
        "rep_late": "দেরি",
        "rep_early": "আগে প্রস্থান",
        "rep_avg_hrs": "গড় ঘণ্টা",
        "rep_cl": "নৈমিত্তিক ছুটি",
        "rep_sl": "অসুস্থতা ছুটি",
        "rep_el": "অর্জিত/অন্যান্য",
        "rep_total_leave": "মোট ছুটি",
        "rep_att_pct": "উপস্থিতি %",
        "grand_total": "সর্বমোট / গড়",
        "upcoming": "আসন্ন",
        "export_json": "JSON এক্সপোর্ট",
        "export_csv": "CSV এক্সপোর্ট",
        "export_excel": "Excel এক্সপোর্ট",
        "export_pdf": "PDF এক্সপোর্ট",
        "import_json": "JSON ইমপোর্ট",
        "qr_title": "QR কোড দিয়ে চেক-ইন / চেক-আউট",
        "qr_desc": "একই ওয়াই-ফাইতে থাকা মোবাইল থেকে স্ক্যান করুন অথবা বিল্ট-ইন ক্যামেরা স্ক্যানার ব্যবহার করুন। স্ক্যান হলে SQLite-এ এশিয়া/ঢাকা সময় সেভ হবে এবং পপ-আপ নিজে থেকেই বন্ধ হবে।",
        "qr_mode_auto": "স্মার্ট অটো (ইন/আউট)",
        "qr_mode_in": "শুধু চেক-ইন",
        "qr_mode_out": "শুধু চেক-আউট",
        "qr_download_svg": "SVG ডাউনলোড",
        "qr_download_png": "PNG ডাউনলোড",
        "qr_copy_link": "লিংক কপি",
        "qr_scan_cam": "QR স্ক্যান (ক্যামেরা)",
        "qr_stop_cam": "ক্যামেরা বন্ধ",
        "qr_wifi_warn": "সতর্কতা: একই ওয়াই-ফাইতে থাকা কেউ এই লিংক ও সিক্রেট টোকেন পেলে হাজিরা স্ট্যাম্প করতে পারবে।",
        "qr_lan_off_warn": "LAN মোড বর্তমানে বন্ধ (127.0.0.1)। মোবাইল থেকে স্ক্যান করতে Settings-এ LAN Mode চালু করুন।",
        "qr_confirm_title": "হাজিরা সংরক্ষিত হয়েছে",
        "qr_already": "ইতিমধ্যে রেকর্ড করা হয়েছে:",
        "settings_title": "সেটিংস ও ডেটা ব্যবস্থাপনা",
        "set_office": "অফিস সময় ও ক্যালেন্ডার",
        "set_network": "নেটওয়ার্ক, QR নিরাপত্তা ও রিমাইন্ডার",
        "set_backup": "ব্যাকআপ, রিস্টোর ও রিসেট",
        "open_db_folder": "DB ফোল্ডার খুলুন",
        "reset_all": "সব ডেটা রিসেট",
        "guide_title": "AttendX ব্যবহার নির্দেশিকা ও ডেটা সংরক্ষণ",
        "guide_saved_title": "আপনার ডেটা কীভাবে সংরক্ষণ করা হয় (SQLite ও ব্যাকআপ)",
    },
}

DAY_TYPE_BN = {
    "Working Day": "কর্মদিবস",
    "Weekend": "সাপ্তাহিক ছুটি",
    "Govt Holiday": "সরকারি ছুটি",
}

STATUS_BN = {
    "": "— নির্বাচন করুন —",
    "Present": "উপস্থিত",
    "Work From Home": "বাসা থেকে কাজ (WFH)",
    "Half Day": "অর্ধদিবস",
    "Casual Leave": "নৈমিত্তিক ছুটি",
    "Sick Leave": "অসুস্থতা ছুটি",
    "Earned Leave": "অর্জিত ছুটি",
    "Weekend": "সাপ্তাহিক ছুটি",
    "Holiday": "সরকারি ছুটি",
}

DAY_BN = {
    "Monday": "সোমবার",
    "Tuesday": "মঙ্গলবার",
    "Wednesday": "বুধবার",
    "Thursday": "বৃহস্পতিবার",
    "Friday": "শুক্রবার",
    "Saturday": "শনিবার",
    "Sunday": "রবিবার",
}

MONTH_YEAR_BN = {
    "Jan": "জানু", "Feb": "ফেব্রু", "Mar": "মার্চ", "Apr": "এপ্রিল",
    "May": "মে", "Jun": "জুন", "Jul": "জুলাই", "Aug": "আগস্ট",
    "Sep": "সেপ্টে", "Oct": "অক্টো", "Nov": "নভে", "Dec": "ডিসে",
}

PUNCT_EN = {
    "on_time": "On Time",
    "on_time_in": "On Time (In)",
    "on_time_out": "On Time (Out)",
    "late": "Late",
    "early_out": "Early Out",
    "late_and_early": "Late & Early Out",
}

PUNCT_BN = {
    "on_time": "সময়মতো",
    "on_time_in": "সময়মতো (প্রবেশ)",
    "on_time_out": "সময়মতো (প্রস্থান)",
    "late": "দেরি",
    "early_out": "আগে প্রস্থান",
    "late_and_early": "দেরি ও আগে প্রস্থান",
}


def t(key: str, lang: str = "en") -> str:
    """Translate a UI key into English or Bangla."""
    return STRINGS.get(lang, STRINGS["en"]).get(key, STRINGS["en"].get(key, key))


def tr_day_type(val: str, lang: str) -> str:
    return DAY_TYPE_BN.get(val, val) if lang == "bn" else val


def tr_status(val: str, lang: str) -> str:
    if lang == "bn":
        return STATUS_BN.get(val, val)
    return "— Select —" if val == "" else val


def tr_day_name(val: str, lang: str) -> str:
    return DAY_BN.get(val, val) if lang == "bn" else val


def tr_month_year(val: str, lang: str, bangla_digits: bool = False) -> str:
    if lang == "bn" and "-" in val:
        m, y = val.split("-", 1)
        out = f"{MONTH_YEAR_BN.get(m, m)}-{y}"
    else:
        out = val
    return format_num(out, bangla_digits)


def tr_punctuality(key: str, dur_str: str, lang: str) -> str:
    if not key:
        return ""
    base = (PUNCT_BN if lang == "bn" else PUNCT_EN).get(key, key)
    if key in ("late", "early_out") and dur_str:
        return f"{base} ({dur_str})"
    return base
