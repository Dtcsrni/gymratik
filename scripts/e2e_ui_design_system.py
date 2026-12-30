"""Compara tokens visuales y superficies Lite en las seis vistas PWA."""

from __future__ import annotations

import json
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]

ROUTES = (
    "/",
    "/records.html",
    "/data/rutinas_autocontenidas/canonicas/Rutina_Dia_1_Espalda_Biceps_V1.html",
    "/data/rutinas_autocontenidas/canonicas/Rutina_Dia_2_Pierna_Gluteo_V1.html",
    "/data/rutinas_autocontenidas/canonicas/Rutina_Dia_3_Pecho_Hombro_Triceps_V1.html",
    "/data/rutinas_autocontenidas/canonicas/Rutina_Dia_4_Pierna_Equilibrio_V1.html",
)
TOKENS = (
    "--gk-canvas", "--gk-surface", "--gk-surface-raised", "--gk-color-text",
    "--gk-color-muted", "--gk-color-accent", "--gk-color-accent-secondary",
    "--gk-color-warning", "--gk-color-danger", "--gk-color-focus",
)


class QuietHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, _format, *_args):
        pass


class DelayedDisplayModeHandler(QuietHandler):
    request_started = threading.Event()
    request_finished = threading.Event()

    def do_GET(self):
        if self.path.endswith("/display-mode.css"):
            self.request_started.set()
            time.sleep(2)
            try:
                super().do_GET()
            finally:
                self.request_finished.set()
            return
        super().do_GET()


def verify_delayed_oled_first_paint(browser) -> dict:
    DelayedDisplayModeHandler.request_started.clear()
    DelayedDisplayModeHandler.request_finished.clear()
    server = ThreadingHTTPServer(("127.0.0.1", 0), DelayedDisplayModeHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    page = browser.new_page(viewport={"width": 412, "height": 915})
    route = ROUTES[2]
    try:
        page.add_init_script(
            "window.__gymratikPaintEntries=[];"
            "new PerformanceObserver(list=>window.__gymratikPaintEntries.push(...list.getEntries().map(entry=>({name:entry.name,startTime:entry.startTime}))))"
            ".observe({type:'paint',buffered:true})"
        )
        page.goto(f"http://127.0.0.1:{server.server_port}" + route, wait_until="commit")
        if not DelayedDisplayModeHandler.request_started.wait(timeout=8):
            raise AssertionError("La rutina no solicitó display-mode.css durante la navegación")
        page.wait_for_function(
            "window.__gymratikPaintEntries.some(entry=>entry.name==='first-contentful-paint')",
            timeout=1_500,
        )
        state = page.evaluate(
            "() => {const link=document.querySelector('link[href$=\"display-mode.css\"]');"
            "return {mode:document.documentElement.dataset.powerMode,"
            "firstContentfulPaint:window.__gymratikPaintEntries.find(entry=>entry.name==='first-contentful-paint')?.startTime,"
            "htmlBackground:getComputedStyle(document.documentElement).backgroundColor,"
            "htmlImage:getComputedStyle(document.documentElement).backgroundImage,"
            "bodyBackground:getComputedStyle(document.body).backgroundColor,"
            "bodyImage:getComputedStyle(document.body).backgroundImage,"
            "criticalStyle:Boolean(document.querySelector('style[data-enhancement=\"routine-critical-oled-v1\"]')) ,"
            "displayModeCssHasLoaded:Boolean(link?.sheet?.cssRules?.length)}}"
        )
        if DelayedDisplayModeHandler.request_finished.is_set():
            raise AssertionError("display-mode.css terminó antes de capturar la primera pintura")
        if state["mode"] != "full" or not state["criticalStyle"] or state["displayModeCssHasLoaded"]:
            raise AssertionError(f"El escenario de primera pintura no quedó aislado: {state}")
        if state["htmlBackground"] != "rgb(0, 0, 0)" or state["bodyBackground"] != "rgb(0, 0, 0)":
            raise AssertionError(f"La primera pintura no mantiene el lienzo AMOLED negro: {state}")
        if state["htmlImage"] != "none" or state["bodyImage"] != "none":
            raise AssertionError(f"La primera pintura conserva fondos decorativos: {state}")
        page.wait_for_function(
            "() => {const link=document.querySelector('link[href$=\"display-mode.css\"]');return Boolean(link?.sheet?.cssRules?.length)}",
            timeout=10_000,
        )
        return state
    finally:
        page.close()
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def main() -> int:
    server = ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base_url = f"http://127.0.0.1:{server.server_port}"
    snapshots = []
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            try:
                context = browser.new_context(viewport={"width": 412, "height": 915})
                for route in ROUTES:
                    page = context.new_page()
                    page.goto(base_url + route, wait_until="domcontentloaded")
                    page.wait_for_function("document.styleSheets.length >= 2")
                    default_mode = page.evaluate("document.documentElement.dataset.powerMode")
                    if default_mode != "full":
                        raise AssertionError(f"El modo predeterminado no es full en {route}: {default_mode}")
                    values = page.evaluate(
                        "tokens => {const style=getComputedStyle(document.documentElement);"
                        "const probe=document.createElement('div');document.documentElement.append(probe);"
                        "const resolved={};for(const token of ['--gk-canvas','--gk-surface','--gk-surface-raised']){"
                        "probe.style.backgroundColor=`var(${token})`;resolved[token]=getComputedStyle(probe).backgroundColor}"
                        "probe.remove();return {tokens:Object.fromEntries(tokens.map(token=>[token,style.getPropertyValue(token).trim()])),resolved}}",
                        list(TOKENS),
                    )
                    if values["resolved"]["--gk-canvas"] != "rgb(0, 0, 0)":
                        raise AssertionError(f"El lienzo no es negro en {route}: {values}")
                    if values["resolved"]["--gk-surface"] != "rgb(8, 13, 18)" or values["resolved"]["--gk-surface-raised"] != "rgb(13, 20, 26)":
                        raise AssertionError(f"La superficie OLED completa no coincide en {route}: {values}")
                    recommendation_quality = None
                    if route == "/":
                        page.set_viewport_size({"width": 320, "height": 568})
                        page.wait_for_function(
                            "(() => {const node=document.querySelector('#recommendationQuality');return Boolean(node && node.dataset.quality && node.dataset.quality !== 'loading')})()"
                        )
                        recommendation_quality = page.evaluate(
                            "() => {const node=document.querySelector('#recommendationQuality');"
                            "const rect=node.getBoundingClientRect();"
                            "return {quality:node.dataset.quality,label:node.textContent.trim(),width:rect.width,right:rect.right,"
                            "viewportWidth:innerWidth,color:getComputedStyle(node).color,"
                            "announced:Boolean(node.closest('[role=\"status\"][aria-live=\"polite\"]'))}}"
                        )
                        if recommendation_quality["quality"] not in {"empty", "legacy", "fallback", "measured", "active", "complete", "unavailable", "error"}:
                            raise AssertionError(f"Calidad de recomendación inesperada: {recommendation_quality}")
                        if recommendation_quality["quality"] == "unavailable" and recommendation_quality["label"] != "Instala Gymratik para analizar tus registros":
                            raise AssertionError(f"La app no instalada no explica la disponibilidad de datos: {recommendation_quality}")
                        if not recommendation_quality["label"] or recommendation_quality["width"] <= 0:
                            raise AssertionError(f"El indicador de recomendación no es visible: {recommendation_quality}")
                        if recommendation_quality["right"] > recommendation_quality["viewportWidth"] + 1:
                            raise AssertionError(f"El indicador de recomendación desborda el ancho móvil: {recommendation_quality}")
                        if not recommendation_quality["announced"]:
                            raise AssertionError(f"El indicador de recomendación no queda dentro del estado accesible: {recommendation_quality}")

                    page.evaluate("document.documentElement.dataset.powerMode = 'lite'")
                    lite = page.evaluate(
                        "() => {const style=getComputedStyle(document.documentElement);"
                        "const probe=document.createElement('div');document.documentElement.append(probe);"
                        "const values={};for(const [key,token] of Object.entries({canvas:'--gk-canvas',surface:'--gk-surface',raised:'--gk-surface-raised'})){"
                        "probe.style.backgroundColor=`var(${token})`;values[key]=getComputedStyle(probe).backgroundColor}"
                        "probe.remove();return values}"
                    )
                    if lite != {"canvas": "rgb(0, 0, 0)", "surface": "rgb(5, 8, 11)", "raised": "rgb(9, 13, 17)"}:
                        raise AssertionError(f"Lite no conserva los tokens OLED esperados en {route}: {lite}")
                    snapshots.append({"route": route, "tokens": values["tokens"], "full": values["resolved"], "lite": lite, "recommendationQuality": recommendation_quality})
                    page.close()
                context.close()
                first_paint = verify_delayed_oled_first_paint(browser)
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    expected = snapshots[0]["tokens"]
    expected_full = snapshots[0]["full"]
    for snapshot in snapshots[1:]:
        if snapshot["tokens"] != expected or snapshot["full"] != expected_full:
            raise AssertionError(f"Los tokens difieren entre vistas: {snapshots}")
    print("E2E_UI_DESIGN_SYSTEM_OK " + json.dumps({"routes": len(snapshots), "tokens": expected, "full": expected_full, "homepageRecommendation": snapshots[0]["recommendationQuality"], "delayedFirstPaint": first_paint}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
