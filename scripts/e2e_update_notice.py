#!/usr/bin/env python3
"""E2E browser check for accessible service-worker update progress."""

from __future__ import annotations

import json
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, _format, *_args):
        pass


def main() -> int:
    app_version = json.loads((ROOT / "app-version.json").read_text(encoding="utf-8"))["version"]
    server = ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    page_errors: list[str] = []
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            context = browser.new_context(
                viewport={"width": 412, "height": 915},
                is_mobile=True,
                has_touch=True,
            )
            context.add_init_script("sessionStorage.setItem('gymratik-install-confirmed-v1','true');localStorage.setItem('gymratik-network-preference-v2','ask');sessionStorage.setItem('gymratik-network-permission-v1-answer','denied')")
            page = context.new_page()
            # Keep this module focused on the update notice. The shared client
            # reloads on APP_UPDATED and is covered by its separate contract.
            page.route(
                "**/page-update-client.js",
                lambda route: route.fulfill(
                    status=200,
                    content_type="application/javascript",
                    body="window.__gymratikPageUpdateClient = true;",
                ),
            )
            page.on("pageerror", lambda error: page_errors.append(str(error)))
            page.goto(f"http://127.0.0.1:{server.server_port}/", wait_until="domcontentloaded")
            page.wait_for_selector("#updateNotice", state="attached")
            page.wait_for_function("!document.documentElement.classList.contains('gymratik-loading')", timeout=60_000)
            if not page.locator("#updateNotice").is_hidden():
                raise AssertionError("El aviso de actualización debe iniciar oculto en una instalación limpia")

            page.evaluate("""() => navigator.serviceWorker.dispatchEvent(new MessageEvent('message', {data: {
              type: 'PRECACHE_PROGRESS', total: 223, completed: 45,
              current: './data/rutinas_autocontenidas/canonicas/Rutina_Dia_1.html'
            }}))""")
            progress = page.evaluate("""() => {
              const notice=document.querySelector('#updateNotice');
              const bar=document.querySelector('#updateNoticeProgress');
              return {
                visible:!notice.hidden,
                role:notice.getAttribute('role'),
                live:notice.getAttribute('aria-live'),
                title:document.querySelector('#updateNoticeTitle').textContent,
                text:document.querySelector('#updateNoticeText').textContent,
                progressVisible:!bar.hidden,
                value:bar.getAttribute('aria-valuenow'),
                valueText:bar.getAttribute('aria-valuetext'),
                width:bar.querySelector('span').style.width,
                count:document.querySelector('#updateNoticeProgressText').textContent
              };
            }""")
            if (
                not progress["visible"]
                or progress["role"] != "status"
                or progress["live"] != "polite"
                or progress["title"] != "Actualizando Gymratik"
                or not progress["progressVisible"]
                or progress["value"] != "20"
                or progress["valueText"] != "20%: 45 de 223 recursos"
                or progress["width"] != "20%"
                or progress["count"] != "45 de 223 recursos (20%)."
                or "Tu avance permanece guardado" not in progress["text"]
            ):
                raise AssertionError(f"El progreso de actualización no refleja el primer evento accesiblemente: {progress}")

            page.evaluate("""() => navigator.serviceWorker.dispatchEvent(new MessageEvent('message', {data: {
              type: 'PRECACHE_PROGRESS', total: 223, completed: 116, current: './sw.js'
            }}))""")
            later_progress = page.locator("#updateNoticeProgress").get_attribute("aria-valuenow")
            later_count = page.locator("#updateNoticeProgressText").inner_text()
            if later_progress != "52" or later_count != "116 de 223 recursos (52%).":
                raise AssertionError(f"El progreso de actualización no avanzó con el nuevo evento: {later_progress}, {later_count!r}")

            page.evaluate("""version => navigator.serviceWorker.dispatchEvent(new MessageEvent('message', {data: {
              type: 'APP_UPDATED', version, updatedAt: Date.now()
            }}))""", app_version)
            completed = page.evaluate("""() => ({
              title:document.querySelector('#updateNoticeTitle').textContent,
              text:document.querySelector('#updateNoticeText').textContent,
              value:document.querySelector('#updateNoticeProgress').getAttribute('aria-valuenow'),
              valueText:document.querySelector('#updateNoticeProgress').getAttribute('aria-valuetext'),
              width:document.querySelector('#updateNoticeProgress span').style.width,
              count:document.querySelector('#updateNoticeProgressText').textContent,
              state:document.querySelector('#updateState').textContent
            })""")
            if (
                completed["title"] != "Actualización lista"
                or completed["value"] != "100"
                or completed["valueText"] != "100%: actualización completada"
                or completed["width"] != "100%"
                or completed["count"] != "Actualización completada."
                or f"Actualización completada: v{app_version}" not in completed["state"]
                or "Tu avance permanece guardado" not in completed["text"]
            ):
                raise AssertionError(f"La finalización de actualización no se presentó completa y accesiblemente: {completed}")
            if page_errors:
                raise AssertionError(f"La página produjo errores JavaScript durante el flujo de actualización: {page_errors}")

            result = {
                "status": "E2E_UPDATE_NOTICE_OK",
                "route": "/",
                "pwaVersion": app_version,
                "browser": {"engine": "Chromium", "version": browser.version},
                "progress": progress,
                "laterProgress": {"ariaValueNow": later_progress, "announcement": later_count},
                "completed": completed,
                "pageErrors": page_errors,
            }
            print(json.dumps(result, ensure_ascii=True, indent=2))
            context.close()
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
