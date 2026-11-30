"""Bangladesh 2026-2027 holidays and moon-sighting offset resolution."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Iterable

from app.models import HolidayItem, ResolvedHoliday

MOON_GROUPS: list[dict[str, str]] = [
    {"id": "shab_e_barat", "label_en": "Shab-e-Barat", "label_bn": "শবে বরাত"},
    {"id": "shab_e_qadr", "label_en": "Shab-e-Qadr", "label_bn": "শবে কদর"},
    {"id": "eid_ul_fitr", "label_en": "Eid-ul-Fitr", "label_bn": "ঈদুল ফিতর"},
    {"id": "eid_ul_azha", "label_en": "Eid-ul-Azha", "label_bn": "ঈদুল আজহা"},
    {"id": "ashura_milad", "label_en": "Ashura & Eid-e-Miladunnabi", "label_bn": "আশুরা ও ঈদে মিলাদুন্নবী"},
]


def default_holidays() -> list[HolidayItem]:
    """Return the pre-populated 2026-2027 Bangladesh holiday list."""
    raw = [
        ("h_victory_2026", "2026-12-16", "Victory Day", "বিজয় দিবস", "Fixed Govt Holiday", None),
        ("h_christmas_2026", "2026-12-25", "Christmas Day", "বড়দিন", "Fixed Govt Holiday", None),
        ("h_shab_barat_2027", "2027-01-24", "Shab-e-Barat", "শবে বরাত", "Moon-Dependent Muslim", "shab_e_barat"),
        ("h_shaheed_2027", "2027-02-21", "Shaheed Day & International Mother Language Day", "শহীদ দিবস ও আন্তর্জাতিক মাতৃভাষা দিবস", "Fixed Govt Holiday", None),
        ("h_jumatul_2027", "2027-03-05", "Jumatul Bida", "জুমাতুল বিদা", "Fixed Govt Holiday", None),
        ("h_shab_qadr_2027", "2027-03-07", "Shab-e-Qadr", "শবে কদর", "Moon-Dependent Muslim", "shab_e_qadr"),
        ("h_eid_fitr_1", "2027-03-08", "Eid-ul-Fitr (Day 1)", "ঈদুল ফিতর (১ম দিন)", "Moon-Dependent Muslim", "eid_ul_fitr"),
        ("h_eid_fitr_2", "2027-03-09", "Eid-ul-Fitr (Day 2)", "ঈদুল ফিতর (২য় দিন)", "Moon-Dependent Muslim", "eid_ul_fitr"),
        ("h_eid_fitr_3", "2027-03-10", "Eid-ul-Fitr (Day 3)", "ঈদুল ফিতর (৩য় দিন)", "Moon-Dependent Muslim", "eid_ul_fitr"),
        ("h_eid_fitr_4", "2027-03-11", "Eid-ul-Fitr (Day 4)", "ঈদুল ফিতর (৪র্থ দিন)", "Moon-Dependent Muslim", "eid_ul_fitr"),
        ("h_eid_fitr_5", "2027-03-12", "Eid-ul-Fitr (Day 5)", "ঈদুল ফিতর (৫ম দিন)", "Moon-Dependent Muslim", "eid_ul_fitr"),
        ("h_indep_2027", "2027-03-26", "Independence Day", "স্বাধীনতা দিবস", "Fixed Govt Holiday", None),
        ("h_baishakh_2027", "2027-04-14", "Pahela Baishakh", "পহেলা বৈশাখ", "Fixed Govt Holiday", None),
        ("h_mayday_2027", "2027-05-01", "May Day", "মে দিবস", "Fixed Govt Holiday", None),
        ("h_eid_azha_1", "2027-05-15", "Eid-ul-Azha (Day 1)", "ঈদুল আজহা (১ম দিন)", "Moon-Dependent Muslim", "eid_ul_azha"),
        ("h_eid_azha_2", "2027-05-16", "Eid-ul-Azha (Day 2)", "ঈদুল আজহা (২য় দিন)", "Moon-Dependent Muslim", "eid_ul_azha"),
        ("h_eid_azha_3", "2027-05-17", "Eid-ul-Azha (Day 3)", "ঈদুল আজহা (৩য় দিন)", "Moon-Dependent Muslim", "eid_ul_azha"),
        ("h_eid_azha_4", "2027-05-18", "Eid-ul-Azha (Day 4)", "ঈদুল আজহা (৪র্থ দিন)", "Moon-Dependent Muslim", "eid_ul_azha"),
        ("h_eid_azha_5", "2027-05-19", "Eid-ul-Azha (Day 5)", "ঈদুল আজহা (৫ম দিন)", "Moon-Dependent Muslim", "eid_ul_azha"),
        ("h_eid_azha_6", "2027-05-20", "Eid-ul-Azha (Day 6)", "ঈদুল আজহা (৬ষ্ঠ দিন)", "Moon-Dependent Muslim", "eid_ul_azha"),
        ("h_buddha_2027", "2027-05-20", "Buddha Purnima", "বুদ্ধ পূর্ণিমা", "Fixed Govt Holiday", None),
        ("h_ashura_2027", "2027-06-16", "Ashura", "আশুরা", "Moon-Dependent Muslim", "ashura_milad"),
        ("h_july_2027", "2027-08-05", "July Mass Uprising Day", "জুলাই গণ-অভ্যুত্থান দিবস", "Fixed Govt Holiday", None),
        ("h_milad_2027", "2027-08-15", "Eid-e-Miladunnabi", "ঈদে মিলাদুন্নবী", "Moon-Dependent Muslim", "ashura_milad"),
        ("h_janmashtami_2027", "2027-08-25", "Janmashtami", "জন্মাষ্টমী", "Fixed Govt Holiday", None),
        ("h_durga_1", "2027-10-09", "Durga Puja (Nabami)", "দুর্গাপূজা (নবমী)", "Fixed Govt Holiday", None),
        ("h_durga_2", "2027-10-10", "Durga Puja (Bijoya Dashami)", "দুর্গাপূজা (বিজয়া দশমী)", "Fixed Govt Holiday", None),
        ("h_solidarity_2027", "2027-11-07", "National Revolution & Solidarity Day", "জাতীয় বিপ্লব ও সংহতি দিবস", "Fixed Govt Holiday", None),
    ]
    return [
        HolidayItem(
            id=hid,
            base_date=bdate,
            name_en=nen,
            name_bn=nbn,
            category=cat,
            moon_group=mgrp,
            enabled=True,
            custom=False,
        )
        for hid, bdate, nen, nbn, cat, mgrp in raw
    ]


def add_days_ymd(ymd: str, delta: int) -> str:
    """Add delta days to a YYYY-MM-DD date string safely."""
    y, m, d = map(int, ymd.split("-"))
    dt = date(y, m, d) + timedelta(days=delta)
    return dt.isoformat()


def resolve_active_holidays(
    holidays: Iterable[HolidayItem],
    offsets: dict[str, int],
) -> dict[str, list[ResolvedHoliday]]:
    """Resolve enabled holidays to their final active dates keyed by YYYY-MM-DD."""
    resolved_map: dict[str, list[ResolvedHoliday]] = {}
    for h in holidays:
        if not h.enabled or not h.base_date:
            continue
        offset = int(offsets.get(h.moon_group, 0)) if h.moon_group else 0
        final_date = add_days_ymd(h.base_date, offset)
        item = ResolvedHoliday(
            id=h.id,
            base_date=h.base_date,
            final_date=final_date,
            offset=offset,
            name_en=h.name_en,
            name_bn=h.name_bn,
            category=h.category,
            moon_group=h.moon_group,
            enabled=h.enabled,
            custom=h.custom,
        )
        resolved_map.setdefault(final_date, []).append(item)
    return resolved_map
