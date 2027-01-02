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


def verify_ambient_motion_budget(page) -> dict[str, object]:
    motion = page.evaluate("""() => {
      const isBoundedAmbient = animation => {
        const target = animation.effect?.target;
        const pseudo = animation.effect?.pseudoElement || '';
        if (!(target instanceof Element)) return false;
        if (target.matches('body,.hero')) return pseudo === '::before' || pseudo === '::after';
        if (target.matches('.milestone-hero')) return pseudo === '::before';
        if (target.matches('.hero-art')) return pseudo === '::before';
        if (target.matches('#summaryToggle .summaryMascotWrap')) return pseudo === '::before' || pseudo === '::after';
        if (target.matches('.sessionCompletionPanel,.muscleAnatomyFigure,.motivationPhotoWrap.hasMascot')) {
          return pseudo === '::before' || pseudo === '::after';
        }
        return target.matches([
          '#heroStrengthArt', '.hero-mascot-bg', 'html[data-document-role="page"] .hero h1',
          '.eyebrow', '.heroChip', '.phaseRow .swap svg', '.nextArrow', '.cardGlow',
          '.hero-orbit', '.hero-spark', '.hero-mascot', '.hero-speech', '.hero-scroll-cue span',
          '.comparison-arrow', '#summaryActivityMascot', '.muscleAnatomyFigure img',
          '.motivationPhotoWrap.hasMascot .motivationPortrait', '#gymratikEncouragement .toastMascot'
        ].join(',')) && (!pseudo || (target.matches('.eyebrow') && pseudo === '::after'));
      };
      const animations = document.getAnimations({subtree:true}).filter(isBoundedAmbient).map(animation => ({
        name: animation.animationName,
        iterations: animation.effect?.getComputedTiming().iterations,
        state: animation.playState,
      }));
      return {decorativeAnimations: animations.length, unbounded: animations.filter(item => item.iterations === Infinity)};
    }""")
    if motion["unbounded"]:
        raise AssertionError(f"Hay animación decorativa indefinida en Full: {motion!r}")
    return motion


def verify_update_motion_budget(page) -> dict[str, str]:
    motion = page.evaluate("""() => {
      const splash = document.querySelector('#appSplash');
      const notice = document.querySelector('#updateNotice');
      if (!splash || !notice) throw new Error('Faltan superficies para medir el estado de actualización');
      splash.classList.add('update-detected');
      notice.hidden = false;
      notice.dataset.detected = 'true';
      const result = {
        splashIterations: getComputedStyle(splash.querySelector('.splash-card')).animationIterationCount,
        noticeIterations: getComputedStyle(notice).animationIterationCount,
      };
      splash.classList.remove('update-detected');
      notice.hidden = true;
      delete notice.dataset.detected;
      return result;
    }""")
    if motion != {"splashIterations": "2", "noticeIterations": "2"}:
        raise AssertionError(f"El estado de actualización conserva pulsos decorativos repetidos: {motion!r}")
    return motion


def verify_functional_motion_is_preserved(page) -> dict[str, str]:
    motion = page.evaluate("""() => {
      const timer = document.createElement('span');
      timer.className = 'exerciseTimerChip is-countdown-final';
      const hold = document.createElement('button');
      hold.className = 'completeSetButton is-holding';
      document.body.append(timer, hold);
      const mascot = document.querySelector('#summaryActivityMascot');
      if (!mascot) throw new Error('Falta la mascota de actividad para comprobar el feedback de estado');
      mascot.dataset.motion = 'strength';
      const result = {
        countdownIterations: getComputedStyle(timer).animationIterationCount,
        heldGestureIterations: getComputedStyle(hold).animationIterationCount,
        mascotIterations: getComputedStyle(mascot).animationIterationCount,
      };
      timer.remove();
      hold.remove();
      return result;
    }""")
    if motion != {"countdownIterations": "infinite", "heldGestureIterations": "infinite", "mascotIterations": "2"}:
        raise AssertionError(f"El límite decorativo alteró el feedback funcional de temporizador/gesto: {motion!r}")
    return motion


def dispatch_mobile_pinch(session) -> None:
    session.send("Input.dispatchTouchEvent", {
        "type": "touchStart",
        "touchPoints": [{"x": 146, "y": 400, "id": 0}, {"x": 246, "y": 400, "id": 1}],
    })
    session.send("Input.dispatchTouchEvent", {
        "type": "touchMove",
        "touchPoints": [{"x": 96, "y": 400, "id": 0}, {"x": 296, "y": 400, "id": 1}],
    })
    session.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})


def verify_mobile_pinch_zoom_locked(browser, base_url: str) -> dict[str, object]:
    """Comprueba pellizco bloqueado en seis rutas y efectivo en un control desbloqueado."""
    context = browser.new_context(
        viewport={"width": 390, "height": 844},
        device_scale_factor=1,
        is_mobile=True,
        has_touch=True,
    )
    results: list[dict[str, object]] = []
    try:
        control = context.new_page()
        try:
            control.set_content(
                '<!doctype html><meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=5, user-scalable=yes"><body>Control de zoom</body>'
            )
            control_before = control.evaluate("window.visualViewport?.scale")
            dispatch_mobile_pinch(context.new_cdp_session(control))
            control.wait_for_timeout(250)
            control_after = control.evaluate("window.visualViewport?.scale")
            if control_before is None or control_after is None or control_after <= control_before + 0.01:
                raise AssertionError(f"El control positivo no detectó el pellizco: {control_before!r} → {control_after!r}")
            positive_control = {"scaleBefore": control_before, "scaleAfter": control_after}
        finally:
            control.close()

        for route in ROUTES:
            page = context.new_page()
            try:
                page.goto(base_url + route, wait_until="domcontentloaded")
                before = page.evaluate("window.visualViewport?.scale")
                if before is None or abs(before - 1) > 0.01:
                    raise AssertionError(f"La escala inicial no es 1 en {route}: {before!r}")
                dispatch_mobile_pinch(context.new_cdp_session(page))
                page.wait_for_timeout(250)
                after = page.evaluate("window.visualViewport?.scale")
                if after is None or abs(after - 1) > 0.01:
                    raise AssertionError(f"El pellizco cambió la escala visual en {route}: {before!r} → {after!r}")
                results.append({"route": route, "scaleBefore": before, "scaleAfter": after})
            finally:
                page.close()
    finally:
        context.close()
    return {"positiveControl": positive_control, "lockedRoutes": results}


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
        page.add_init_script("sessionStorage.setItem('gymratik-install-confirmed-v1','true')")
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
    functional_motion = None
    pinch_zoom = None
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            try:
                pinch_zoom = verify_mobile_pinch_zoom_locked(browser, base_url)
                context = browser.new_context(viewport={"width": 412, "height": 915})
                context.add_init_script(
                    "sessionStorage.setItem('gymratik-install-confirmed-v1','true');"
                    "localStorage.setItem('gymratik-network-preference-v2','ask');"
                    "sessionStorage.setItem('gymratik-network-permission-v1-answer','denied')"
                )
                for route in ROUTES:
                    page = context.new_page()
                    page.goto(base_url + route, wait_until="domcontentloaded")
                    page.wait_for_function("document.styleSheets.length >= 2")
                    default_mode = page.evaluate("document.documentElement.dataset.powerMode")
                    if default_mode != "full":
                        raise AssertionError(f"El modo predeterminado no es full en {route}: {default_mode}")
                    ambient_motion = verify_ambient_motion_budget(page)
                    if route.endswith("Rutina_Dia_1_Espalda_Biceps_V1.html"):
                        functional_motion = verify_functional_motion_is_preserved(page)
                    values = page.evaluate(
                        "tokens => {const style=getComputedStyle(document.documentElement);"
                        "const probe=document.createElement('div');document.documentElement.append(probe);"
                        "const resolved={};for(const token of ['--gk-canvas','--gk-surface','--gk-surface-raised']){"
                        "probe.style.backgroundColor=`var(${token})`;resolved[token]=getComputedStyle(probe).backgroundColor}"
                        "probe.remove();const viewport=document.querySelector('meta[name=viewport]')?.content||'';"
                        "return {tokens:Object.fromEntries(tokens.map(token=>[token,style.getPropertyValue(token).trim()])),resolved,"
                        "zoomDisabled:/maximum-scale\\s*=\\s*1/i.test(viewport)&&/user-scalable\\s*=\\s*no/i.test(viewport),viewport}}",
                        list(TOKENS),
                    )
                    if not values["zoomDisabled"]:
                        raise AssertionError(f"La política de zoom móvil no está desactivada en {route}: {values['viewport']!r}")
                    if values["resolved"]["--gk-canvas"] != "rgb(0, 0, 0)":
                        raise AssertionError(f"El lienzo no es negro en {route}: {values}")
                    if values["resolved"]["--gk-surface"] != "rgb(8, 13, 18)" or values["resolved"]["--gk-surface-raised"] != "rgb(13, 20, 26)":
                        raise AssertionError(f"La superficie OLED completa no coincide en {route}: {values}")
                    recommendation_quality = None
                    recommendation_method = None
                    update_motion = None
                    if route == "/":
                        update_motion = verify_update_motion_budget(page)
                        page.set_viewport_size({"width": 320, "height": 568})
                        install_dismiss = page.locator("#gymratikInstallInvite .gymratik-install-dismiss")
                        if install_dismiss.is_visible():
                            install_dismiss.click()
                        # Este E2E inspecciona una vista ya iniciada; el servidor
                        # aislado no completa el ciclo real de instalación del SW.
                        page.evaluate(
                            "() => {document.documentElement.classList.remove('gymratik-loading');"
                            "document.querySelector('#appSplash')?.setAttribute('aria-hidden','true')}"
                        )
                        page.wait_for_function(
                            "() => {const splash=document.querySelector('#appSplash');"
                            "return !splash || getComputedStyle(splash).visibility === 'hidden'}",
                            timeout=5_000,
                        )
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
                        disclosure = page.locator(".recommendation-method")
                        compact_reason = page.evaluate(
                            "() => {const box=document.querySelector('.recommendation-reason');"
                            "const summary=document.querySelector('#nextSessionReason');"
                            "const rect=box.getBoundingClientRect();"
                            "return {height:rect.height,text:summary.textContent.trim(),open:document.querySelector('.recommendation-method').open}}"
                        )
                        if compact_reason["open"] or not compact_reason["text"] or compact_reason["height"] > 160:
                            raise AssertionError(f"La recomendación inicial no es compacta y plegable en móvil: {compact_reason}")
                        disclosure.locator("summary").click()
                        recommendation_method = page.evaluate(
                            "() => {const node=document.querySelector('.recommendation-method');"
                            "const rect=node.getBoundingClientRect();"
                            "return {open:node.open,text:node.innerText,right:rect.right,viewportWidth:innerWidth,documentWidth:document.documentElement.scrollWidth}}"
                        )
                        if not recommendation_method["open"] or "0.5 para el secundario" not in recommendation_method["text"]:
                            raise AssertionError(f"La explicación del recomendador no abre o no expone sus pesos: {recommendation_method}")
                        if recommendation_method["right"] > recommendation_method["viewportWidth"] + 1 or recommendation_method["documentWidth"] > recommendation_method["viewportWidth"] + 1:
                            raise AssertionError(f"La explicación del recomendador desborda en móvil: {recommendation_method}")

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
                    snapshots.append({"route": route, "tokens": values["tokens"], "full": values["resolved"], "lite": lite, "recommendationQuality": recommendation_quality, "recommendationMethod": recommendation_method, "ambientMotion": ambient_motion, "updateMotion": update_motion})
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
    print("E2E_UI_DESIGN_SYSTEM_OK " + json.dumps({"routes": len(snapshots), "tokens": expected, "full": expected_full, "homepageRecommendation": snapshots[0]["recommendationQuality"], "ambientMotion": [snapshot["ambientMotion"] for snapshot in snapshots], "updateMotion": snapshots[0]["updateMotion"], "functionalMotion": functional_motion, "pinchZoom": pinch_zoom, "delayedFirstPaint": first_paint}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
