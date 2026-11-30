"""Bilingual Guide & Data Storage page."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from nicegui import ui

from app.db import BACKUP_DIR, Database
from app.i18n import t
from app.models import AppSettings

ASSETS_DIR = Path(__file__).resolve().parent.parent.parent / "assets"


def _open_folder(path: Path) -> None:
    """Open the folder containing attendx.db in the OS file explorer."""
    folder = str(path.parent)
    try:
        if os.name == "nt":
            os.startfile(folder)  # type: ignore[attr-defined]
        else:
            subprocess.Popen(["xdg-open", folder])
    except Exception as exc:
        ui.notify(f"Could not open folder: {exc}", type="warning")


def render_guide_page(container: ui.column, db: Database, settings: AppSettings) -> None:
    """Render the bilingual Guide & Data Storage page."""
    lang = settings.lang
    is_bn = lang == "bn"
    img_path = ASSETS_DIR / "guide-workflow.jpg"

    container.clear()
    with container:
        with ui.card().classes("w-full p-5 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm"):
            with ui.row().classes("w-full items-center justify-between flex-wrap gap-4"):
                with ui.column().classes("flex-1 min-w-[260px] gap-2"):
                    ui.label(t("guide_title", lang)).classes("text-xl font-bold text-teal-700 dark:text-teal-300")
                    ui.label(
                        "AttendX হলো ১৩ নভেম্বর ২০২৬ – ১২ নভেম্বর ২০২৭ পর্যন্ত ব্যক্তিগত অফিস হাজিরা ট্র্যাক করার একটি সম্পূর্ণ অফলাইন পাইথন অ্যাপ।"
                        if is_bn
                        else "AttendX is a 100% offline Python + NiceGUI application for tracking your personal office attendance in Bangladesh (13 Nov 2026 – 12 Nov 2027)."
                    ).classes("text-sm text-slate-600 dark:text-slate-300")
                if img_path.exists():
                    ui.image(str(img_path)).classes("w-full max-w-md rounded-xl border border-slate-200 shadow-sm")

        # How your data is saved
        with ui.card().classes("w-full p-5 rounded-xl border-l-4 border-teal-600 bg-teal-50/60 dark:bg-teal-950/30 shadow-sm"):
            ui.label(t("guide_saved_title", lang)).classes("text-base font-bold text-teal-800 dark:text-teal-200 mb-2")
            with ui.row().classes("items-center gap-2 flex-wrap mb-2"):
                ui.label(f"SQLite DB: {db.db_path}").classes("text-xs font-mono bg-white dark:bg-slate-900 px-2 py-1 rounded border")
                ui.button(t("open_db_folder", lang), icon="folder_open", on_click=lambda: _open_folder(db.db_path)).props("outline color=teal dense")

            bullets = (
                [
                    "প্রতিটি পরিবর্তনের সাথে সাথে আপনার ডেটা লোকাল SQLite ফাইলে (attendx.db) স্বয়ংক্রিয়ভাবে সেভ হয়—কোনো ক্লাউড বা এক্সটার্নাল সার্ভারে যায় না।",
                    f"প্রতিদিন প্রথমবার চালু করলে '{BACKUP_DIR.name}/' ফোল্ডারে স্বয়ংক্রিয় ব্যাকআপ তৈরি হয় (সর্বশেষ ১৪টি রাখা হয়)।",
                    "attendx.db ও backups/ .gitignore-এ বাদ দেওয়া হয়েছে যাতে GitHub-এ আপনার ব্যক্তিগত ডেটা আপলোড না হয়।",
                    "সতর্কতা: attendx.db ফাইলটি ডিলিট করবেন না। নিয়মিত USB ড্রাইভ বা ক্লাউড ফোল্ডারে কপি করে রাখুন অথবা Export JSON ব্যবহার করুন।",
                ]
                if is_bn
                else [
                    "Every edit auto-saves immediately to your local SQLite database file (attendx.db). Nothing is uploaded anywhere.",
                    f"Automatic daily backups are saved in '{BACKUP_DIR.name}/' (keeping the last 14 snapshots).",
                    "attendx.db and backups/ are excluded in .gitignore so your private attendance data is never pushed to GitHub.",
                    "Warning: Do not delete attendx.db. Copy it to a USB drive or cloud folder regularly, or use Export JSON.",
                ]
            )
            for b in bullets:
                ui.label(f"• {b}").classes("text-sm text-slate-700 dark:text-slate-300")

        # Feature cards + FAQ
        sections = (
            [
                ("১. দৈনিক লগ ও মাস-বছর গ্রুপিং", [
                    "৩৬৫ দিনের (২০২৬-১১-১৩ → ২০২৭-১১-১২) লগ। কর্মদিবসে প্রবেশের সময় দিলে স্বয়ংক্রিয়ভাবে Present সেভ হয়।",
                    "প্রতিটি মাস-বছর হেডারে ক্লিক করে সেই মাসের দিনগুলো গুটিয়ে বা খুলে রাখুন; এই অবস্থা রিস্টার্টের পরও মনে থাকে।",
                    "শর্টকাট: T (আজকের দিন), N (চেক-ইন), Shift+N (চেক-আউট), L (ভাষা পরিবর্তন)।",
                ]),
                ("২. ছুটির তালিকা ও চাঁদ দেখা", [
                    "৫টি চাঁদ দেখার অফসেট (-১ / ০ / +১) বদলালে সব পেজের তারিখ সাথে সাথে আপডেট হয়।",
                    "সাপ্তাহিক ছুটির দিনে সরকারি ছুটি পড়লে লগে 'Also holiday' দেখায় কিন্তু রিপোর্টে দুবার গণনা এড়াতে Weekend হিসেবেই ধরা হয়।",
                ]),
                ("৩. QR কোড ও ক্যামেরা স্ক্যানার", [
                    "Settings থেকে LAN Mode চালু করলে একই ওয়াই-ফাইতে থাকা মোবাইল দিয়ে QR স্ক্যান করে পিসিতে রিয়েল-টাইম চেক-ইন/আউট করা যায় এবং পিসির পপ-আপ নিজে থেকেই বন্ধ হয়।",
                    "ক্যামেরা স্ক্যানারের জন্য localhost অথবা HTTPS (Settings → HTTPS Mode) প্রয়োজন।",
                ]),
                ("৪. সাধারণ জিজ্ঞাসা (FAQ)", [
                    "মোবাইল কানেক্ট না হলে: একই ওয়াই-ফাইতে আছেন কিনা, Settings-এ LAN Mode চালু কিনা এবং Windows Firewall পোর্ট অনুমোদিত কিনা দেখুন।",
                    "নতুন পিসিতে নিতে: পুরনো পিসি থেকে Export JSON করে নতুন পিসিতে Import JSON করুন অথবা attendx.db কপি করুন।",
                ]),
            ]
            if is_bn
            else [
                ("1. Daily Log & Collapsible Months", [
                    "365 days (2026-11-13 → 2027-11-12). Entering an Entry Time on a Working Day auto-suggests Present.",
                    "Click any Month-Year header to collapse/expand that month; collapse state persists across restarts.",
                    "Keyboard shortcuts: T (Jump to Today), N (Check-In Now), Shift+N (Check-Out Now), L (Toggle Language).",
                ]),
                ("2. Holidays & Moon-Sighting Offsets", [
                    "Adjust the 5 moon-sighting offsets (-1 / 0 / +1) and all pages update immediately.",
                    "Holidays landing on Fri/Sat show 'Also holiday' in the log and count once under Weekends in Reports.",
                ]),
                ("3. QR Check-In & Camera Scanner", [
                    "With LAN Mode enabled in Settings, scanning from your phone on the same Wi-Fi stamps SQLite on your PC and auto-closes the PC pop-up over NiceGUI's websocket.",
                    "Camera scanning requires localhost or HTTPS (enable optional self-signed HTTPS Mode in Settings for phone camera scanning).",
                ]),
                ("4. FAQ", [
                    "Phone can't connect: Ensure same Wi-Fi, LAN Mode ON in Settings, and allow Python through Windows Firewall.",
                    "Moving to a new PC: Export JSON (or copy attendx.db) and Import JSON on the new PC.",
                ]),
            ]
        )

        with ui.grid(columns="repeat(auto-fit, minmax(290px, 1fr))").classes("w-full gap-3"):
            for title, items in sections:
                with ui.card().classes("p-4 rounded-xl border border-slate-200 dark:border-slate-800"):
                    ui.label(title).classes("text-sm font-bold text-teal-700 dark:text-teal-300 mb-2")
                    for it in items:
                        ui.label(f"• {it}").classes("text-xs text-slate-600 dark:text-slate-300 mb-1")
