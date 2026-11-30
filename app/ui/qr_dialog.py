"""QR Check-In / Check-Out dialog with real-time auto-close and local camera scanner."""

from __future__ import annotations

import base64
from typing import Callable, Optional

from nicegui import ui

from app.db import Database
from app.i18n import t
from app.models import AppSettings
from app.qr import (
    QrSecurityManager,
    build_qr_url,
    generate_qr_png_bytes,
    generate_qr_svg,
)


class QrModalController:
    """Manages the QR pop-up dialog and real-time websocket auto-close."""

    def __init__(
        self,
        db: Database,
        security: QrSecurityManager,
        on_stamp: Callable[[str, str], None],
        on_refresh: Callable[[], None],
    ) -> None:
        self.db = db
        self.security = security
        self.on_stamp = on_stamp
        self.on_refresh = on_refresh
        self._active_dialogs: list[tuple[ui.dialog, ui.client]] = []

    def open_dialog(self, settings: AppSettings) -> None:
        """Open the QR Code dialog for the current client."""
        lang = settings.lang
        mode_state = {"mode": "auto", "nonce": self.security.issue_nonce(settings.qr_expiry_seconds)}
        client = ui.context.client

        dialog = ui.dialog()
        with dialog, ui.card().classes("w-full max-w-lg p-5"):
            with ui.row().classes("w-full items-center justify-between"):
                ui.label(t("qr_title", lang)).classes("text-lg font-bold text-teal-700 dark:text-teal-300")
                ui.button(icon="close", on_click=lambda: self._close_dialog(dialog)).props("flat round dense")

            ui.label(t("qr_desc", lang)).classes("text-xs text-slate-600 dark:text-slate-300 mb-2")

            if not settings.lan_mode:
                with ui.row().classes("w-full p-2 rounded bg-amber-100 dark:bg-amber-900/40 text-amber-800 dark:text-amber-200 text-xs items-center gap-2 mb-2"):
                    ui.icon("warning")
                    ui.label(t("qr_lan_off_warn", lang))
            else:
                with ui.row().classes("w-full p-2 rounded bg-sky-100 dark:bg-sky-900/40 text-sky-800 dark:text-sky-200 text-xs items-center gap-2 mb-2"):
                    ui.icon("wifi")
                    ui.label(t("qr_wifi_warn", lang))

            qr_box = ui.html("", sanitize=False).classes("flex justify-center p-3 bg-white rounded-xl border border-slate-200 w-full")
            url_label = ui.label("").classes("text-[11px] font-mono text-slate-500 break-all text-center w-full mt-1")

            cam_wrap = ui.column().classes("w-full items-center gap-2 hidden mt-2")
            with cam_wrap:
                ui.html(
                    '<video id="attendx-qr-video" playsinline muted style="width:100%;max-width:300px;border-radius:10px;background:#000;"></video>',
                    sanitize=False,
                )
                cam_status = ui.label("Point camera at a QR code...").classes("text-xs text-slate-500")

            def refresh_qr() -> None:
                s = self.db.get_settings()
                url = build_qr_url(s, mode_state["mode"], mode_state["nonce"])
                svg = generate_qr_svg(url, scale=5)
                qr_box.set_content(svg)
                url_label.set_text(url)

            with ui.row().classes("w-full justify-center gap-2 my-2"):
                for m_key, m_lbl in [
                    ("auto", t("qr_mode_auto", lang)),
                    ("in", t("qr_mode_in", lang)),
                    ("out", t("qr_mode_out", lang)),
                ]:
                    def set_mode(mk: str = m_key) -> None:
                        mode_state["mode"] = mk
                        mode_state["nonce"] = self.security.issue_nonce(settings.qr_expiry_seconds)
                        refresh_qr()

                    ui.button(m_lbl, on_click=set_mode).props("outline dense color=teal")

            refresh_qr()

            def download_svg() -> None:
                s = self.db.get_settings()
                url = build_qr_url(s, mode_state["mode"])
                svg = generate_qr_svg(url, scale=6)
                ui.download(svg.encode("utf-8"), f"attendx-qr-{mode_state['mode']}.svg")

            def download_png() -> None:
                s = self.db.get_settings()
                url = build_qr_url(s, mode_state["mode"])
                png = generate_qr_png_bytes(url, scale=8)
                ui.download(png, f"attendx-qr-{mode_state['mode']}.png")

            async def copy_link() -> None:
                url = url_label.text
                await ui.run_javascript(f"navigator.clipboard.writeText({url!r})")
                ui.notify("Copied QR URL", type="positive")

            cam_running = {"active": False}

            async def toggle_camera() -> None:
                if cam_running["active"]:
                    cam_running["active"] = False
                    cam_wrap.classes(add="hidden")
                    await ui.run_javascript("if(window.AttendXScanner) window.AttendXScanner.stop();")
                    return

                cam_running["active"] = True
                cam_wrap.classes(remove="hidden")
                res = await ui.run_javascript(
                    """
                    new Promise((resolve) => {
                        const v = document.getElementById('attendx-qr-video');
                        if (!v || !window.AttendXScanner) { resolve({error: 'Scanner script not loaded'}); return; }
                        window.AttendXScanner.start(
                            v,
                            (raw) => resolve({raw}),
                            (err) => resolve({error: err})
                        );
                    })
                    """,
                    timeout=60.0,
                )
                cam_running["active"] = False
                cam_wrap.classes(add="hidden")
                if not res:
                    return
                if isinstance(res, dict) and res.get("error"):
                    cam_status.set_text(str(res["error"]))
                    ui.notify(str(res["error"]), type="warning")
                elif isinstance(res, dict) and res.get("raw"):
                    raw_url = str(res["raw"])
                    detected_mode = "auto"
                    for candidate in ("in", "out", "auto"):
                        if f"/qr/{candidate}" in raw_url or f"qr={candidate}" in raw_url:
                            detected_mode = candidate
                            break
                    self._close_dialog(dialog)
                    self.on_stamp(detected_mode, "camera")

            with ui.row().classes("w-full justify-between items-center mt-3 flex-wrap gap-2"):
                with ui.row().classes("gap-2 flex-wrap"):
                    ui.button(t("qr_download_svg", lang), on_click=download_svg).props("outline dense")
                    ui.button(t("qr_download_png", lang), on_click=download_png).props("outline dense")
                    ui.button(t("qr_copy_link", lang), on_click=copy_link).props("outline dense")
                    ui.button(t("qr_scan_cam", lang), icon="qr_code_scanner", on_click=toggle_camera).props("color=teal dense")
                ui.button("Close", on_click=lambda: self._close_dialog(dialog)).props("flat dense")

        entry = (dialog, client)
        self._active_dialogs.append(entry)
        dialog.on("hide", lambda: self._on_hide(entry))
        dialog.open()

    def _on_hide(self, entry: tuple[ui.dialog, ui.client]) -> None:
        if entry in self._active_dialogs:
            self._active_dialogs.remove(entry)
        try:
            with entry[1]:
                ui.run_javascript("if(window.AttendXScanner) window.AttendXScanner.stop();")
        except Exception:
            pass

    def _close_dialog(self, dialog: ui.dialog) -> None:
        try:
            ui.run_javascript("if(window.AttendXScanner) window.AttendXScanner.stop();")
        except Exception:
            pass
        dialog.close()

    def notify_external_scan(self, message: str) -> None:
        """Close all open QR dialogs across connected clients and refresh UI."""
        for dialog, client in list(self._active_dialogs):
            try:
                with client:
                    ui.run_javascript("if(window.AttendXScanner) window.AttendXScanner.stop();")
                    dialog.close()
                    ui.notify(message, type="positive", timeout=4000)
            except Exception:
                pass
        self._active_dialogs.clear()
        try:
            self.on_refresh()
        except Exception:
            pass
