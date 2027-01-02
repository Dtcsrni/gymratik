"""E2E visual/funcional para las cuatro rutinas y mascotas de actividad.

Uso: python scripts/e2e_routine_activity_check.py
Requiere Playwright para Python y Chromium disponible en el host.
Todos los datos se crean en contextos efímeros del navegador.
"""

from __future__ import annotations

import argparse
from datetime import datetime
import json
import os
import random
import re
import sys
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote

from PIL import Image
from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_pwa_service_worker import build_precache, quote_portrait_resources  # noqa: E402
from webp_metadata import read_webp_frame_durations  # noqa: E402

ROUTINES = (
    ("Rutina_Dia_1_Espalda_Biceps_V1.html", "female", "female"),
    ("Rutina_Dia_2_Pierna_Gluteo_V1.html", "male", "male"),
    ("Rutina_Dia_3_Pecho_Hombro_Triceps_V1.html", "nonbinary", "neutral"),
    ("Rutina_Dia_4_Pierna_Equilibrio_V1.html", "", "neutral"),
)
PORT = 8768
MIN_SAFE_TEST_PORT = 49152
SCREENSHOT_DIR = Path(os.environ["GYMRATIK_E2E_SCREENSHOT_DIR"]) if os.environ.get("GYMRATIK_E2E_SCREENSHOT_DIR") else None
RESPONSIVE_VIEWPORTS = (
    (320, 568),   # Android compacto
    (360, 640),   # Android estrecho
    (375, 812),   # formato móvil clásico
    (390, 844),   # Pixel compacto / viewport CSS representativo
    (412, 915),   # referencia móvil actual
    (432, 960),   # móvil grande
    (640, 360),   # horizontal con poca altura
)


def launch_browser(playwright):
    browser_engine = os.environ.get("GYMRATIK_E2E_BROWSER", "msedge")
    if browser_engine == "chromium":
        return playwright.chromium.launch(headless=True)
    if browser_engine == "msedge":
        return playwright.chromium.launch(channel="msedge", headless=True)
    raise SystemExit(f"GYMRATIK_E2E_BROWSER no admitido: {browser_engine}")


def service_worker_cache_name(source: str) -> str:
    """Return the exact cache identifier declared by the generated worker."""
    match = re.search(r"^const CACHE_NAME = '([^']+)';$", source, flags=re.MULTILINE)
    if not match:
        raise AssertionError("sw.js no declara CACHE_NAME con el formato esperado")
    return match.group(1)


def capture_visual(page, filename: str) -> None:
    if SCREENSHOT_DIR is None:
        return
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(SCREENSHOT_DIR / filename), full_page=False)


def wait_for_finite_animations(page, selector: str) -> None:
    """Wait for visible entrance animations without waiting for intentional loops."""
    page.locator(selector).evaluate("""async root => {
      await new Promise(requestAnimationFrame);
      const pending = root.getAnimations({subtree:true}).filter(animation => {
        const iterations = animation.effect?.getComputedTiming().iterations;
        return Number.isFinite(iterations) && animation.playState !== 'finished';
      });
      await Promise.all(pending.map(animation => animation.finished.catch(() => {})));
    }""")


def validate_home_cover_animation(browser) -> dict:
    """Verify poster artwork with subtle drift and the slow animated loading/update splash."""
    context = browser.new_context(viewport={"width": 412, "height": 915}, device_scale_factor=2, is_mobile=True, has_touch=True)
    context.add_init_script("sessionStorage.setItem('gymratik-install-confirmed-v1','true');localStorage.setItem('gymratik-network-preference-v2','ask');sessionStorage.setItem('gymratik-network-permission-v1-answer','denied')")
    page = context.new_page()
    page_errors = []
    page.on("pageerror", lambda error: page_errors.append(str(error)))
    page.on("console", lambda message: page_errors.append(f"console {message.type}: {message.text}") if message.type == "error" else None)
    page.on("response", lambda response: page_errors.append(f"response {response.status} {response.headers.get('content-type')} {response.url}") if response.url.endswith("/reconstruction/src/app.mjs") else None)
    page.goto(f"http://127.0.0.1:{PORT}/", wait_until="domcontentloaded")
    page.wait_for_function("!document.documentElement.classList.contains('gymratik-loading') && (!document.querySelector('#appSplash') || getComputedStyle(document.querySelector('#appSplash')).visibility === 'hidden')", timeout=15_000)
    page.evaluate("window.scrollTo({top:0,behavior:'instant'})")
    page.wait_for_function("(() => { const hero=document.querySelector('.hero')?.getBoundingClientRect(); return hero && hero.top < innerHeight && hero.bottom > 0; })()", timeout=10_000)
    image = page.locator("#heroStrengthArt")
    page.wait_for_function("document.querySelector('#heroStrengthArt')?.currentSrc.endsWith('gymratik-cover-seated-v1-poster.webp')")
    visible = image.evaluate("element => ({complete:element.complete, size:[element.naturalWidth,element.naturalHeight], src:element.currentSrc, stage:(() => { const stage=element.parentElement.getBoundingClientRect(); const box=element.getBoundingClientRect(); return {stage:[stage.left,stage.top,stage.right,stage.bottom], image:[box.left,box.top,box.right,box.bottom]} })()})")
    if not visible["complete"] or visible["size"] != [372, 332]:
        context.close()
        raise AssertionError(f"El arte estático sentado de bienvenida no carga como WebP apaisado: {visible}")
    stage = visible["stage"]["stage"]
    bounds = visible["stage"]["image"]
    if bounds[0] < stage[0] - 1 or bounds[1] < stage[1] - 1 or bounds[2] > stage[2] + 1 or bounds[3] > stage[3] + 1:
        context.close()
        raise AssertionError(f"El arte de bienvenida se recorta en el escenario: {visible}")
    first_source = image.evaluate("element => element.currentSrc")
    first_transform = image.evaluate("element => getComputedStyle(element).transform")
    capture_visual(page, "home-welcome-subtle-motion-mobile.png")
    page.wait_for_timeout(650)
    second_source = image.evaluate("element => element.currentSrc")
    second_transform = image.evaluate("element => getComputedStyle(element).transform")
    if first_source != second_source or not second_source.endswith("gymratik-cover-seated-v1-poster.webp"):
        context.close()
        raise AssertionError("La portada debe conservar el mismo póster fijo")
    if first_transform == second_transform:
        context.close()
        raise AssertionError("El movimiento sutil y lento de la portada no avanza")
    cover_viewports = []
    for width, height in RESPONSIVE_VIEWPORTS:
        page.set_viewport_size({"width": width, "height": height})
        page.evaluate("window.scrollTo({top:0,behavior:'instant'})")
        page.wait_for_timeout(80)
        geometry = image.evaluate("element => { const stage=element.parentElement.getBoundingClientRect(), box=element.getBoundingClientRect(), actions=document.querySelector('.hero-actions').getBoundingClientRect(); return {stage:[stage.left,stage.top,stage.right,stage.bottom],image:[box.left,box.top,box.right,box.bottom],actionsTop:actions.top} }")
        stage, bounds = geometry["stage"], geometry["image"]
        center_delta = [abs((bounds[0] + bounds[2] - stage[0] - stage[2]) / 2), abs((bounds[1] + bounds[3] - stage[1] - stage[3]) / 2)]
        uncropped = bounds[0] >= stage[0] - 1 and bounds[1] >= stage[1] - 1 and bounds[2] <= stage[2] + 1 and bounds[3] <= stage[3] + 1
        centered = max(center_delta) <= 1.5
        buttons_clear = geometry["stage"][3] <= geometry["actionsTop"] + 1
        if not uncropped or not centered or not buttons_clear:
            context.close()
            raise AssertionError(f"El arte sentado se recorta o queda debajo de los botones a {width}x{height}: {geometry}; delta={center_delta}")
        cover_viewports.append({"viewport": [width, height], "centerDeltaPx": center_delta, "centered": centered, "uncropped": uncropped, "buttonsClear": buttons_clear})
    page.evaluate("window.scrollTo({top:document.body.scrollHeight,behavior:'instant'})")
    if not image.evaluate("element => element.currentSrc.endsWith('gymratik-cover-seated-v1-poster.webp')"):
        context.close()
        raise AssertionError("La portada no conserva el poster estático al salir del viewport")
    page.evaluate("document.querySelector('#appSplash').setAttribute('aria-hidden','false');document.documentElement.classList.add('gymratik-loading')")
    page.wait_for_function("element => element.complete && element.naturalWidth === 288 && element.currentSrc.endsWith('gymratik-cover-seated-breath-50fps.webp')", arg=page.locator("#splashPoseArt").element_handle())
    splash_art = page.locator("#splashPoseArt")
    splash_first = splash_art.screenshot()
    capture_visual(page, "home-loading-slow-animation-mobile.png")
    page.wait_for_timeout(800)
    splash_second = splash_art.screenshot()
    if splash_first == splash_second:
        context.close()
        raise AssertionError("La animación lenta de carga no avanzó en pantalla")
    page.evaluate("document.documentElement.classList.remove('gymratik-loading');document.querySelector('#appSplash').setAttribute('aria-hidden','true')")
    context.close()

    reduced_context = browser.new_context(viewport={"width": 412, "height": 915}, reduced_motion="reduce", is_mobile=True, has_touch=True)
    reduced_context.add_init_script("sessionStorage.setItem('gymratik-install-confirmed-v1','true');localStorage.setItem('gymratik-network-preference-v2','ask');sessionStorage.setItem('gymratik-network-permission-v1-answer','denied')")
    reduced_page = reduced_context.new_page()
    reduced_page.goto(f"http://127.0.0.1:{PORT}/", wait_until="domcontentloaded")
    reduced_page.wait_for_function("!document.documentElement.classList.contains('gymratik-loading') && (!document.querySelector('#appSplash') || getComputedStyle(document.querySelector('#appSplash')).visibility === 'hidden')", timeout=15_000)
    reduced_page.evaluate("window.scrollTo({top:0,behavior:'instant'})")
    reduced_page.wait_for_function("window.scrollY === 0 && (() => { const hero=document.querySelector('.hero')?.getBoundingClientRect(); return hero && hero.top < innerHeight && hero.bottom > 0; })()")
    reduced_page.wait_for_function("document.querySelector('#heroStrengthArt')?.currentSrc.endsWith('gymratik-cover-seated-v1-poster.webp')")
    reduced = reduced_page.locator("#heroStrengthArt").evaluate("element => ({src:element.currentSrc,complete:element.complete,naturalWidth:element.naturalWidth,animation:getComputedStyle(element).animationName})")
    capture_visual(reduced_page, "home-cover-reduced-motion-mobile.png")
    reduced_context.close()
    if not reduced["complete"] or reduced["naturalWidth"] != 372 or not reduced["src"].endswith("gymratik-cover-seated-v1-poster.webp") or reduced["animation"] != "none":
        raise AssertionError(f"prefers-reduced-motion no usa el poster estático: {reduced}")
    animation_path = ROOT / "assets/branding/gymratik-cover-seated-breath-50fps.webp"
    with Image.open(animation_path) as animation:
        frame_count = animation.n_frames
    frame_durations = read_webp_frame_durations(animation_path)
    cycle_duration_ms = sum(frame_durations)
    return {
        "viewport": [412, 915],
        "frames": frame_count,
        "nominalFps": round(frame_count * 1000 / cycle_duration_ms),
        "cycleDurationMs": cycle_duration_ms,
        "welcomeMotion": "mascotas-sentadas-con-deriva-css-sutil",
        "splashBreathing": "respiracion-local-suave-en-ciclo-cerrado",
        "loop": "closed",
        "welcomeImageStatic": True,
        "splashFramesAdvance": True,
        "offscreenWelcomeRemainsStatic": True,
        "reducedMotionPoster": True,
        "responsiveViewports": cover_viewports,
    }


class QuietHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def copyfile(self, source, outputfile):
        try:
            super().copyfile(source, outputfile)
        except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
            self.close_connection = True

    def log_message(self, _format, *_args):
        pass


def create_isolated_server() -> ThreadingHTTPServer:
    """Serve synthetic tests on a high loopback port accepted by Chromium/Edge."""
    for _attempt in range(32):
        port = random.SystemRandom().randrange(MIN_SAFE_TEST_PORT, 65536)
        try:
            server = ThreadingHTTPServer(("127.0.0.1", port), QuietHandler)
        except OSError:
            continue
        else:
            return server
    raise OSError("No se pudo reservar un puerto dinámico permitido por Chromium/Edge")


def assert_image_inventory(page, routine_name: str) -> dict:
    images = page.locator("img")
    for index in range(images.count()):
        image = images.nth(index)
        source = image.get_attribute("src") or ""
        state = image.evaluate("""image => {const box=image.getBoundingClientRect();let painted=true;for(let node=image;node;node=node.parentElement){const style=getComputedStyle(node);if(node.hidden||style.display==='none'||style.visibility==='hidden'||Number(style.opacity)===0){painted=false;break}}return {visible:painted&&box.width>0&&box.height>0,hidden:image.hidden,complete:image.complete,naturalWidth:image.naturalWidth}}""")
        if not source or state["hidden"] or not state["visible"] or not image.is_visible():
            continue
        # A continuously breathing cover is never considered geometrically
        # stable by Playwright's auto-scroll action. An instant DOM scroll is
        # deterministic and still triggers lazy loading at the target image.
        image.evaluate("image => image.scrollIntoView({block:'center',behavior:'instant'})")
        refreshed = image.evaluate("image => {const box=image.getBoundingClientRect();let painted=true;for(let node=image;node;node=node.parentElement){const style=getComputedStyle(node);if(node.hidden||style.display==='none'||style.visibility==='hidden'||Number(style.opacity)===0){painted=false;break}}return {visible:painted&&box.width>0&&box.height>0,hidden:image.hidden,connected:image.isConnected}}")
        if not refreshed["connected"] or refreshed["hidden"] or not refreshed["visible"] or not image.is_visible():
            continue
        try:
            image_handle = image.element_handle()
            for _attempt in range(3):
                page.wait_for_function(
                    """image => {
                      if (!image?.isConnected || !image.complete || image.naturalWidth <= 0 || image.naturalHeight <= 0) return false;
                      const signature = `${image.currentSrc || image.src}:${image.naturalWidth}x${image.naturalHeight}`;
                      if (image.__gymratikAuditSource === signature) image.__gymratikAuditStablePolls = (image.__gymratikAuditStablePolls || 0) + 1;
                      else { image.__gymratikAuditSource = signature; image.__gymratikAuditStablePolls = 1; }
                      return image.__gymratikAuditStablePolls >= 2;
                    }""",
                    arg=image_handle,
                    timeout=20_000,
                )
                decoded = image.evaluate("""async image => {
                  const before = image.currentSrc || image.src;
                  try { await image.decode(); } catch (error) {}
                  const after = image.currentSrc || image.src;
                  return {before, after, complete:image.complete, width:image.naturalWidth, height:image.naturalHeight};
                }""")
                if decoded["before"] == decoded["after"] and decoded["complete"] and decoded["width"] > 0 and decoded["height"] > 0:
                    break
            else:
                raise AssertionError(f"fuente inestable o sin dimensiones decodificadas: {decoded}")
        except Exception as error:
            details = image.evaluate("image => ({src:image.currentSrc||image.src, declared:image.getAttribute('src'), complete:image.complete, width:image.naturalWidth, height:image.naturalHeight})")
            raise AssertionError(f"{routine_name}: recurso no decodifica al mostrarse: {source[:140]}; estado={details}") from error
    page.evaluate("window.scrollTo({top:0,behavior:'instant'})")
    # Scrolling back can trigger the battery-aware GIF/poster swap one last
    # time. Require decoded dimensions and an unchanged source across two
    # polls; `complete` alone can describe a stale request during a source swap.
    try:
        page.wait_for_function(
            """() => [...document.images].every(image => {
          const rect = image.getBoundingClientRect();
          const onScreen = rect.bottom > 0 && rect.top < innerHeight && rect.right > 0 && rect.left < innerWidth;
          let painted=true;for(let node=image;node;node=node.parentElement){const style=getComputedStyle(node);if(node.hidden||style.display==='none'||style.visibility==='hidden'||Number(style.opacity)===0){painted=false;break}}
          const visible = onScreen && painted && rect.width > 0 && rect.height > 0;
          return !visible || (image.complete && image.naturalWidth > 0 && image.naturalHeight > 0);
        })""",
            timeout=20_000,
        )
    except Exception as error:
        pending = page.evaluate("""() => [...document.images].filter(image => {
          const r=image.getBoundingClientRect(),s=getComputedStyle(image);
          return r.bottom>0&&r.top<innerHeight&&r.right>0&&r.left<innerWidth&&!image.hidden
            &&r.width>0&&r.height>0&&s.display!=='none'&&s.visibility!=='hidden'&&Number(s.opacity)!==0
            &&(!image.complete||image.naturalWidth<=0||image.naturalHeight<=0);
        }).map(image=>({id:image.id,className:image.className,alt:image.alt,html:image.outerHTML.slice(0,260),src:image.currentSrc||image.src,motion:image.dataset.batteryMotionSrc||'',complete:image.complete,
          size:[image.naturalWidth,image.naturalHeight],box:(()=>{const r=image.getBoundingClientRect();return [r.left,r.top,r.right,r.bottom]})(),
          paused:image.dataset.batteryPaused||'',fallback:image.parentElement?.querySelector('.warmupFallback,.gifFallback')?.currentSrc||''}))""")
        raise AssertionError(f"{routine_name}: imágenes visibles no estabilizaron tras volver al inicio: {pending}") from error
    page.wait_for_timeout(120)
    page.wait_for_function(
        """() => {
          const images = [...document.images];
          const visible = images.filter(image => {
            const rect=image.getBoundingClientRect();let painted=true;for(let node=image;node;node=node.parentElement){const style=getComputedStyle(node);if(node.hidden||style.display==='none'||style.visibility==='hidden'||Number(style.opacity)===0){painted=false;break}}
            return rect.bottom>0 && rect.top<innerHeight && rect.right>0 && rect.left<innerWidth
              && painted && rect.width>0 && rect.height>0;
          });
          if (!visible.every(image => image.complete && image.naturalWidth>0 && image.naturalHeight>0)) return false;
          const signature = visible.map(image => `${image.currentSrc||image.src}:${image.naturalWidth}x${image.naturalHeight}`).join('|');
          const stable = window.__gymratikImageAuditSignature === signature;
          window.__gymratikImageAuditSignature = signature;
          return stable;
        }""",
        timeout=5_000,
    )
    inventory = page.evaluate(
        """async () => {
          const images = [...document.images];
          return await Promise.all(images.map(async image => {
            const rect = image.getBoundingClientRect();
            let painted=true;for(let node=image;node;node=node.parentElement){const ancestorStyle=getComputedStyle(node);if(node.hidden||ancestorStyle.display==='none'||ancestorStyle.visibility==='hidden'||Number(ancestorStyle.opacity)===0){painted=false;break}}
            const rendered = painted && rect.width > 0 && rect.height > 0;
            const onScreen = rect.bottom > 0 && rect.top < innerHeight && rect.right > 0 && rect.left < innerWidth;
            const visible = rendered && onScreen;
            const style=getComputedStyle(image);
            let decodeError = '';
            const sourceBeforeDecode = image.currentSrc || image.src;
            if (!image.complete || image.naturalWidth <= 0 || image.naturalHeight <= 0) {
              if (visible) decodeError = 'visible image is incomplete or has no decoded dimensions';
            } else if (visible) {
              try { await image.decode(); } catch (error) {
                // Battery-aware GIFs can swap to their poster while decode() is
                // pending. Retry the current source before calling it broken.
                const sourceAfterFailure = image.currentSrc || image.src;
                if (sourceAfterFailure !== sourceBeforeDecode) {
                  try { await image.decode(); } catch (retryError) { decodeError = String(retryError); }
                } else {
                  decodeError = String(error);
                }
              }
            }
            const frame = image.closest('.warmupVisual,.gifFrame');
            const fallback = image.parentElement?.querySelector('.warmupFallback,.gifFallback');
            const fallbackRect = fallback?.getBoundingClientRect();
            return {
              src: image.currentSrc?.startsWith('data:') ? `data:${image.currentSrc.slice(5, image.currentSrc.indexOf(';') > 0 ? image.currentSrc.indexOf(';') : image.currentSrc.indexOf(','))}` : image.currentSrc || image.src,
              motionSource: image.dataset.batteryMotionSrc || '',
              className: image.className,
              complete: image.complete,
              naturalWidth: image.naturalWidth,
              naturalHeight: image.naturalHeight,
              renderedWidth: Math.round(rect.width),
              renderedHeight: Math.round(rect.height),
              display: style.display,
              visible,
              mediaState: frame?.dataset.mediaState || '',
              fallback: fallback ? {
                complete: fallback.complete,
                naturalWidth: fallback.naturalWidth,
                naturalHeight: fallback.naturalHeight,
                renderedWidth: Math.round(fallbackRect.width),
                renderedHeight: Math.round(fallbackRect.height),
                src: fallback.currentSrc || fallback.src,
                visible: fallbackRect.width > 0 && fallbackRect.height > 0 && getComputedStyle(fallback).display !== 'none'
              } : null,
              decodeError
            };
          }));
        }"""
    )
    intentional_empty = lambda item: not item["src"] and not item["visible"]
    broken = [item for item in inventory if item["src"] and item["visible"] and (not item["complete"] or not item["naturalWidth"] or not item["naturalHeight"] or item["decodeError"])]
    if broken:
        raise AssertionError(f"{routine_name}: imágenes que no decodifican: {json.dumps(broken, ensure_ascii=False)}")
    invalid_layout = [item for item in inventory if item["visible"] and (item["renderedWidth"] <= 0 or item["renderedHeight"] <= 0)]
    if invalid_layout:
        raise AssertionError(f"{routine_name}: imágenes sin tamaño renderizado: {invalid_layout}")
    remote = [item["src"] for item in inventory if item["src"] and not item["src"].startswith(("http://127.0.0.1:", "http://localhost:", "data:image/"))]
    if remote:
        raise AssertionError(f"{routine_name}: recursos visuales inesperados fuera del servidor local: {remote}")
    return {
        "images": len(inventory),
        "rendered": sum(item["visible"] for item in inventory),
        "offlineStaticFallbacks": 0,
        "animatedExerciseMedia": sum("/videos/" in item["motionSource"] for item in inventory),
    }


def assert_exercise_phase_pairs(page, routine_name: str) -> dict:
    """Verifica que cada ejercicio tenga dos imágenes estáticas válidas.

    Hip thrust es la única excepción deliberada: su recurso de movimiento fue
    rechazado por no corresponder a la máquina; se conserva una guía visual de
    tres pasos y no se etiqueta una ilustración incorrecta como inicio/final.
    """
    cards = page.locator("article.card[data-exercise-index]")
    checked = 0
    static_only = 0
    animated = 0
    for index in range(cards.count()):
        card = cards.nth(index)
        exercise_number = card.get_attribute("data-exercise-index") or str(index + 1)
        motion_gifs = card.locator("img.routineExerciseGif")
        motion_source = (
            motion_gifs.first.get_attribute("data-battery-motion-src")
            or motion_gifs.first.get_attribute("src")
            or ""
        ).split("?", 1)[0].casefold() if motion_gifs.count() else ""
        expected_mode = "ANIMATED_SVG" if re.search(r"\.svg(?:$|[?#])", motion_source) else "GIF" if re.search(r"\.gif(?:\.optimized\.webp)?(?:$|[?#])", motion_source) else "STATIC_ONLY"
        if card.get_attribute("data-media-mode") != expected_mode:
            raise AssertionError(f"{routine_name}: ejercicio {exercise_number} modo de medio esperado={expected_mode}; observado={card.get_attribute('data-media-mode')!r}")
        if expected_mode in {"GIF", "ANIMATED_SVG"}:
            if motion_gifs.count() != 1:
                raise AssertionError(f"{routine_name}: ejercicio {exercise_number} debe tener un solo medio animado")
            motion = motion_gifs.first
            poster_source = motion.evaluate("image => image.getAttribute('data-static-src') || image.parentElement?.querySelector('.warmupFallback,.gifFallback')?.getAttribute('src') || ''")
            if not poster_source:
                raise AssertionError(f"{routine_name}: ejercicio {exercise_number} no tiene un poster local para el modo Lite")
            page.evaluate("() => { document.documentElement.dataset.powerMode = 'lite'; window.dispatchEvent(new CustomEvent('gymratik:display-mode-change', { detail: { mode: 'lite' } })); }")
            motion.scroll_into_view_if_needed()
            page.wait_for_function(
                "({image, poster}) => image.dataset.batteryMotionSrc && image.dataset.batteryPaused === 'true' && image.getAttribute('src') === poster",
                arg={"image": motion.element_handle(), "poster": poster_source},
                timeout=5_000,
            )
            page.evaluate("() => { document.documentElement.dataset.powerMode = 'full'; window.dispatchEvent(new CustomEvent('gymratik:display-mode-change', { detail: { mode: 'full' } })); }")
            page.wait_for_function(
                "image => image.dataset.batteryMotionSrc && image.dataset.batteryPaused !== 'true' && image.getAttribute('src') === image.dataset.batteryMotionSrc",
                arg=motion.element_handle(),
                timeout=5_000,
            )
            motion_src = motion.get_attribute("src") or ""
            if not re.search(r"\.svg(?:$|[?#])|\.gif(?:\.optimized\.webp)?(?:$|[?#])", motion_src, re.I):
                raise AssertionError(f"{routine_name}: ejercicio {exercise_number} usa un formato de movimiento no admitido: {motion_src!r}")
            motion_alt = (motion.get_attribute("alt") or "").strip()
            if not motion_alt:
                raise AssertionError(f"{routine_name}: medio animado del ejercicio {exercise_number} sin descripción técnica")
            page.wait_for_function(
                "image => image.complete && image.naturalWidth > 0 && image.naturalHeight > 0",
                arg=motion.element_handle(),
                timeout=20_000,
            )
            animated += 1
        else:
            static_only += 1
        if routine_name == "Rutina_Dia_2_Pierna_Gluteo_V1.html" and exercise_number == "2":
            guide = card.locator(".hipThrustGuideTitle")
            if guide.count() != 3 or card.locator(".phaseRow .phaseCol").count():
                raise AssertionError(f"{routine_name}: hip thrust debe conservar su guía explícita de tres pasos")
            continue

        row = card.locator(".phaseRow")
        columns = row.locator(":scope > .phaseCol")
        if row.count() != 1 or columns.count() != 2:
            raise AssertionError(f"{routine_name}: ejercicio {exercise_number} debe tener exactamente las fases inicio y final")
        row.evaluate("element => element.scrollIntoView({block:'center',behavior:'instant'})")
        endpoints = []
        for phase_index, expected_label in enumerate(("inicio", "final")):
            column = columns.nth(phase_index)
            label = (column.locator(".phaseLabel").inner_text() if column.locator(".phaseLabel").count() else "").casefold()
            if expected_label not in label:
                raise AssertionError(f"{routine_name}: ejercicio {exercise_number} fase {phase_index + 1} sin etiqueta {expected_label!r}")
            image = column.locator(".photo img.realphoto")
            if image.count() != 1:
                raise AssertionError(f"{routine_name}: ejercicio {exercise_number} fase {expected_label} no tiene exactamente una imagen real")
            try:
                page.wait_for_function(
                    "image => image.complete && image.naturalWidth >= 180 && image.naturalHeight >= 180",
                    arg=image.element_handle(),
                    timeout=20_000,
                )
                image.evaluate("image => image.decode()")
            except Exception as error:
                raise AssertionError(f"{routine_name}: ejercicio {exercise_number} fase {expected_label} no decodifica a resolución mínima") from error
            state = image.evaluate("image => {const r=image.getBoundingClientRect(),p=image.closest('.photo')?.getBoundingClientRect();return {src:image.currentSrc||image.src,alt:image.alt,box:[r.width,r.height],frame:p?[p.width,p.height]:[0,0],fit:getComputedStyle(image).objectFit}}")
            if not state["alt"].strip() or min(state["box"]) <= 0 or min(state["frame"]) <= 0:
                raise AssertionError(f"{routine_name}: ejercicio {exercise_number} fase {expected_label} no es legible/renderizable: {state}")
            if state["fit"] not in ("contain", "scale-down"):
                raise AssertionError(f"{routine_name}: ejercicio {exercise_number} fase {expected_label} usa recorte {state['fit']!r}")
            endpoints.append(state["src"])
        if endpoints[0] == endpoints[1]:
            raise AssertionError(f"{routine_name}: ejercicio {exercise_number} repite el mismo recurso para inicio y final")
        checked += 1
    return {"exercisePairsValidated": checked, "staticOnlyExercises": static_only, "animatedExercises": animated, "intentionalHipThrustGuide": routine_name == "Rutina_Dia_2_Pierna_Gluteo_V1.html"}


def assert_warmup_single_viewers(page, routine_name: str) -> dict:
    """Each warm-up block exposes all choices but mounts and loads one GIF at a time."""
    groups = page.locator(".warmupSingleViewer")
    if not groups.count():
        raise AssertionError(f"{routine_name}: no se generaron visores únicos de calentamiento")
    before_keys = page.evaluate("() => Object.keys(localStorage).sort()")
    checked = []
    for group_index in range(groups.count()):
        group = groups.nth(group_index)
        images = group.locator(":scope > .warmupVisual .warmupGif")
        choices = group.locator(".warmupMediaChoice")
        if images.count() != 1 or choices.count() < 2:
            raise AssertionError(
                f"{routine_name}: bloque {group_index + 1} debe tener un solo GIF y opciones: "
                f"gifs={images.count()} opciones={choices.count()}"
            )
        group.scroll_into_view_if_needed()
        for choice_index in range(choices.count()):
            choice = choices.nth(choice_index)
            expected_src = choice.get_attribute("data-gif-src") or ""
            expected_poster = choice.get_attribute("data-poster-src") or ""
            expected_label = choice.get_attribute("data-label") or ""
            if not expected_src or not expected_poster or not expected_label:
                raise AssertionError(f"{routine_name}: alternativa sin GIF, poster o rótulo")
            click_control(choice)
            image = images.first
            page.wait_for_function(
                "({image, source}) => image.getAttribute('src') === source && !image.hidden && image.naturalWidth > 0",
                arg={"image": image.element_handle(), "source": expected_src},
            )
            image.evaluate("image => image.decode()")
            rendered = image.evaluate(
                "image => ({src:new URL(image.getAttribute('src'),location.href).pathname,"
                "naturalWidth:image.naturalWidth,naturalHeight:image.naturalHeight,hidden:image.hidden,"
                "alt:image.alt,posterHidden:image.parentElement.querySelector('.warmupFallback').hidden})"
            )
            expected_path = page.evaluate("src => new URL(src,location.href).pathname", expected_src)
            if (
                rendered["src"] != expected_path
                or not rendered["naturalWidth"]
                or not rendered["naturalHeight"]
                or rendered["hidden"]
                or not rendered["posterHidden"]
                or not rendered["alt"].strip()
                or choice.get_attribute("aria-pressed") != "true"
            ):
                raise AssertionError(f"{routine_name}: alternativa no se mostró correctamente: {rendered}")
            selected = group.locator('.warmupMediaChoice[aria-pressed="true"]').count()
            if selected != 1 or images.count() != 1:
                raise AssertionError(f"{routine_name}: hay más de una alternativa activa en el calentamiento")
            if SCREENSHOT_DIR:
                routine_id = routine_name.split("_")[2]
                screenshot_path = SCREENSHOT_DIR / f"day-{routine_id}-warmup-{group_index + 1:02}-{choice_index + 1:02}.png"
                screenshot_path.parent.mkdir(parents=True, exist_ok=True)
                group.screenshot(path=str(screenshot_path))
            checked.append(expected_label)
        first = group.locator(".warmupMediaChoice").first
        click_control(first)
        group.evaluate("element => element.scrollIntoView({block:'center',behavior:'instant'})")
    after_keys = page.evaluate("() => Object.keys(localStorage).sort()")
    if before_keys != after_keys:
        raise AssertionError(f"{routine_name}: elegir una animación alteró claves de progreso local")
    return {"groups": groups.count(), "choicesChecked": checked, "oneGifMountedPerGroup": True, "progressKeysUnchanged": True}


def assert_visual_resource_quality(page, routine_name: str) -> dict:
    """Valida tamaño, proporción, ajuste y legibilidad de recursos instructivos."""
    audit = page.evaluate("""() => {
      const techniqueAccordions=[...document.querySelectorAll('article.card details.techAccordion')];
      techniqueAccordions.forEach(details=>{details.open=true});
      const rect = element => { const r=element.getBoundingClientRect(); return {width:r.width,height:r.height}; };
      const images = [...document.querySelectorAll('.phaseRow .photo img.realphoto,.warmupVisual img,.gifFrame img,.muscleDayVisual img')].map(image => {
        const box=rect(image), parent=rect(image.parentElement), style=getComputedStyle(image);
        return {group:image.matches('.phaseRow .photo img.realphoto')?'exercise':image.matches('.warmupVisual img')?'warmup':image.matches('.gifFrame img')?'gif':'anatomy',src:image.currentSrc||image.src,motionSource:image.dataset.batteryMotionSrc||'',alt:image.alt,ariaHidden:image.getAttribute('aria-hidden')==='true',naturalWidth:image.naturalWidth,naturalHeight:image.naturalHeight,width:box.width,height:box.height,parentWidth:parent.width,parentHeight:parent.height,fit:style.objectFit,position:style.objectPosition,hidden:image.hidden,display:style.display};
      });
      const captions=[...document.querySelectorAll('.phaseRow .phaseLabel,.phaseRow .source,.warmupHead p,.warmupCopy p,.warmupInstructions')].map(element=>({tag:element.tagName,className:String(element.className),text:element.textContent.trim().slice(0,90),fontSize:parseFloat(getComputedStyle(element).fontSize),width:rect(element).width})).filter(item=>item.width>0);
      const techniqueGuides=[...document.querySelectorAll('article.card[data-exercise-index]')].map(card=>{const panel=card.querySelector('.techSteps'),steps=[...(panel?.querySelectorAll(':scope > .techStep')||[])],box=panel?.getBoundingClientRect(),style=panel?getComputedStyle(panel):null;return {exercise:card.dataset.exerciseIndex,stepTypes:steps.map(step=>['setup','move','warning'].find(type=>step.classList.contains(type))||'missing'),stepTitles:steps.map(step=>step.querySelector('.techStepTitle span')?.textContent.trim()||''),columns:style?style.gridTemplateColumns.split(/\\s+/).filter(Boolean).length:0,width:box?.width||0,steps:steps.map(step=>{const r=step.getBoundingClientRect(),text=step.querySelector('.techStepText'),t=text?.getBoundingClientRect(),s=text?getComputedStyle(text):null;return {width:r.width,height:r.height,textWidth:t?.width||0,textClientWidth:text?.clientWidth||0,fontSize:s?parseFloat(s.fontSize):0}})}});
      const instructional=images.filter(image=>image.group==='exercise'&&!image.hidden&&image.display!=='none');
      const cropFractions=instructional.filter(image=>image.fit==='cover'&&image.naturalWidth&&image.naturalHeight&&image.width&&image.height).map(image=>{const source=image.naturalWidth/image.naturalHeight,box=image.width/image.height;return 1-Math.min(source,box)/Math.max(source,box)});
      const warmupViewers=[...document.querySelectorAll('.warmupSingleViewer')].map(group=>{const frame=group.querySelector(':scope > .warmupVisual'),g=group.getBoundingClientRect(),f=frame?.getBoundingClientRect(),style=getComputedStyle(group),buttons=[...group.querySelectorAll('.warmupMediaChoice')].map(button=>{const r=button.getBoundingClientRect();return {width:r.width,height:r.height,left:r.left,right:r.right}});return {viewport:innerWidth,groupWidth:g.width,frameWidth:f?.width||0,frameHeight:f?.height||0,paddingLeft:parseFloat(style.paddingLeft),paddingRight:parseFloat(style.paddingRight),widthRatio:g.width&&f?f.width/g.width:0,buttons}});
      techniqueAccordions.forEach(details=>{details.open=false});
      return {images,captions,techniqueGuides,exerciseImages:instructional.length,minExerciseWidth:instructional.length?Math.min(...instructional.map(image=>image.width)):0,minExerciseHeight:instructional.length?Math.min(...instructional.map(image=>image.height)):0,maxExerciseCoverCrop:cropFractions.length?Math.max(...cropFractions):0,minCaptionFont:captions.length?Math.min(...captions.map(caption=>caption.fontSize)):0,fitModes:[...new Set(images.map(image=>image.fit))],warmupViewers};
    }""")
    visible_images = [item for item in audit["images"] if not item["hidden"] and item["display"] != "none"]
    invalid = [item for item in visible_images if item["naturalWidth"] and (item["width"] <= 0 or item["height"] <= 0)]
    distorted = [item for item in visible_images if item["naturalWidth"] and item["fit"] == "fill" and item["width"] and item["height"] and abs((item["naturalWidth"] / item["naturalHeight"]) - (item["width"] / item["height"])) > 0.12]
    missing_alt = [item["src"] for item in visible_images if item["group"] in ("exercise", "warmup") and not item["ariaHidden"] and not item["alt"].strip()]
    cropped_instructional = [item for item in audit["images"] if item["group"] == "exercise" and not item["hidden"] and item["display"] != "none" and item["fit"] != "contain"]
    if invalid or distorted or missing_alt or cropped_instructional:
        raise AssertionError(f"{routine_name}: recurso sin escala/alt utilizable: invalid={invalid}, distorted={distorted}, missingAlt={missing_alt}, cropped={cropped_instructional}")
    if audit["exerciseImages"] and (audit["minExerciseWidth"] < 96 or audit["minExerciseHeight"] < 68):
        raise AssertionError(f"{routine_name}: imagen de ejercicio demasiado pequeña: {audit}")
    if audit["minCaptionFont"] and audit["minCaptionFont"] < 12:
        small_captions = [item for item in audit["captions"] if item["width"] > 0 and item["fontSize"] < 12]
        raise AssertionError(f"{routine_name}: texto instructivo menor a 12 CSS px: {audit['minCaptionFont']}; elementos={small_captions}")
    invalid_guides = [guide for guide in audit["techniqueGuides"] if guide["stepTypes"] != ["setup", "move", "warning"] or guide["stepTitles"] != ["Posición", "Movimiento", "Evita"] or guide["columns"] != 1 or any(step["width"] <= 0 or step["height"] < 52 or step["fontSize"] < 12 or step["textWidth"] > step["textClientWidth"] + 1 for step in guide["steps"])]
    if invalid_guides:
        raise AssertionError(f"{routine_name}: la guía técnica no usa el marco/orden común y legible en cada ejercicio: {invalid_guides}; guías={audit['techniqueGuides']}")
    if audit["maxExerciseCoverCrop"] > 0.48:
        worst = [item for item in audit["images"] if item["group"] == "exercise" and item["fit"] == "cover"]
        raise AssertionError(f"{routine_name}: recorte potencialmente excesivo (>48% de un eje): {audit['maxExerciseCoverCrop']:.2%}; recursos={worst}")
    invalid_warmup_viewers = [
        item for item in audit["warmupViewers"]
        if item["widthRatio"] < 0.9
        or not (4 <= item["paddingLeft"] <= 7.1 and 4 <= item["paddingRight"] <= 7.1)
        or any(button["height"] < 44 or button["left"] < -1 or button["right"] > item["viewport"] + 1 for button in item["buttons"])
    ]
    if invalid_warmup_viewers:
        raise AssertionError(f"{routine_name}: visor de calentamiento estrecho o controles difíciles de tocar: {invalid_warmup_viewers}")
    return {key:value for key,value in audit.items() if key != "images"} | {"imageGroups":{group:sum(item["group"]==group or (group=="gif" and "/videos/" in item["motionSource"]) for item in audit["images"]) for group in ("exercise","warmup","gif","anatomy")}}


def assert_animation_changes(page, image) -> None:
    has_css_motion = image.evaluate("element => getComputedStyle(element).animationName !== 'none'")
    diagnostic = """element => {
      const style = getComputedStyle(element);
      const rect = element.getBoundingClientRect();
      const parent = element.parentElement;
      const parentStyle = parent ? getComputedStyle(parent) : null;
      return {
        src: element.currentSrc,
        loaded: element.complete,
        naturalSize: [element.naturalWidth, element.naturalHeight],
        motion: element.dataset.motion || null,
        animation: style.animationName,
        duration: style.animationDuration,
        playState: style.animationPlayState,
        transform: style.transform,
        rect: [rect.x, rect.y, rect.width, rect.height],
        parentAnimation: parentStyle?.animationName || null,
        visibility: document.visibilityState,
        reducedMotion: matchMedia('(prefers-reduced-motion: reduce)').matches
      };
    }"""
    if not has_css_motion:
        first_frame = image.screenshot(animations="disabled")
        for _ in range(10):
            time.sleep(0.22)
            if first_frame != image.screenshot(animations="disabled"):
                return
        raise AssertionError(f"No avanzó el elemento visual; GIF o fallback inmóvil: {image.evaluate(diagnostic)}")
    snapshot = """element => {
      const canvas = document.createElement('canvas');
      canvas.width = canvas.height = 128;
      const context = canvas.getContext('2d', {willReadFrequently:true});
      let pixels = 2166136261;
      try {
        context.drawImage(element, 0, 0, 128, 128);
        const data = context.getImageData(0, 0, 128, 128).data;
        for (let index = 0; index < data.length; index += 20) pixels = Math.imul(pixels ^ data[index], 16777619);
      } catch (_) { pixels = 0; }
      return `${getComputedStyle(element).transform}:${pixels}:${element.currentSrc}`;
    }"""
    motion_samples = image.evaluate("""async element => {
      const samples = [];
      for (let index = 0; index < 12; index += 1) {
        await new Promise(requestAnimationFrame);
        const animation = element.getAnimations()[0];
        samples.push({
          transform: getComputedStyle(element).transform,
          animationTime: animation?.currentTime ?? null,
          timelineTime: document.timeline.currentTime
        });
      }
      return samples;
    }""")
    if len({sample["transform"] for sample in motion_samples}) > 1:
        return
    raise AssertionError(f"La animación CSS no cambia de pose entre fotogramas: {image.evaluate(diagnostic)}; muestras={motion_samples}")


def assert_summary_mascot_layout(page, routine_name: str) -> dict:
    state = page.evaluate("""() => {
      const summary=document.querySelector('#floatingSessionSummary');
      const toggle=document.querySelector('#summaryToggle');
      const wrap=document.querySelector('.summaryMascotWrap');
      const image=document.querySelector('#summaryActivityMascot');
      if(!summary||!toggle||!wrap||!image) return {missing:true};
      const rect=node=>{const r=node.getBoundingClientRect();return {left:r.left,right:r.right,top:r.top,bottom:r.bottom,width:r.width,height:r.height};};
      const imageRect=rect(image), toggleRect=rect(toggle);
      let clippingAncestor=null;
      for(let node=wrap.parentElement;node;node=node.parentElement){
        const style=getComputedStyle(node), bounds=node.getBoundingClientRect();
        const clipsX=['hidden','clip','auto','scroll'].includes(style.overflowX);
        const clipsY=['hidden','clip','auto','scroll'].includes(style.overflowY);
        if((clipsX&&(imageRect.left<bounds.left-1||imageRect.right>bounds.right+1))||(clipsY&&(imageRect.top<bounds.top-1||imageRect.bottom>bounds.bottom+1))){
          clippingAncestor={id:node.id,className:String(node.className),overflowX:style.overflowX,overflowY:style.overflowY,bounds:rect(node)};break;
        }
      }
      return {
        image:imageRect,toggle:toggleRect,cssWidth:parseFloat(getComputedStyle(image).width),
        overflow:{summary:getComputedStyle(summary).overflow,toggle:getComputedStyle(toggle).overflow,wrap:getComputedStyle(wrap).overflow},
        extendsAbove:toggleRect.top-imageRect.top,clippingAncestor,
        insideViewport:imageRect.left>=-1&&imageRect.right<=innerWidth+1&&imageRect.top>=0&&imageRect.bottom<=innerHeight+1
      };
    }""")
    if state.get("missing") or state["cssWidth"] < 100 or state["extendsAbove"] < 20:
        raise AssertionError(f"{routine_name}: la mascota no tiene el tama\xf1o o salida visual esperados sobre la barra: {state}")
    if any(value != "visible" for value in state["overflow"].values()) or state["clippingAncestor"] or not state["insideViewport"]:
        raise AssertionError(f"{routine_name}: la mascota queda recortada por la barra, un ancestro o el viewport: {state}")
    return state


def assert_series_segment_fill_stable(page, routine_name: str) -> str:
    segment = page.locator("article.card .seriesProgressSegment.is-current")
    transform = segment.evaluate("element => getComputedStyle(element, '::after').transform")
    time.sleep(1.25)
    after = segment.evaluate("element => getComputedStyle(element, '::after').transform")
    if transform != after:
        raise AssertionError(f"{routine_name}: el relleno de la serie oscila durante actividad: {transform} -> {after}")
    return transform


def assert_mascot(page, variant: str, state: str, reduced: bool = False, static_fallback: bool = False) -> str:
    reduced = reduced or page.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches")
    image = page.locator("#summaryActivityMascot")
    pose_state = {
        "start": "idle", "ready": "ready", "preparing": "preparing",
        "approximation": "warmup", "strength": "strength", "cardio": "cardio",
        "mobility": "mobility", "rest": "rest", "celebration": "approval",
    }[state]
    motion_asset_expected = not reduced and not static_fallback
    expected_suffix = (
        f"{variant}-activity-{state}-50fps.webp"
        if motion_asset_expected
        else f"states-v1/{variant}-{pose_state}.png.optimized.webp"
    )
    try:
        page.wait_for_function(
            "suffix => document.querySelector('#summaryActivityMascot')?.getAttribute('src')?.endsWith(suffix)",
            arg=expected_suffix,
            timeout=10_000,
        )
    except Exception as error:
        actual = page.locator("#summaryActivityMascot").evaluate("element => ({src:element.getAttribute('src'),requestedSrc:element.dataset.requestedSrc,loadedSrc:element.dataset.loadedSrc,motion:element.dataset.motion,hidden:element.hidden,documentHidden:document.hidden,activity:document.querySelector('#summaryActivityStatus')?.dataset.activity,variant:window.gymratikMascotVariant,complete:element.complete,naturalWidth:element.naturalWidth})")
        raise AssertionError(
            f"La mascota no cargó el recurso esperado *{expected_suffix}; actual={actual}"
        ) from error
    src = image.get_attribute("src") or ""
    if not src.endswith(expected_suffix):
        raise AssertionError(f"Mascota inesperada: src={src!r}; se esperaba *{expected_suffix}")
    if image.is_hidden() or image.get_attribute("data-motion") != state or image.get_attribute("data-pose-state") != pose_state:
        status = page.locator("#summaryActivityStatus").evaluate("element => ({activity: element.dataset.activity, label: element.querySelector('#summaryActivityLabel')?.textContent, mascotHidden: document.querySelector('#summaryActivityMascot')?.hidden, motion: document.querySelector('#summaryActivityMascot')?.dataset.motion})")
        raise AssertionError(f"La mascota debe seguir visible y reflejar el modo {state}/{pose_state}: {status}")
    dimensions = image.evaluate("async image => { await image.decode(); return [image.naturalWidth, image.naturalHeight, image.offsetWidth, image.offsetHeight]; }")
    if dimensions[0:2] != [128, 128] or min(dimensions[2:]) <= 0:
        raise AssertionError(f"La mascota no se renderiza a tamaño válido: {dimensions}")
    if not reduced and not static_fallback and dimensions[2] < 50:
        raise AssertionError(f"La mascota de estado debe aprovechar mejor el espacio de la cabecera: {dimensions}")
    expected_animation = {
        "cardio": "mascotCardioCadence", "strength": "mascotStrengthEffort",
        "mobility": "mascotMobilityFlow", "start": "mascotIdleBreath",
        "ready": "mascotReadyShift", "preparing": "mascotPreparationBrace",
        "approximation": "mascotWarmupFlow", "rest": "mascotRecoveryBreath",
        "celebration": "mascotApprovalCelebrate",
    }.get(state)
    if expected_animation:
        animation = image.evaluate("element => getComputedStyle(element).animationName")
        if motion_asset_expected and animation != "none":
            raise AssertionError(f"El movimiento de {state} debe venir del loop a 50 fps, no de la transformación CSS: {animation!r}")
        if not motion_asset_expected and not reduced and animation != expected_animation:
            raise AssertionError(f"La mascota no tiene la animación específica de {state}: {animation!r}")
    if motion_asset_expected:
        assert_animation_changes(page, image)
    return src


def validate_mascot_motion_assets(browser) -> dict:
    """Decode every activity WebP in Chromium and prove its frames change."""
    context = browser.new_context(service_workers="block")
    page = context.new_page()
    page.goto(f"http://127.0.0.1:{PORT}/", wait_until="domcontentloaded")
    records = page.evaluate("""async () => {
      if (!('ImageDecoder' in window)) throw new Error('ImageDecoder no está disponible en este Chromium');
      const variants=['female','male','neutral'];
      const activities=['start','ready','preparing','approximation','strength','cardio','mobility','rest','celebration'];
      const results=[];
      for (const variant of variants) for (const activity of activities) {
        const url=`./data/profile/mascot-motion/${variant}-activity-${activity}-50fps.webp`;
        const response=await fetch(url,{cache:'no-store'});
        if(!response.ok) throw new Error(`HTTP ${response.status}: ${url}`);
        const decoder=new ImageDecoder({data:await response.arrayBuffer(),type:'image/webp'});
        await decoder.tracks.ready;
        const count=decoder.tracks.selectedTrack.frameCount;
        const first=await decoder.decode({frameIndex:0});
        const middle=await decoder.decode({frameIndex:30});
        const canvas=document.createElement('canvas');canvas.width=canvas.height=128;
        const ctx=canvas.getContext('2d',{willReadFrequently:true});
        ctx.drawImage(first.image,0,0);const a=ctx.getImageData(0,0,128,128).data;
        ctx.clearRect(0,0,128,128);ctx.drawImage(middle.image,0,0);const b=ctx.getImageData(0,0,128,128).data;
        let changedPixels=0;for(let i=0;i<a.length;i+=4)if(a[i]!==b[i]||a[i+1]!==b[i+1]||a[i+2]!==b[i+2]||a[i+3]!==b[i+3])changedPixels++;
        first.image.close();middle.image.close();decoder.close();
        const expectedFrames=activity==='start'?220:120;
        if(count!==expectedFrames||changedPixels<20)throw new Error(`Secuencia inmóvil/incompleta ${url}: frames=${count}, esperados=${expectedFrames}, cambios=${changedPixels}`);
        results.push({variant,activity,frames:count,changedPixels});
      }
      return results;
    }""")
    context.close()
    if len(records) != 27:
        raise AssertionError(f"Se esperaban 27 secuencias animadas y Chromium verificó {len(records)}")
    return {"sequencesDecoded": len(records), "fps": 50, "frameRateVerified": True, "changedPosePairs": len(records)}


def assert_approval_toast(page, variant: str) -> dict:
    toast = page.locator("#gymratikEncouragement")
    page.wait_for_function("() => document.querySelector('#gymratikEncouragement')?.classList.contains('is-visible')", timeout=5_000)
    mascot = toast.locator(".toastMascot")
    source_suffix = f"states-v1/{variant}-approval.png.optimized.webp" if variant in ("male", "female") else "neutral-exercise-still.webp"
    page.wait_for_function(
        "suffix => document.querySelector('#gymratikEncouragement .toastMascot')?.getAttribute('src')?.endsWith(suffix) && document.querySelector('#gymratikEncouragement .toastMascot')?.complete && document.querySelector('#gymratikEncouragement .toastMascot')?.naturalWidth > 0",
        arg=source_suffix,
        timeout=5_000,
    )
    if not toast.is_visible() or not mascot.is_visible():
        raise AssertionError("El toast de aprobación o su mascota no son visibles")
    dimensions = mascot.evaluate("image => {const r=image.getBoundingClientRect();return [image.naturalWidth,image.naturalHeight,r.width,r.height]}")
    animation = mascot.evaluate("image => getComputedStyle(image).animationName")
    if dimensions[:2] != [128, 128] or min(dimensions[2:]) < 40 or animation != "mascotToastApproval":
        raise AssertionError(f"La mascota de aprobación no se renderiza/animada correctamente: {dimensions}, {animation}")
    return {"visible": True, "srcSuffix": source_suffix, "dimensions": dimensions, "animation": animation}


def assert_activity_feedback(page, activity: str) -> dict:
    """Comprueba que actividad/descanso transmiten estado mediante color y pulso real."""
    styles = page.evaluate("""() => {
      const toggle=document.querySelector('#summaryToggle');
      const status=document.querySelector('#summaryActivityStatus');
      const indicator=status?.querySelector('.summaryActivityIndicator');
      const button=document.querySelector('article.card .completeSetButton');
      const segment=document.querySelector('article.card .seriesProgressSegment.is-current');
      const style=element=>element?getComputedStyle(element):null;
      const toggleStyle=style(toggle), indicatorStyle=style(indicator), buttonStyle=style(button), segmentStyle=style(segment);
      return {
        activity:status?.dataset.activity,
        toggleClass:toggle?.className,
        toggleBackground:toggleStyle?.backgroundImage,
        indicatorColor:indicatorStyle?.backgroundColor,
        indicatorAnimation:indicatorStyle?.animationName,
        indicatorDuration:indicatorStyle?.animationDuration,
        buttonClass:button?.className,
        segmentClass:segment?.className,
        segmentAnimation:segmentStyle?.animationName,
        segmentDuration:segmentStyle?.animationDuration
      };
    }""")
    if activity in {"active", "strength"}:
        checks = (
            styles["activity"] == ("strength" if activity == "strength" else "active"),
            "isActive" in styles["toggleClass"],
            "19, 105, 91" in styles["toggleBackground"],
            styles["indicatorColor"] == "rgb(101, 242, 221)",
            styles["indicatorAnimation"] == "activityFastPulse",
            styles["indicatorDuration"] == "0.65s",
            "is-series-active" in styles["buttonClass"],
            "is-active" in styles["segmentClass"],
            styles["segmentAnimation"] == "activityFastPulse",
            styles["segmentDuration"] == "0.65s",
        )
    elif activity == "rest":
        checks = (
            styles["activity"] == "rest",
            "isResting" in styles["toggleClass"],
            "112, 79, 21" in styles["toggleBackground"],
            styles["indicatorColor"] == "rgb(255, 210, 119)",
            styles["indicatorAnimation"] == "restSlowPulse",
            styles["indicatorDuration"] == "0.65s",
            "is-resting" in styles["buttonClass"],
            "is-resting" in styles["segmentClass"],
            styles["segmentAnimation"] == "restSlowPulse",
            styles["segmentDuration"] == "0.65s",
        )
    else:
        raise ValueError(f"Estado de actividad desconocido: {activity}")
    if not all(checks):
        raise AssertionError(f"Feedback visual/animado incorrecto para {activity}: {styles}")
    return styles


def hold_fill_snapshot(button) -> dict:
    """Return the rendered fill and animation state while a long press is active."""
    return button.evaluate(r"""element => {
      const style = getComputedStyle(element);
      const firstLayer = style.backgroundSize.split(',')[0].trim().split(/\s+/)[0];
      const rect = element.getBoundingClientRect();
      const size = Number.parseFloat(firstLayer);
      const fillPercent = firstLayer.endsWith('%') ? size : (rect.width ? size / rect.width * 100 : 0);
      const properties = style.transitionProperty.split(',').map(value => value.trim());
      const durations = style.transitionDuration.split(',').map(value => value.trim());
      const timeMs = value => Number.parseFloat(value) * (value.endsWith('ms') ? 1 : 1000);
      const transitionIndex = properties.indexOf('background-size');
      const animationDurations = style.animationDuration.split(',').map(value => value.trim());
      return {
        holding: element.classList.contains('is-holding'),
        fillPercent,
        backgroundSize: style.backgroundSize,
        transitionProperty: properties[transitionIndex] || '',
        transitionDurationMs: transitionIndex < 0 ? 0 : timeMs(durations[transitionIndex] || durations[0] || '0s'),
        animationName: style.animationName,
        animationDurationMs: timeMs(animationDurations[0] || '0s'),
        holdProgress: style.getPropertyValue('--hold-progress').trim()
      };
    }""")


def assert_hold_fill_progress(probe: dict | None, routine_name: str, exercise: int, kind: str, expected_transition_ms: int, minimum_fill_percent: float = 10) -> dict:
    if probe is None or not probe["holding"] or not minimum_fill_percent < probe["fillPercent"] < 90:
        raise AssertionError(f"{routine_name}: {kind} del ejercicio {exercise} no mostró llenado progresivo intermedio: {probe}")
    contract = assert_hold_animation_contract(probe, routine_name, exercise, kind, expected_transition_ms)
    return {**contract, "fillPercent": round(probe["fillPercent"], 1)}


def assert_hold_animation_contract(probe: dict | None, routine_name: str, exercise: int, kind: str, expected_transition_ms: int) -> dict:
    """Verify the shared CSS transition/pulse without trusting a virtual-clock midpoint."""
    if probe is None or not probe["holding"]:
        raise AssertionError(f"{routine_name}: {kind} del ejercicio {exercise} no mantuvo el estado de pulsación: {probe}")
    if probe["transitionProperty"] != "background-size" or probe["transitionDurationMs"] != expected_transition_ms:
        raise AssertionError(f"{routine_name}: duración/propiedad de llenado no estandarizada para {kind} del ejercicio {exercise}: {probe}")
    if probe["animationName"] != "holdPressPulse" or probe["animationDurationMs"] != 650:
        raise AssertionError(f"{routine_name}: pulso visual no estandarizado para {kind} del ejercicio {exercise}: {probe}")
    return {"exercise": exercise, "kind": kind, "transitionMs": probe["transitionDurationMs"], "animation": probe["animationName"], "animationMs": probe["animationDurationMs"]}


def dispatch_touch_hold(page, button, duration_ms: int, release_click: bool = True, virtual_clock: bool = True, progress_probe_at_ms: int | None = None) -> dict | None:
    physical_hold = getattr(page, "_gt6_physical_hold", None)
    if physical_hold:
        physical_hold(page, button, duration_ms, release_click=release_click, virtual_clock=virtual_clock)
        return None
    if progress_probe_at_ms is not None and not 0 < progress_probe_at_ms < duration_ms:
        raise ValueError("progress_probe_at_ms debe quedar dentro del intervalo de pulsación")
    pointer = {"pointerId": 7, "pointerType": "touch", "isPrimary": True, "button": 0, "buttons": 1}
    button.evaluate("element => element.setAttribute('data-e2e-hold-target', 'true')")
    button.evaluate("element => { delete element.dataset.e2ePointerDownReceived; element.addEventListener('pointerdown', () => { element.dataset.e2ePointerDownReceived = 'true'; }, { capture: true, once: true }); }")
    button.dispatch_event("pointerdown", pointer)
    try:
        probe_started_at = time.perf_counter()
        # La clase se agrega sincrónicamente en pointerdown. Consultarla por
        # requestAnimationFrame con page.clock congelado introduce falsos timeouts.
        holding_started = button.evaluate("element => element.classList.contains('is-holding')")
        if not holding_started:
            diagnostic = button.evaluate("""async element => ({
              buttonClass:element.className,disabled:element.disabled,connected:element.isConnected,
              pointerDownReceived:element.dataset.e2ePointerDownReceived === 'true',ariaLabel:element.getAttribute('aria-label'),
              now:Date.now(),restCue:element.closest('article.card')?.querySelector('.metric.rest .timeCue')?.textContent || '',
              activity:document.querySelector('#summaryActivityStatus')?.dataset.activity || '',
              activityText:document.querySelector('#summaryActivityStatus')?.innerText || '',
              trackerIndex:element.closest('.exerciseTracker')?.dataset.exerciseIndex || '',
              seriesKeys:element.closest('.exerciseTracker')?.dataset.seriesKeys || '',
              persistedTiming:(await window.TrainingProgressStore.getRoutineState(`day${location.pathname.match(/Rutina_Dia_(\\d+)/)?.[1]||'1'}`))?.__timing?.exercises || {}
            })""")
            raise AssertionError(f"pointerdown no activó el feedback is-holding del botón: {diagnostic}")
        fill_probe = None
        if progress_probe_at_ms is not None:
            if virtual_clock:
                page.clock.run_for(progress_probe_at_ms)
            else:
                page.wait_for_timeout(progress_probe_at_ms)
            fill_probe = hold_fill_snapshot(button)
            if fill_probe is not None:
                fill_probe["sampleDelayMs"] = round((time.perf_counter() - probe_started_at) * 1000)
            remaining_ms = duration_ms - progress_probe_at_ms
        else:
            remaining_ms = duration_ms
        if virtual_clock:
            page.clock.run_for(remaining_ms)
        else:
            page.wait_for_timeout(remaining_ms)
        button.dispatch_event("pointerup", {**pointer, "buttons": 0})
        if release_click:
            button.dispatch_event("click", {})
    finally:
        button.evaluate("element => element.removeAttribute('data-e2e-hold-target')")
    return fill_probe


def select_valid_performance(card) -> None:
    """Selecciona ambos datos con el incremento inicial disponible del equipo."""
    physical_select = getattr(card.page, "_gt6_physical_select_performance", None)
    if physical_select:
        physical_select(card)
        return
    reps = card.locator("input.performanceReps")
    load = card.locator("input.performanceLoad")
    reps.focus()
    reps.press("ArrowRight")
    load.focus()
    load.press("ArrowRight")
    if reps.get_attribute("data-selected") != "true" or card.locator(".performanceLoadValue").get_attribute("data-selected") != "true":
        raise AssertionError("No se pudo seleccionar una repetición y carga válidas para la serie")


def click_control(locator) -> None:
    """Usa gesto táctil CDP cuando el locator pertenece al WebAPK físico."""
    physical_tap = getattr(locator.page, "_gt6_physical_tap", None)
    if physical_tap:
        physical_tap(locator)
    else:
        locator.click()


def wait_for_saved_series(page, routine_id: int, exercise_number: int, key: str, timeout_seconds: float = 15.0) -> dict:
    """Espera una escritura estable en IndexedDB y devuelve el snapshot observado."""
    deadline = time.monotonic() + timeout_seconds
    previous_snapshot = None
    stable_reads = 0
    last_snapshot = None
    while time.monotonic() < deadline:
        last_snapshot = page.evaluate(
            """async args => {
              const state = await window.TrainingProgressStore.getRoutineState(`day${args.routineId}`) || {};
              return { done: state[args.key] === true, performance: state.__performance?.[String(args.exercise)]?.[args.key] || null };
            }""",
            {"routineId": routine_id, "exercise": exercise_number, "key": key},
        )
        record = last_snapshot.get("performance") or {}
        try:
            valid = bool(last_snapshot.get("done")) and float(record.get("reps") or 0) > 0 and record.get("load") is not None and float(record.get("durationMs") or 0) > 0
        except (TypeError, ValueError):
            valid = False
        if valid:
            signature = json.dumps(last_snapshot, sort_keys=True)
            stable_reads = stable_reads + 1 if signature == previous_snapshot else 1
            previous_snapshot = signature
            if stable_reads >= 2:
                return last_snapshot
        else:
            previous_snapshot = None
            stable_reads = 0
        page.wait_for_timeout(50)
    raise AssertionError(f"IndexedDB no conservó de forma estable la serie {key}: {last_snapshot}")


def install_test_clock(page) -> None:
    """Install deterministic time in Chromium, including CDP-connected Android."""
    physical_install = getattr(page, "_gt6_test_clock_install", None)
    if physical_install:
        physical_install()
    else:
        # Functional runs advance simulated rest by hours. Starting near
        # midnight can expire the fixture session and hide its saved state.
        deterministic_noon = datetime.now().astimezone().replace(hour=12, minute=0, second=0, microsecond=0)
        page.clock.install(time=deterministic_noon)


def advance_test_clock(page, duration_ms: int) -> None:
    """Advance test time; fast-forward long gaps without replaying every animation frame."""
    physical_advance = getattr(page, "_gt6_test_clock_advance", None)
    if physical_advance:
        physical_advance(duration_ms)
    elif duration_ms >= 30_000:
        page.clock.fast_forward(duration_ms)
    else:
        page.clock.run_for(duration_ms)


def read_routine_state(page, routine_id: str | int) -> dict:
    """Read the operational routine snapshot from IndexedDB in E2E checks."""
    value = str(routine_id)
    if not value.startswith("day"):
        value = f"day{value}"
    return page.evaluate("async routineId => await window.TrainingProgressStore.getRoutineState(routineId) || {}", value)


def complete_cardio_minimum(page, warmup, routine_name: str) -> None:
    """Verify early transition is rejected and the 16-minute boundary unlocks mobility."""
    if warmup.get_attribute("data-phase") != "cardio" or not warmup.is_disabled():
        raise AssertionError(f"{routine_name}: cardio debe mantener bloqueado el avance antes de 16 minutos")
    skip = page.locator("#skipWarmupCardio")
    if not skip.is_visible() or skip.is_disabled():
        raise AssertionError(f"{routine_name}: la opción independiente para omitir cardio no está disponible")
    warmup.dispatch_event("click")
    click_control(skip)
    if warmup.get_attribute("data-phase") != "cardio":
        raise AssertionError(f"{routine_name}: un clic en avanzar u omitir evitó la espera o el gesto de 10 s")
    advance_test_clock(page, 15 * 60 * 1000)
    if not warmup.is_disabled():
        raise AssertionError(f"{routine_name}: el avance se habilitó antes de 16 minutos")
    advance_test_clock(page, 60 * 1000)
    if warmup.is_disabled():
        raise AssertionError(f"{routine_name}: el avance siguió bloqueado al completar 16 minutos")
    click_control(warmup)
    if warmup.get_attribute("data-phase") != "mobility":
        raise AssertionError(f"{routine_name}: no se pudo pasar a movilidad al completar 16 minutos")
    click_control(warmup)
    if warmup.get_attribute("data-phase") != "done":
        raise AssertionError(f"{routine_name}: no se pudo finalizar el calentamiento tras cardio y movilidad")


def complete_cardio_minimum_with_elapsed_state(page, warmup, routine_name: str):
    """Advance only the persisted cardio timestamp; keep the 16-minute rule intact."""
    if warmup.get_attribute("data-phase") != "cardio" or not warmup.is_disabled():
        raise AssertionError(f"{routine_name}: el fixture debe estar en cardio bloqueado antes de adelantar el reloj")
    routine_id = re.search(r"Rutina_Dia_(\d+)_", routine_name).group(1)
    storage_key = f"fitlovers-day{routine_id}-series-v1"
    page.evaluate(
        "async routineId => { const state=await window.TrainingProgressStore.getRoutineState(`day${routineId}`); const cardio=state?.__timing?.warmup; if (!cardio || cardio.phase!=='cardio') throw new Error('No hay cardio activo para adelantar en el fixture E2E'); cardio.cardioStartedAt=Date.now()-16*60*1000-1000; await window.TrainingProgressStore.capture({routineId:`day${routineId}`,state}); }",
        routine_id,
    )
    page.reload(wait_until="domcontentloaded")
    page.wait_for_function(
        "() => { const button=document.querySelector('#warmupAction'); const skip=document.querySelector('#skipWarmupCardio'); return button?.dataset.phase==='cardio' && !button.disabled && skip?.hidden===false; }",
        timeout=5_000,
    )
    return page.locator("#warmupAction")


def validate_cardio_skip_keyboard(browser, name: str) -> dict[str, bool]:
    """Verify the shared 10 s hold using Space, including early-release cancellation."""
    context = browser.new_context(viewport={"width": 412, "height": 915}, is_mobile=True, has_touch=True, service_workers="block")
    context.add_init_script("sessionStorage.setItem('gymratik-install-confirmed-v1','true')")
    page = context.new_page()
    install_test_clock(page)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(f"http://127.0.0.1:{PORT}/data/rutinas_autocontenidas/canonicas/{quote(name)}", wait_until="domcontentloaded")
        page.wait_for_selector("#warmupAction")
        action = page.locator("#warmupAction")
        click_control(action)
        advance_test_clock(page, 16_000)
        skip = page.locator("#skipWarmupCardio")
        if not skip.is_visible() or action.get_attribute("data-phase") != "cardio":
            raise AssertionError(f"{name}: no se pudo enfocar el control de omisión al entrar en cardio")
        skip.focus()
        if page.evaluate("() => document.activeElement?.id") != "skipWarmupCardio":
            raise AssertionError(f"{name}: el control de omisión de cardio no recibió el foco de teclado")
        page.keyboard.down("Space")
        advance_test_clock(page, 5_000)
        if action.get_attribute("data-phase") != "cardio":
            raise AssertionError(f"{name}: se omitió cardio antes de soltar Space a los 5 s")
        page.keyboard.up("Space")
        if action.get_attribute("data-phase") != "cardio":
            state = page.evaluate("() => ({phase:document.querySelector('#warmupAction')?.dataset.phase,focused:document.activeElement?.id,holding:document.querySelector('#skipWarmupCardio')?.classList.contains('is-holding'),progress:document.querySelector('#skipWarmupCardio')?.style.getPropertyValue('--hold-progress'),status:document.querySelector('#warmupCardioSkipStatus')?.textContent})")
            raise AssertionError(f"{name}: soltar a los 5 s omitió el cardio: {state}")
        if skip.evaluate("element => element.style.getPropertyValue('--hold-progress')") != "0%":
            raise AssertionError(f"{name}: soltar el teclado no reinició el llenado del control")
        skip.focus()
        page.keyboard.down("Space")
        advance_test_clock(page, 10_000)
        if action.get_attribute("data-phase") != "mobility":
            raise AssertionError(f"{name}: mantener Space durante 10 s no omitió cardio")
        saved = page.evaluate("async () => { const day=location.pathname.match(/Rutina_Dia_(\\d+)/)?.[1] || '1'; const state=await window.TrainingProgressStore.getRoutineState(`day${day}`) || {}; return {warmup:state.__timing?.warmup, cardio:document.querySelector('#warmupCardioElapsed')?.textContent, phase:document.querySelector('#warmupPhase')?.textContent}; }")
        page.keyboard.up("Space")
        if not saved["warmup"].get("cardioSkipped") or not saved["warmup"].get("cardioSkippedAt"):
            raise AssertionError(f"{name}: la omisión de cardio no se persistió: {saved}")
        if saved["cardio"] != "Omitido" or "cardio omitido" not in saved["phase"].lower():
            raise AssertionError(f"{name}: la interfaz no identificó el cardio omitido: {saved}")
        click_control(action)
        if action.get_attribute("data-phase") != "done":
            raise AssertionError(f"{name}: la movilidad no pudo finalizar tras omitir cardio")
        if errors:
            raise AssertionError(f"{name}: errores JavaScript durante la omisión por teclado: {errors}")
        return {"earlyReleaseCancelled": True, "keyboardHoldSkipped": True, "skipPersisted": True, "mobilityStillRequired": True}
    finally:
        context.close()


def validate_missing_performance_confirmation(browser, name: str) -> dict[str, bool]:
    """Verifica cancelar y aceptar el registro explícito sin repeticiones ni carga."""
    context = browser.new_context(viewport={"width": 412, "height": 915}, is_mobile=True, has_touch=True)
    context.add_init_script("sessionStorage.setItem('gymratik-install-confirmed-v1', 'true')")
    page = context.new_page()
    page_errors: list[str] = []
    page.on("pageerror", lambda error: page_errors.append(str(error)))
    install_test_clock(page)
    page.goto(f"http://127.0.0.1:{PORT}/data/rutinas_autocontenidas/canonicas/{quote(name)}", wait_until="domcontentloaded")
    page.wait_for_selector("article.card[data-exercise-index] .completeSetButton")
    if page.locator("#summaryToggle").get_attribute("aria-expanded") != "false" or not page.locator("#summaryBody").evaluate("element => element.hidden"):
        context.close()
        raise AssertionError(f"{name}: el resumen flotante debe iniciar compacto para no cubrir los controles")
    required_labels = [label.strip() for label in page.locator("article.card[data-exercise-index]").first.locator(".performanceRequired").all_text_contents()]
    if required_labels != ["Requerido", "Requerida"]:
        context.close()
        raise AssertionError(f"{name}: repeticiones y carga deben presentarse como requeridas; etiquetas={required_labels}")
    warmup = page.locator("#warmupAction")
    click_control(warmup)
    advance_test_clock(page, 16_000)
    complete_cardio_minimum(page, warmup, name)
    card = page.locator("article.card[data-exercise-index]").first
    button = card.locator(".completeSetButton")
    select_valid_performance(card)
    click_control(button)  # inicia aproximación
    advance_test_clock(page, 20_000)
    click_control(button)  # registra aproximación y entra en descanso
    if getattr(page, "_gt6_physical_hold", None):
        dispatch_touch_hold(page, button, 5_150)
    else:
        # El descanso mínimo incluye el margen agregado de la rutina; 5 min
        # virtuales aseguran que el control ya pueda avanzar a la preparación.
        advance_test_clock(page, 300_000)
        click_control(button)  # preparación de la primera serie efectiva
    advance_test_clock(page, 16_000)
    if page.locator("#summaryActivityStatus").get_attribute("data-activity") != "strength":
        diagnostic = page.evaluate("""async () => {
          const button=document.querySelector('article.card[data-exercise-index="0"] .completeSetButton');
          const day=location.pathname.match(/Rutina_Dia_(\\d+)/)?.[1]||'1';
          const saved=await window.TrainingProgressStore.getRoutineState(`day${day}`)||{};
          const activity=document.querySelector('#summaryActivityStatus');
          return {activity:activity?.dataset.activity,activityText:activity?.innerText,button:button?.innerText,
            aria:button?.getAttribute('aria-label'),disabled:button?.disabled,
            timing:saved.__timing?.exercises?.['1'],warmupPerformance:saved.__warmupPerformance?.['1']};
        }""")
        context.close()
        raise AssertionError(f"{name}: no se pudo iniciar la serie para probar el diálogo de omisión: {diagnostic}")
    # Aproximación y serie efectiva usan borradores separados; registra datos
    # en la serie actual antes de verificar los controles para quitarlos.
    select_valid_performance(card)
    click_control(card.locator(".performanceRepsActions .performanceClear"))
    click_control(card.locator(".performanceLoadOutputRow .performanceClear"))
    click_control(button)
    dialog = page.locator("#performanceMissingDialog")
    if not dialog.is_visible() or "repeticiones" not in dialog.inner_text().lower() or "carga" not in dialog.inner_text().lower():
        context.close()
        raise AssertionError(f"{name}: no advirtió los dos datos omitidos en un diálogo accesible")
    click_control(dialog.locator("button[value='cancel']"))
    if page.locator("#summaryActivityStatus").get_attribute("data-activity") != "strength" or card.locator(".exerciseProgress").inner_text().strip() != "0/" + str(card.locator(".seriesProgressSegment").count()):
        context.close()
        raise AssertionError(f"{name}: cancelar el diálogo alteró la serie")
    click_control(button)
    click_control(dialog.locator("button[value='continue']"))
    page.wait_for_function("document.querySelector('#summaryActivityStatus')?.dataset.activity === 'rest'")
    if page.locator("#summaryToggle").get_attribute("aria-expanded") != "false" or not page.locator("#summaryBody").evaluate("element => element.hidden"):
        context.close()
        raise AssertionError(f"{name}: el resumen flotante se expandió automáticamente y cubrió el registro durante el descanso")
    progress_state = page.evaluate("""async () => { const day=location.pathname.match(/Rutina_Dia_(\\d+)/)?.[1]||'1'; return (await window.TrainingProgressStore.getRoutineState(`day${day}`))?.__performance || {}; }""")
    record = (progress_state or {}).get("1", {}).get("e1s1")
    if not record or record.get("reps") is not None or record.get("load") is not None:
        context.close()
        raise AssertionError(f"{name}: aceptar no guardó explícitamente los campos omitidos como nulos: {record}")
    context.close()
    return {"cancelKeepsSetActive": True, "acceptSavesNullRepsAndLoad": True}


def validate_suspicious_load_confirmation(browser, name: str) -> dict[str, bool]:
    """Confirma que una carga compatible con confusión lb/kg requiera decisión explícita."""
    context = browser.new_context(viewport={"width": 412, "height": 915}, is_mobile=True, has_touch=True)
    context.add_init_script("sessionStorage.setItem('gymratik-install-confirmed-v1', 'true')")
    page = context.new_page()
    install_test_clock(page)
    url = f"http://127.0.0.1:{PORT}/data/rutinas_autocontenidas/canonicas/{quote(name)}"
    page.goto(url, wait_until="domcontentloaded")
    page.wait_for_selector("article.card[data-exercise-index] .completeSetButton")
    exercise_name = page.locator("article.card[data-exercise-index]").first.locator(".exTitle").inner_text().strip()
    page.evaluate("""async name => {
      await window.TrainingProgressStore.clearAll();
      await window.TrainingProgressStore.saveProfile({displayName:'E2E carga', sex:'male', units:'metric'});
      const started = Date.now() - 8 * 86400000;
      const day = location.pathname.match(/Rutina_Dia_(\\d)/)?.[1] || '1';
      await window.TrainingProgressStore.capture({routineId:`day${day}`, state:{
        e1s1:true, __timing:{sessionStartedAt:started, sessionEndedAt:started+600000, sessionEndReason:'completed', warmup:{phase:'done'}},
        __performance:{'1':{e1s1:{title:name,reps:12,load:50,loadUnit:'kg',loadKg:50,durationMs:60000}}}
      }});
    }""", exercise_name)
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector("article.card[data-exercise-index] input.performanceLoad")
    card = page.locator("article.card[data-exercise-index]").first
    page.wait_for_function("""() => document.querySelector('article.card[data-exercise-index] .performanceLoadValue')?.dataset.selected === 'true'""")
    load = card.locator("input.performanceLoad")
    warmup = page.locator("#warmupAction")
    phase = warmup.get_attribute("data-phase")
    if phase in ("start", "idle"):
        click_control(warmup)
        advance_test_clock(page, 16_000)
        phase = warmup.get_attribute("data-phase")
    if phase == "cardio":
        complete_cardio_minimum(page, warmup, name)
    elif phase == "mobility":
        click_control(warmup)
    elif phase != "done":
        context.close()
        raise AssertionError(f"{name}: fase inesperada al preparar el escenario de carga sospechosa: {phase!r}")
    if warmup.get_attribute("data-phase") != "done":
        context.close()
        raise AssertionError(f"{name}: no se pudo completar el calentamiento del escenario de carga sospechosa")
    button = card.locator(".completeSetButton")
    click_control(button)
    advance_test_clock(page, 16_000)
    reps = card.locator("input.performanceReps")
    reps.evaluate("element => { element.value = String(Math.max(Number(element.min) || 8, 10)); element.dispatchEvent(new Event('input',{bubbles:true})); }")
    load.evaluate("element => { element.value = '100'; element.dispatchEvent(new Event('input',{bubbles:true})); }")
    if card.locator(".performanceLoadValue").get_attribute("data-selected") != "true" or card.locator(".performanceRepsValue").get_attribute("data-selected") != "true":
        context.close()
        raise AssertionError(f"{name}: no se pudo seleccionar el peso alto de la prueba")
    click_control(button)
    dialog = page.locator("#performanceLoadWarningDialog")
    if not dialog.is_visible() or "kg y no" not in dialog.inner_text() or "lb" not in dialog.inner_text():
        diagnostic = page.evaluate("""async () => ({dialog:document.querySelector('#performanceLoadWarningDialog')?.innerText,
          activity:document.querySelector('#summaryActivityStatus')?.dataset.activity,
          warningDebug:window.__gymratikLoadWarningDebug,
          button:document.querySelector('article.card[data-exercise-index] .completeSetButton')?.innerText,
          load:document.querySelector('article.card[data-exercise-index] input.performanceLoad')?.value,
          selected:document.querySelector('article.card[data-exercise-index] .performanceLoadValue')?.dataset.selected,
          history:(await window.TrainingProgressStore.getHistory(3)).map(row=>({routineId:row.routineId,performance:row.performance})),
          localStorage:Object.keys(localStorage).map(key=>({key,value:localStorage.getItem(key)?.slice(0,160)}))})""")
        context.close()
        raise AssertionError(f"{name}: falta confirmación explícita kg/lb para una carga que duplica la referencia: {diagnostic}")
    click_control(dialog.locator("button[value='cancel']"))
    state = page.evaluate("""async () => { const day=location.pathname.match(/Rutina_Dia_(\\d+)/)?.[1]||'1'; return (await window.TrainingProgressStore.getRoutineState(`day${day}`))?.__warmupPerformance || {}; }""")
    if state and state.get("1"):
        context.close()
        raise AssertionError(f"{name}: cancelar la advertencia guardó la aproximación: {state}")
    click_control(button)
    if not dialog.is_visible():
        context.close()
        raise AssertionError(f"{name}: no volvió a pedir confirmación tras cancelar")
    click_control(dialog.locator("button[value='continue']"))
    page.wait_for_function("""async () => { const day=location.pathname.match(/Rutina_Dia_(\\d+)/)?.[1]||'1'; const state=await window.TrainingProgressStore.getRoutineState(`day${day}`); return state?.__warmupPerformance?.['1']?.loadKg === 100; }""")
    context.close()
    return {"poundsInterpretationWarned": True, "cancelPreservesDraft": True, "explicitConfirmationRecords": True}


def assert_background_timing_pauses(page, routine_name: str, expected_active_work: bool = True) -> dict:
    result = page.evaluate("""() => {
      const metrics = {cleared: 0, restarted: 0};
      const nativeSetInterval = window.setInterval.bind(window);
      const nativeClearInterval = window.clearInterval.bind(window);
      let hidden = false;
      Object.defineProperty(document, 'hidden', {configurable: true, get: () => hidden});
      window.clearInterval = id => { metrics.cleared += 1; return nativeClearInterval(id); };
      window.setInterval = (callback, delay, ...args) => {
        if (delay === 1000) metrics.restarted += 1;
        return nativeSetInterval(callback, delay, ...args);
      };
      hidden = true;
      document.dispatchEvent(new Event('visibilitychange'));
      const paused = metrics.cleared === 1;
      hidden = false;
      document.dispatchEvent(new Event('visibilitychange'));
      return {paused, resumed: metrics.restarted === 1, metrics};
    }""")
    if expected_active_work and (not result["paused"] or not result["resumed"]):
        raise AssertionError(f"{routine_name}: el cronómetro de segundo plano no se detiene y reanuda correctamente: {result}")
    if not expected_active_work and result["resumed"]:
        raise AssertionError(f"{routine_name}: el cronómetro de segundo plano se activó sin trabajo temporal: {result}")
    return {**result, "expectedActiveWork": expected_active_work}


def assert_timer_advances_while_hidden(page, routine_name: str) -> dict:
    """Verify absolute timer time advances while display refresh is suspended."""
    page.wait_for_timeout(60)
    before = page.evaluate("""async () => {
      const day=location.pathname.match(/Rutina_Dia_(\\d+)/)?.[1]||'1';
      const state=await window.TrainingProgressStore.getRoutineState(`day${day}`);
      const deadline = Number(state?.__timing?.warmup?.preparationEndsAt) || 0;
      const button = document.querySelector('#warmupAction');
      const clock = text => { const match = text.match(/\\b(\\d{1,2}):(\\d{2})\\b/); return match ? Number(match[1]) * 60 + Number(match[2]) : null; };
      const metrics = {cleared: 0, restarted: 0};
      const nativeSetInterval = window.setInterval.bind(window);
      const nativeClearInterval = window.clearInterval.bind(window);
      const originalSetInterval = window.setInterval;
      const originalClearInterval = window.clearInterval;
      let hidden = false;
      Object.defineProperty(document, 'hidden', {configurable: true, get: () => hidden});
      window.setInterval = (callback, delay, ...args) => {
        if (delay === 1000) metrics.restarted += 1;
        return nativeSetInterval(callback, delay, ...args);
      };
      window.clearInterval = id => { metrics.cleared += 1; return nativeClearInterval(id); };
      hidden = true;
      document.dispatchEvent(new Event('visibilitychange'));
      window.__e2eHiddenTimerMetrics = {metrics, originalSetInterval, originalClearInterval};
      return {deadline, remaining: deadline - Date.now(), text: button?.textContent || '', displaySeconds: clock(button?.textContent || ''), metrics};
    }""")
    if before["deadline"] <= 0 or before["remaining"] <= 3_000:
        raise AssertionError(f"{routine_name}: no había una preparación activa para medir el temporizador oculto: {before}")
    page.wait_for_timeout(2_200)
    hidden = page.evaluate("""async () => {
      const day=location.pathname.match(/Rutina_Dia_(\\d+)/)?.[1]||'1';
      const state = await window.TrainingProgressStore.getRoutineState(`day${day}`);
      const deadline = Number(state?.__timing?.warmup?.preparationEndsAt) || 0;
      return {remaining: deadline - Date.now(), displaySeconds: null, deadline};
    }""")
    page.evaluate("""() => {
      const hidden = Object.getOwnPropertyDescriptor(document, 'hidden');
      if (hidden?.configurable) Object.defineProperty(document, 'hidden', {configurable: true, get: () => false});
      document.dispatchEvent(new Event('visibilitychange'));
    }""")
    page.wait_for_timeout(80)
    after = page.evaluate("""async () => {
      const button = document.querySelector('#warmupAction');
      const day=location.pathname.match(/Rutina_Dia_(\\d+)/)?.[1]||'1';
      const state = await window.TrainingProgressStore.getRoutineState(`day${day}`);
      const deadline = Number(state?.__timing?.warmup?.preparationEndsAt) || 0;
      const match = (button?.textContent || '').match(/\\b(\\d{1,2}):(\\d{2})\\b/);
      const displaySeconds = match ? Number(match[1]) * 60 + Number(match[2]) : null;
      const stored = window.__e2eHiddenTimerMetrics;
      const metrics = stored?.metrics || {};
      window.setInterval = stored?.originalSetInterval || window.setInterval;
      window.clearInterval = stored?.originalClearInterval || window.clearInterval;
      delete window.__e2eHiddenTimerMetrics;
      return {deadline, remaining: deadline - Date.now(), text: button?.textContent || '', displaySeconds, metrics};
    }""")
    elapsed = before["remaining"] - hidden["remaining"]
    if elapsed < 1_800 or elapsed > 4_500 or hidden["deadline"] != before["deadline"]:
        raise AssertionError(f"{routine_name}: el tiempo lógico no avanzó con la app oculta: antes={before}, oculto={hidden}, transcurrido={elapsed}")
    if after["metrics"].get("cleared", 0) < 1 or after["metrics"].get("restarted", 0) < 1:
        raise AssertionError(f"{routine_name}: no pausó solo la actualización visual ni la reanudó al volver: {after}")
    if after["remaining"] > hidden["remaining"] + 100 or after["remaining"] < 0:
        raise AssertionError(f"{routine_name}: el contador mostrado no recuperó el tiempo transcurrido: oculto={hidden}, visible={after}")
    if before["displaySeconds"] is not None and after["displaySeconds"] is not None:
        display_delta = before["displaySeconds"] - after["displaySeconds"]
        if display_delta < 1 or display_delta > 4:
            raise AssertionError(f"{routine_name}: la interfaz no reflejó el tiempo oculto en su cuenta regresiva: antes={before}, después={after}")
    return {"logicalTimerContinued": True, "displayRefreshedOnReturn": True, "elapsedWhileHiddenMs": elapsed, "intervalMetrics": after["metrics"]}


def assert_battery_motion_pauses(page, image, routine_name: str, media_name: str) -> dict:
    """Verify an animated asset swaps to its poster offscreen and resumes onscreen."""
    image.scroll_into_view_if_needed()
    page.wait_for_function(
        "image => image.dataset.batteryMotionSrc && image.getAttribute('src') === image.dataset.batteryMotionSrc && image.dataset.batteryPaused !== 'true'",
        arg=image.element_handle(),
    )
    animated_source = image.get_attribute("src")
    if not animated_source or not re.search(r"\.(?:gif|svg|webp)(?:$|[?#])", animated_source, re.I):
        raise AssertionError(f"{routine_name}: recurso animado {media_name} no usa GIF, WebP o SVG: {animated_source!r}")
    assert_animation_changes(page, image)
    page.evaluate("image => { const rect = image.getBoundingClientRect(); const absoluteTop = rect.top + window.scrollY; window.scrollTo(0, Math.max(0, absoluteTop - window.innerHeight - 120)); }", image.element_handle())
    page.wait_for_function("image => image.dataset.batteryPaused === 'true'", arg=image.element_handle())
    poster_source = image.evaluate("image => image.parentElement?.querySelector('.gifFallback,.warmupFallback')?.getAttribute('src') || image.dataset.staticSrc || image.getAttribute('data-static-src')")
    paused_source = image.get_attribute("src")
    if not poster_source or paused_source != poster_source:
        raise AssertionError(f"{routine_name}: {media_name} no cambió a su póster al salir de pantalla: actual={paused_source!r}, póster={poster_source!r}")
    image.scroll_into_view_if_needed()
    page.wait_for_function(
        "image => image.dataset.batteryPaused !== 'true' && image.getAttribute('src') === image.dataset.batteryMotionSrc",
        arg=image.element_handle(),
    )
    if image.get_attribute("src") != animated_source:
        raise AssertionError(f"{routine_name}: {media_name} no restauró el GIF al volver a pantalla")
    assert_animation_changes(page, image)
    return {"pausedOffscreen": True, "posterShown": True, "resumedOnscreen": True, "animatedSource": animated_source, "posterSource": poster_source}


def validate_real_skip_hold_animation(browser, name: str) -> dict:
    """Measure the hold fill at real time without the deterministic test clock."""
    context = browser.new_context(
        viewport={"width": 412, "height": 915},
        device_scale_factor=2,
        is_mobile=True,
        has_touch=True,
        reduced_motion="no-preference",
        service_workers="block",
    )
    context.add_init_script("sessionStorage.setItem('gymratik-install-confirmed-v1','true');localStorage.setItem('gymratik-network-preference-v2','ask');sessionStorage.setItem('gymratik-network-permission-v1-answer','denied')")
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(f"http://127.0.0.1:{PORT}/data/rutinas_autocontenidas/canonicas/{quote(name)}", wait_until="domcontentloaded")
        page.wait_for_function("() => [...document.querySelectorAll('link[rel=stylesheet]')].every(link => link.sheet)")
        page.wait_for_selector("#warmupAction")
        warmup = page.locator("#warmupAction")
        click_control(warmup)
        page.wait_for_timeout(16_000)
        if warmup.get_attribute("data-phase") != "cardio":
            raise AssertionError(f"{name}: preparación inicial no terminó antes de medir el gesto real")
        cardio_skip = page.locator("#skipWarmupCardio")
        if not cardio_skip.is_visible() or warmup.is_disabled() is False:
            raise AssertionError(f"{name}: el botón de cardio debe ofrecer omisión mientras bloquea el avance normal")
        dispatch_touch_hold(page, cardio_skip, 900, virtual_clock=False)
        if warmup.get_attribute("data-phase") != "cardio" or cardio_skip.evaluate("element => element.classList.contains('is-holding') || element.style.getPropertyValue('--hold-progress') !== '0%'"):
            raise AssertionError(f"{name}: un gesto corto no canceló el progreso de omisión de cardio")
        cardio_probe = dispatch_touch_hold(page, cardio_skip, 10_100, virtual_clock=False, progress_probe_at_ms=1_500)
        cardio_contract = assert_hold_fill_progress(cardio_probe, name, 0, "omitir cardio", 10_000)
        if warmup.get_attribute("data-phase") != "mobility":
            raise AssertionError(f"{name}: mantener 10 s no omitió cardio")
        cardio_state = page.evaluate("async () => { const day=location.pathname.match(/Rutina_Dia_(\\d+)/)?.[1]||'1'; return (await window.TrainingProgressStore.getRoutineState(`day${day}`))?.__timing?.warmup || null; }")
        if not cardio_state or not cardio_state.get("cardioSkipped") or page.locator("#warmupCardioElapsed").inner_text().strip() != "Omitido":
            raise AssertionError(f"{name}: cardio omitido no quedó marcado y persistido: {cardio_state}")
        click_control(warmup)
        if warmup.get_attribute("data-phase") != "done":
            raise AssertionError(f"{name}: no se pudo completar movilidad después de omitir cardio")
        # Let the ready-state banner and its layout transition settle so the
        # pointer stays over the same button while the browser animates its fill.
        page.wait_for_timeout(2_500)
        button = page.locator("article.card[data-exercise-index]").first.locator(".skipExerciseButton")
        button.scroll_into_view_if_needed()
        if button.is_disabled():
            raise AssertionError(f"{name}: el botón de omitir no se habilitó después del calentamiento")
        probe = dispatch_touch_hold(page, button, 9_000, virtual_clock=False, progress_probe_at_ms=1_500)
        exercise_contract = assert_hold_fill_progress(probe, name, 1, "saltar ejercicio con reloj real", 10_000)
        if "exerciseSkipped" in (button.locator("xpath=ancestor::*[contains(concat(' ',normalize-space(@class),' '),' exerciseTracker ')]").get_attribute("class") or ""):
            raise AssertionError(f"{name}: el gesto real omitió el ejercicio antes de alcanzar 10 s")
        if errors:
            raise AssertionError(f"{name}: errores JavaScript durante el gesto real: {errors}")
        return {"cardioSkipHoldFillCheck": cardio_contract, "exerciseSkipHoldFillCheck": exercise_contract, "cardioSkipPersisted": True, "earlyReleaseCancelled": True}
    finally:
        context.close()


def validate_real_rest_hold_animation(browser, name: str) -> dict:
    """Measure the 5 s rest-skip fill in a clean mobile context at real time."""
    context = browser.new_context(
        viewport={"width": 412, "height": 915},
        device_scale_factor=2,
        is_mobile=True,
        has_touch=True,
        reduced_motion="no-preference",
        service_workers="block",
    )
    context.add_init_script("sessionStorage.setItem('gymratik-install-confirmed-v1','true');localStorage.setItem('gymratik-network-preference-v2','ask');sessionStorage.setItem('gymratik-network-permission-v1-answer','denied')")
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(f"http://127.0.0.1:{PORT}/data/rutinas_autocontenidas/canonicas/{quote(name)}", wait_until="domcontentloaded")
        page.wait_for_function("() => [...document.querySelectorAll('link[rel=stylesheet]')].every(link => link.sheet)")
        warmup = page.locator("#warmupAction")
        click_control(warmup)
        page.wait_for_timeout(16_000)
        if warmup.get_attribute("data-phase") != "cardio":
            raise AssertionError(f"{name}: preparación inicial no terminó antes de medir el descanso real")
        warmup = complete_cardio_minimum_with_elapsed_state(page, warmup, name)
        click_control(warmup)
        click_control(warmup)
        if warmup.get_attribute("data-phase") != "done":
            raise AssertionError(f"{name}: calentamiento no terminó antes de medir el descanso real")
        page.wait_for_timeout(2_500)
        card = page.locator("article.card[data-exercise-index]").first
        button = card.locator(".completeSetButton")
        select_valid_performance(card)
        click_control(button)
        page.wait_for_timeout(16_000)
        click_control(button)
        if page.locator("#summaryActivityStatus").get_attribute("data-activity") != "rest":
            state = page.evaluate("() => ({activity:document.querySelector('#summaryActivityStatus')?.dataset.activity,button:document.querySelector('article.card .completeSetButton')?.textContent})")
            raise AssertionError(f"{name}: la preparación de la primera serie no inició descanso: {state}")
        probe = dispatch_touch_hold(page, button, 4_000, virtual_clock=False, progress_probe_at_ms=750)
        result = assert_hold_fill_progress(probe, name, 1, "omitir descanso con reloj real", 5_000)
        if page.locator("#summaryActivityStatus").get_attribute("data-activity") != "rest" or "is-holding" in (button.get_attribute("class") or ""):
            raise AssertionError(f"{name}: soltar antes de 5 s no canceló el gesto de descanso")
        if errors:
            raise AssertionError(f"{name}: errores JavaScript durante el gesto real de descanso: {errors}")
        return result
    finally:
        context.close()


def validate_day(browser, name: str, sex: str, variant: str) -> dict:
    context = browser.new_context(
        viewport={"width": 412, "height": 915},
        device_scale_factor=2,
        is_mobile=True,
        has_touch=True,
        reduced_motion="no-preference",
        # El flujo funcional cubre series, cargas y navegación, no la descarga
        # inicial de los 177 recursos. La instalación offline se valida aparte.
        service_workers="allow",
    )
    context.add_init_script("sessionStorage.setItem('gymratik-install-confirmed-v1','true');localStorage.setItem('gymratik-network-preference-v2','ask');sessionStorage.setItem('gymratik-network-permission-v1-answer','denied')")
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(f"http://127.0.0.1:{PORT}/data/rutinas_autocontenidas/canonicas/{quote(name)}", wait_until="networkidle")
    page.bring_to_front()

    background_timing = {"idle": assert_background_timing_pauses(page, name, expected_active_work=False)}
    weekly_reset = validate_weekly_progress_rollover(page, name)
    central_restore = validate_central_progress_restore(browser, name)

    if page.locator("#installGate").count() and page.locator("#installGate").is_visible():
        raise AssertionError(f"{name}: el gate instalado no se aplicó al contexto E2E")
    if sex:
        page.evaluate("sex => window.TrainingProgressStore.saveProfile({sex})", sex)
    else:
        empty_profile = page.evaluate("async () => await window.TrainingProgressStore.getProfile()")
        if empty_profile.get("sex"):
            raise AssertionError(f"{name}: el caso default ya tiene sexo persistido: {empty_profile}")
    page.evaluate("sex => window.TrainingProgressStore.saveProfile({displayName: 'Perfil E2E', sex})", sex)
    page.wait_for_function("expected => window.gymratikMascotVariant === expected", arg=variant)
    page.wait_for_function("document.querySelector('#summaryActivityStatus')?.dataset.activity === 'start'")
    headline = page.locator("#summaryHeadline").inner_text()
    if not re.search(r"\b0/7 ejercicios\b", headline):
        raise AssertionError(f"{name}: contador inicial debe declarar 7 ejercicios; observado={headline!r}")
    start_asset = assert_mascot(page, variant, "start")
    routine_id = name.split("_")[2]
    if SCREENSHOT_DIR:
        page.evaluate("window.scrollTo({top:0,behavior:'instant'})")
        capture_visual(page, f"day-{routine_id}-start-mobile.png")
    if page.locator("#summaryToggle").get_attribute("aria-expanded") == "true":
        click_control(page.locator("#summaryToggle"))
    if page.locator("#summaryBody").is_visible() or not page.locator(".summaryMascotWrap").is_visible():
        raise AssertionError(f"{name}: la mascota de inicio debe permanecer visible con el resumen plegado")
    assert_summary_mascot_layout(page, name)
    assert_animation_changes(page, page.locator("#summaryActivityMascot"))

    images = assert_image_inventory(page, name)
    resource_quality = assert_visual_resource_quality(page, name)
    cards = page.locator("article.card[data-exercise-index]")
    exercise_gifs = cards.locator("img.routineExerciseGif")
    day_number = int(name.split("_")[2])
    expected_exercise_media = {1: 7, 2: 7, 3: 7, 4: 7}[day_number]
    observed_exercise_media = exercise_gifs.count()
    if observed_exercise_media != expected_exercise_media:
        context.close()
        raise AssertionError(f"{name}: medios animados de ejercicio esperados={expected_exercise_media}; observados={observed_exercise_media}")
    svg_motion_count = page.locator(
        "article.card svg animate, article.card svg animateTransform, article.card svg animateMotion"
    ).count()
    if svg_motion_count:
        context.close()
        raise AssertionError(f"{name}: contiene {svg_motion_count} animaciones SVG insertadas en el DOM; el movimiento debe estar en un recurso de imagen independiente")
    # Reactiva el visor en pantalla: fuera de ella el ahorro de batería oculta
    # el GIF y deja visible el póster estático.
    warmup_viewer = page.locator(".warmupSingleViewer").first
    warmup_viewer.scroll_into_view_if_needed()
    click_control(warmup_viewer.locator('.warmupMediaChoice[aria-pressed="true"]'))
    battery_gif = warmup_viewer.locator("img.warmupGif").first
    if battery_gif.count() == 0:
        context.close()
        raise AssertionError(f"{name}: no hay GIF visible para validar pausa/reanudación de ahorro de batería")
    battery_motion = {"warmup": assert_battery_motion_pauses(page, battery_gif, name, "calentamiento")}
    exercise_motion = []
    for gif_index in range(exercise_gifs.count()):
        exercise_gif = exercise_gifs.nth(gif_index)
        exercise_number = exercise_gif.evaluate("image => image.closest('article.card')?.dataset.exerciseIndex || ''")
        exercise_motion.append(
            {
                "exercise": int(exercise_number),
                **assert_battery_motion_pauses(page, exercise_gif, name, f"GIF de técnica ejercicio {exercise_number}"),
            }
        )
    battery_motion["exerciseGifs"] = exercise_motion
    exercise_count = cards.count()
    exercise_name_checks = []
    for index in range(exercise_count):
        card = cards.nth(index)
        tracker = card.locator(".exerciseTracker")
        label = tracker.locator(".exerciseTrackerExerciseName")
        series_button = tracker.locator(".completeSetButton")
        title = card.locator(".exTitle").inner_text().strip()
        if label.count() != 1 or not label.is_visible():
            raise AssertionError(f"{name}: falta el nombre contextual junto al control de series del ejercicio {index + 1}")
        label_text = label.inner_text().strip()
        if title.casefold() not in label_text.casefold():
            raise AssertionError(f"{name}: nombre contextual incorrecto para el ejercicio {index + 1}: título={title!r}, etiqueta={label_text!r}")
        follows = label.evaluate(
            "(element, button) => element.closest('.exerciseTracker') === button.closest('.exerciseTracker') && Boolean(element.compareDocumentPosition(button) & Node.DOCUMENT_POSITION_FOLLOWING)",
            series_button.element_handle(),
        )
        if not follows:
            raise AssertionError(f"{name}: el nombre del ejercicio {index + 1} no precede a sus controles de serie en el mismo bloque")
        exercise_name_checks.append({"exercise": index + 1, "label": label_text, "nearSetControl": True})
    machine_pending_visuals = []
    reps_inputs = page.locator("input.performanceReps")
    load_inputs = page.locator("input.performanceLoad")
    if exercise_count != reps_inputs.count() or exercise_count != load_inputs.count():
        raise AssertionError(f"{name}: selectores de rendimiento incompletos: exercises={exercise_count}, reps={reps_inputs.count()}, loads={load_inputs.count()}")

    # Physical audits retain one accepted screenshot per complete exercise card.
    if SCREENSHOT_DIR:
        for index in range(exercise_count):
            card = cards.nth(index)
            card.scroll_into_view_if_needed()
            page.wait_for_timeout(100)
            card.screenshot(path=str(SCREENSHOT_DIR / f"day-{routine_id}-exercise-{index + 1:02}.png"))

    # Comprueba controles de repeticiones y carga en todos los ejercicios con gestos de teclado.
    for index in range(exercise_count):
        card = cards.nth(index)
        reps = card.locator("input.performanceReps")
        load = card.locator("input.performanceLoad")
        reps.focus()
        reps.press("ArrowRight")
        if reps.get_attribute("data-selected") != "true":
            raise AssertionError(f"{name}: el selector de repeticiones {index + 1} no registra el gesto")
        fill = reps.evaluate("element => element.style.getPropertyValue('--range-progress')")
        if not fill.endswith("%") or float(fill[:-1]) <= 0:
            raise AssertionError(f"{name}: el slider de repeticiones {index + 1} no refleja el valor en su pista")
        if card.locator(".performanceFieldTitleRow .lucide-repeat-2").count() != 1 or card.locator(".performanceLoadHead .lucide-weight").count() != 1:
            raise AssertionError(f"{name}: faltan iconos SVG vectoriales en la zona de registro {index + 1}")
        rep_clear = card.locator(".performanceRepsActions .performanceClear")
        clear_style = rep_clear.evaluate("element => { const style = getComputedStyle(element); const box = element.getBoundingClientRect(); return {border: style.borderStyle, background: style.backgroundColor, color: style.color, height: box.height}; }")
        if clear_style["border"] != "solid" or clear_style["background"] == "rgb(239, 239, 239)" or clear_style["height"] < 34:
            raise AssertionError(f"{name}: el botón Quitar {index + 1} conserva estilo nativo o área insuficiente: {clear_style}")
        touch_targets = card.locator(".performanceRepsNudge").evaluate_all("buttons => buttons.map(button => { const box = button.getBoundingClientRect(); return [box.width, box.height]; })")
        if any(width < 42 or height < 42 for width, height in touch_targets):
            raise AssertionError(f"{name}: botones +/- pequeños para toque en el ejercicio {index + 1}: {touch_targets}")
        click_control(rep_clear)
        if reps.get_attribute("data-selected") != "false":
            raise AssertionError(f"{name}: no se pudo limpiar repeticiones del ejercicio {index + 1}")
        load.focus()
        load.press("ArrowRight")
        if not card.locator(".performanceLoadValue").inner_text().strip():
            raise AssertionError(f"{name}: el deslizador de carga no actualiza su lectura en el ejercicio {index + 1}")
        load_clear = card.locator(".performanceLoadOutputRow .performanceClear")
        click_control(load_clear)
        if load.get_attribute("aria-valuenow") not in (None, "0"):
            raise AssertionError(f"{name}: no se pudo limpiar la carga del ejercicio {index + 1}")
        machine_pending = card.locator(".machinePendingToggle")
        if machine_pending.count() != 1:
            raise AssertionError(f"{name}: el ejercicio {index + 1} no tiene exactamente un control de máquina ocupada")
        machine_pending.scroll_into_view_if_needed()
        if machine_pending.get_attribute("aria-pressed") != "false":
            raise AssertionError(f"{name}: el estado inicial de máquina ocupada es incorrecto en el ejercicio {index + 1}")
        click_control(machine_pending)
        if machine_pending.get_attribute("aria-pressed") != "true":
            raise AssertionError(f"{name}: no se pudo marcar la máquina ocupada en el ejercicio {index + 1}")
        page.wait_for_function("button => button.closest('article.card')?.dataset.machineOccupied === 'true'", arg=machine_pending.element_handle())
        busy_style = card.evaluate("""element => {
          const tracker=element.querySelector('.exerciseTracker');
          const button=element.querySelector('.machinePendingToggle');
          const buttonStyle=getComputedStyle(button);
          const trackerStyle=getComputedStyle(tracker);
          const rect=button.getBoundingClientRect();
          return {
            animation:buttonStyle.animationName,
            duration:buttonStyle.animationDuration,
            iterations:buttonStyle.animationIterationCount,
            zIndex:Number(buttonStyle.zIndex),
            trackerZ:Number(trackerStyle.zIndex),
            overlayZ:Number(getComputedStyle(element,'::after').zIndex),
            filter:buttonStyle.filter,
            opacity:Number(buttonStyle.opacity),
            pointerEvents:buttonStyle.pointerEvents,
            height:rect.height,
          };
        }""")
        if busy_style["animation"] != "machineWaitingPulse" or busy_style["duration"] != "0.65s" or busy_style["iterations"] != "1":
            raise AssertionError(f"{name}: la máquina ocupada no muestra el pulso finito común en el ejercicio {index + 1}: {busy_style}")
        if busy_style["trackerZ"] <= busy_style["overlayZ"] or busy_style["zIndex"] < 5:
            raise AssertionError(f"{name}: el control de máquina ocupada queda cubierto por el velo del ejercicio {index + 1}: {busy_style}")
        if busy_style["filter"] != "none" or busy_style["opacity"] < .99 or busy_style["pointerEvents"] != "auto" or busy_style["height"] < 42:
            raise AssertionError(f"{name}: el control de máquina ocupada perdió visibilidad, interacción o área táctil en el ejercicio {index + 1}: {busy_style}")
        machine_pending_visuals.append({"exercise": index + 1, **busy_style})
        click_control(machine_pending)
        if machine_pending.get_attribute("aria-pressed") != "false":
            raise AssertionError(f"{name}: no se pudo liberar la máquina en el ejercicio {index + 1}")
        if card.locator(".completeSetButton").count() != 1 or card.locator(".skipExerciseButton").count() != 1:
            raise AssertionError(f"{name}: falta el botón dinámico o el control secundario de omisión en el ejercicio {index + 1}")

    # Prueba edición decimal directa y conversión de unidad en el primer ejercicio.
    first = cards.first
    entry_zone = first.locator(".performanceEntry")
    entry_zone.evaluate("element => element.scrollIntoView({block:'center',behavior:'instant'})")
    if SCREENSHOT_DIR is not None:
        SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
        entry_zone.screenshot(path=str(SCREENSHOT_DIR / f"{name.split('_')[2]}-series-entry-mobile.png"))
    click_control(first.locator(".performanceLoadValue"))
    direct = first.locator("input.performanceLoadDirect")
    direct.fill("17.5")
    direct.press("Enter")
    if "17.5" not in first.locator(".performanceLoadValue").inner_text():
        raise AssertionError(f"{name}: no se confirmó la edición decimal directa")
    first.locator("select.performanceLoadUnit").select_option("lb")
    if "lb" not in first.locator(".performanceLoadValue").inner_text():
        raise AssertionError(f"{name}: el selector kg/lb no actualizó la carga")
    unit_selector = first.locator("select.performanceLoadUnit")
    unit_selector.evaluate("element => element.scrollIntoView({block:'center',behavior:'instant'})")
    page.wait_for_timeout(80)
    unit_selector.focus()
    before_enter = page.evaluate("({scrollY, active: document.activeElement?.className})")
    unit_selector.press("Enter")
    after_enter = page.evaluate("({scrollY, active: document.activeElement?.className})")
    expected_progress = f"0/{first.locator('.seriesProgressSegment').count()}"
    if unit_selector.input_value() != "lb" or first.locator(".exerciseProgress").inner_text().strip() != expected_progress:
        raise AssertionError(f"{name}: Enter en kg/lb alteró la unidad o registró una serie")
    if abs(after_enter["scrollY"] - before_enter["scrollY"]) > 120:
        raise AssertionError(f"{name}: Enter en el selector kg/lb desplazó la página a otro ejercicio: {before_enter} -> {after_enter}")

    # Barra de progreso flotante: una sola tarjeta y una fila por ejercicio.
    click_control(page.locator("#summaryToggle"))
    if page.locator("#floatingSessionSummary").count() != 1 or page.locator(".summaryExercise").count() != exercise_count:
        raise AssertionError(f"{name}: resumen flotante duplicado o incompleto")
    if not page.locator(".sessionSummaryList").evaluate("element => element.scrollHeight >= element.clientHeight"):
        raise AssertionError(f"{name}: lista flotante no conserva desplazamiento táctil")
    summary_list = page.locator(".sessionSummaryList")
    summary_geometry = summary_list.evaluate("element => { const bounds=element.getBoundingClientRect(); const rows=[...element.querySelectorAll('.summaryExercise')].map(row=>{const rect=row.getBoundingClientRect();return {top:rect.top,bottom:rect.bottom}});return {viewport:[innerWidth,innerHeight],clientHeight:element.clientHeight,scrollHeight:element.scrollHeight,fullyVisibleRows:rows.filter(row=>row.top>=bounds.top-1&&row.bottom<=bounds.bottom+1).length,rows}; }")
    if summary_geometry["fullyVisibleRows"] != 3:
        raise AssertionError(f"{name}: el resumen móvil debe mostrar exactamente tres ejercicios completos (anterior/actual/siguiente): {summary_geometry}")
    target_summary_row = page.locator(".summaryExercise").last
    target_index = int(target_summary_row.get_attribute("data-exercise")) - 1
    click_control(target_summary_row)
    page.wait_for_function("index => window.gymratikFocusedExerciseIndex === index", arg=target_index, timeout=5_000)
    page.wait_for_function("index => document.querySelectorAll('.summaryExercise')[index]?.classList.contains('isCurrent')", arg=target_index, timeout=5_000)
    target_card = page.locator("article.card[data-exercise-index]").nth(target_index)
    page.wait_for_function("index => { const card=document.querySelectorAll('article.card[data-exercise-index]')[index]; if(!card)return false; const rect=card.getBoundingClientRect(); return rect.top>=-1&&rect.top<innerHeight*.7; }", arg=target_index, timeout=5_000)
    if "isCurrent" not in target_summary_row.get_attribute("class"):
        raise AssertionError(f"{name}: tocar una fila no mantiene enfocado ese ejercicio en la barra")

    # Calentamiento completo, con su mínimo de preparación de 16 s.
    warmup = page.locator("#warmupAction")
    click_control(warmup)
    background_timing["active"] = assert_background_timing_pauses(page, name)
    background_timing["hiddenCountdown"] = assert_timer_advances_while_hidden(page, name)
    page.wait_for_timeout(16_000)
    if warmup.get_attribute("data-phase") != "cardio":
        raise AssertionError(f"{name}: el calentamiento no terminó la preparación de 16 s")
    exercise_gif = assert_mascot(page, variant, "cardio")
    assert_animation_changes(page, page.locator("#summaryActivityMascot"))
    warmup = complete_cardio_minimum_with_elapsed_state(page, warmup, name)
    click_control(warmup)
    if warmup.get_attribute("data-phase") != "mobility":
        raise AssertionError(f"{name}: el botón no avanzó de cardio a movilidad")
    assert_mascot(page, variant, "mobility")
    assert_animation_changes(page, page.locator("#summaryActivityMascot"))
    click_control(warmup)
    if warmup.get_attribute("data-phase") != "done":
        raise AssertionError(f"{name}: el botón no finalizó el calentamiento")
    page.wait_for_function("document.querySelector('#summaryActivityStatus')?.dataset.activity === 'ready'", timeout=5_000)
    assert_mascot(page, variant, "ready")

    # Registra la aproximación por separado y comprueba que su estado sobrevive a una recarga.
    button = first.locator(".completeSetButton")
    select_valid_performance(first)
    click_control(button)
    page.wait_for_function("document.querySelector('#summaryActivityStatus')?.dataset.activity === 'preparing'")
    if "Preparación de aproximación" not in button.inner_text():
        raise AssertionError(f"{name}: el control no identifica la cuenta atrás de aproximación")
    page.wait_for_timeout(16_000)
    if page.locator("#summaryActivityStatus").get_attribute("data-activity") != "approximation":
        raise AssertionError(f"{name}: la aproximación no inicia tras los 16 s de preparación")
    page.wait_for_timeout(5_000)
    page.reload(wait_until="networkidle")
    page.wait_for_function("document.querySelector('#summaryActivityStatus')?.dataset.activity === 'approximation'")
    select_valid_performance(first)
    click_control(button)
    try:
        page.wait_for_function("document.querySelector('#summaryActivityStatus')?.dataset.activity === 'rest'", timeout=3_000)
    except Exception as error:
        diagnostic = page.evaluate("""async () => {
          const day=location.pathname.match(/Rutina_Dia_(\\d+)/)?.[1]||'1';
          const saved=await window.TrainingProgressStore.getRoutineState(`day${day}`)||{};
          const button=document.querySelector('article.card[data-exercise-index="0"] .completeSetButton');
          const tracker=button?.closest('.exerciseTracker');
          return {activity:document.querySelector('#summaryActivityStatus')?.dataset.activity,
            button:button?.textContent.trim(), reps:tracker?.querySelector('.performanceReps')?.dataset.selected,
            load:tracker?.querySelector('.performanceLoadValue')?.dataset.selected,
            dialog:document.querySelector('#performanceMissingDialog')?.innerText,
            timing:saved.__timing?.exercises?.['1'], warmup:saved.__warmupPerformance?.['1']};
        }""")
        raise AssertionError(f"{name}: completar aproximación no inició descanso; estado={diagnostic}, erroresJS={errors}") from error
    if page.locator("#summaryActivityStatus").get_attribute("data-activity") != "rest":
        raise AssertionError(f"{name}: completar aproximación no inició descanso")
    if first.locator(".exerciseProgress").inner_text().strip() != f"0/{first.locator('.seriesProgressSegment').count()}":
        raise AssertionError(f"{name}: aproximación sumada incorrectamente a series efectivas")
    # Mantener 5 s omite solo el descanso; siguen siendo obligatorios 16 s de preparación.
    dispatch_touch_hold(page, button, 5_150, virtual_clock=False)
    page.wait_for_function("document.querySelector('#summaryActivityStatus')?.dataset.activity === 'preparing'")
    page.wait_for_timeout(16_000)
    activity = page.locator("#summaryActivityStatus")
    if activity.get_attribute("data-activity") != "strength":
        raise AssertionError(f"{name}: la serie efectiva no aparece activa tras la preparación")
    if "isActive" not in page.locator("#summaryToggle").get_attribute("class"):
        raise AssertionError(f"{name}: se perdió el indicador de actividad del botón flotante tras recargar")
    if page.locator("#summaryToggle").get_attribute("aria-expanded") != "true":
        click_control(page.locator("#summaryToggle"))
    strength_asset = assert_mascot(page, variant, "strength")
    assert_animation_changes(page, page.locator("#summaryActivityMascot"))
    click_control(page.locator("#summaryToggle"))
    if page.locator("#summaryBody").is_visible() or not page.locator(".summaryMascotWrap").is_visible():
        raise AssertionError(f"{name}: la mascota activa desaparece al plegar el resumen")
    assert_summary_mascot_layout(page, name)
    folded_mascot = page.locator("#summaryActivityMascot").evaluate("element => ({animation:getComputedStyle(element).animationName,activityGif:element.classList.contains('hasActivityMotion'),src:element.getAttribute('src')})")
    if folded_mascot["animation"] != "none" or not folded_mascot["activityGif"] or not folded_mascot["src"].endswith(f"{variant}-activity-strength-50fps.webp"):
        raise AssertionError(f"{name}: la mascota no conserva la animación WebP de fuerza a 50 fps con el resumen plegado: {folded_mascot}")
    click_control(page.locator("#summaryToggle"))
    active_feedback = assert_activity_feedback(page, "strength")
    stable_fill = assert_series_segment_fill_stable(page, name)
    if "isActive" not in page.locator("#summaryToggle").get_attribute("class"):
        raise AssertionError(f"{name}: cabecera flotante no refleja actividad verde")
    capture_visual(page, f"day-{routine_id}-active-mobile.png")
    select_valid_performance(first)
    click_control(button)
    try:
        page.wait_for_function("document.querySelector('#summaryActivityStatus')?.dataset.activity === 'rest'", timeout=3_000)
    except Exception as error:
        diagnostic = button.evaluate("""async element => {
          const day=location.pathname.match(/Rutina_Dia_(\\d+)/)?.[1]||'1';
          const saved=await window.TrainingProgressStore.getRoutineState(`day${day}`)||{};
          const tracker=element.closest('.exerciseTracker');
          return {activity:document.querySelector('#summaryActivityStatus')?.dataset.activity,
            button:element.textContent.trim(), disabled:element.disabled,
            reps:tracker?.querySelector('.performanceReps')?.dataset.selected,
            repsValue:tracker?.querySelector('.performanceReps')?.value,
            load:tracker?.querySelector('.performanceLoadValue')?.dataset.selected,
            loadValue:tracker?.querySelector('.performanceLoadOutput')?.textContent,
            dialog:document.querySelector('#performanceMissingDialog')?.innerText,
            timing:saved.__timing?.exercises?.['1'], performance:saved.__performance?.['1']};
        }""")
        raise AssertionError(f"{name}: completar serie no inició descanso; estado={diagnostic}, erroresJS={errors}") from error
    first_set_pill = first.locator('.exerciseTimerChip[data-series-index="1"]')
    try:
        page.wait_for_function(
            "document.querySelector('article.card[data-exercise-index=\"1\"] .exerciseTimerChip[data-series-index=\"1\"]')?.dataset.setStatus === 'complete'",
            timeout=5_000,
        )
    except Exception as error:
        diagnostic = page.evaluate("""async () => {
          const saved=await window.TrainingProgressStore.getRoutineState('day1')||{};
          const card=document.querySelector('article.card[data-exercise-index="1"]');
          return {activity:document.querySelector('#summaryActivityStatus')?.dataset.activity,
            seriesKeys:card?.querySelector('.exerciseTracker')?.dataset.seriesKeys,
            display:card?.querySelector('.exerciseTiming')?.outerHTML,
            savedSeries:Object.fromEntries(Object.entries(saved).filter(([name])=>/^e\\d+s\\d+$/.test(name))),
            timing:saved.__timing?.exercises?.['1'], performance:saved.__performance?.['1'],
            chips:[...(card?.querySelectorAll('.exerciseTimerChip[data-series-index]')||[])].map(node=>({index:node.dataset.seriesIndex,status:node.dataset.setStatus,kind:node.dataset.kind,label:node.querySelector('.exerciseTimerLabel')?.textContent,value:node.querySelector('.exerciseTimerValue')?.textContent}))};
        }""")
        raise AssertionError(f"{name}: el chip no reflejó la serie completada: {diagnostic}, erroresJS={errors}") from error
    set_marker = first_set_pill.inner_text().strip()
    if not re.search(r"S1\s*[·\uFFFD]\s*\d+\s*r\s*[·\uFFFD]\s*[\d.]+\s*(?:kg|lb)", set_marker, re.IGNORECASE):
        raise AssertionError(f"{name}: el marcador de series no muestra repeticiones y carga junto al tiempo: {set_marker!r}")
    toast_feedback = assert_approval_toast(page, variant)
    rest_gif = assert_mascot(page, variant, "rest")
    rest_feedback = assert_activity_feedback(page, "rest")
    assert_animation_changes(page, page.locator("#summaryActivityMascot"))
    capture_visual(page, f"day-{routine_id}-rest-mobile.png")
    if "isResting" not in page.locator("#summaryToggle").get_attribute("class"):
        raise AssertionError(f"{name}: cabecera flotante no refleja descanso amarillo")
    progress = page.locator(".summaryExercise").first.evaluate("element => Number(element.style.getPropertyValue('--summary-progress'))")
    if progress <= 0:
        raise AssertionError(f"{name}: barra de progreso no avanzó al completar la serie")

    # La sesión intermedia debe sobrevivir a una recarga durante el descanso.
    page.reload(wait_until="networkidle")
    page.wait_for_function("document.querySelector('#summaryActivityStatus')?.dataset.activity === 'rest'")
    if not page.locator("#summaryToggle").evaluate("element => element.classList.contains('isResting')"):
        raise AssertionError(f"{name}: la recarga perdió el estado visual de descanso")
    if page.locator("#summaryToggle").get_attribute("aria-expanded") != "true":
        click_control(page.locator("#summaryToggle"))
    expected_rest_asset = f"{variant}-activity-rest-50fps.webp"
    if not page.locator("#summaryActivityMascot").get_attribute("src").endswith(expected_rest_asset):
        raise AssertionError(f"{name}: la recarga perdió la mascota de descanso")
    restored_progress = page.locator(".summaryExercise").first.evaluate("element => Number(element.style.getPropertyValue('--summary-progress'))")
    if restored_progress != progress:
        raise AssertionError(f"{name}: la recarga alteró el progreso de la serie ({progress} -> {restored_progress})")

    # Salir explícitamente a la portada no debe perder perfil, series, carga,
    # repeticiones ni el estado de descanso de la sesión en curso.
    page.locator(".routine-home-link").click()
    page.wait_for_url("**/index.html", timeout=10_000)
    try:
        page.wait_for_function(
            "!document.documentElement.classList.contains('gymratik-loading') && (!document.querySelector('#appSplash') || getComputedStyle(document.querySelector('#appSplash')).visibility === 'hidden')",
            timeout=60_000,
        )
    except Exception as error:
        diagnostic = page.evaluate("""() => ({url:location.href,readyState:document.readyState,htmlClass:document.documentElement.className,splashHidden:document.querySelector('#appSplash')?.getAttribute('aria-hidden'),title:document.querySelector('#splashTitle')?.textContent,detail:document.querySelector('#splashDetail')?.textContent,network:document.querySelector('#splashNetworkState')?.textContent,retryHidden:document.querySelector('#splashRetry')?.hidden,allowNetworkHidden:document.querySelector('#splashAllowNetwork')?.parentElement?.hidden,controlled:Boolean(navigator.serviceWorker?.controller),online:navigator.onLine})""")
        raise AssertionError(f"{name}: la portada no terminó de cargar al volver; diagnóstico={diagnostic}; erroresJS={errors}") from error
    page.wait_for_function("document.querySelector('#profileDisplayName')?.value === 'Perfil E2E'", timeout=10_000)
    if page.locator("#profileEditor").evaluate("element => element.open"):
        raise AssertionError(f"{name}: el formulario se volvió a abrir pese a que ya existe un perfil guardado")
    routine_id = f"day{routine_id}"
    page.wait_for_function("""async routineId => {
      const [dashboard, history] = await Promise.all([
        window.TrainingProgressStore.getDashboard(), window.TrainingProgressStore.getHistory(50)
      ]);
      const routine = dashboard.routines.find(item => item.routineId === routineId);
      return routine?.doneSeries >= 1 && history.some(item => item.routineId === routineId
        && item.status === 'active' && item.completedSeries >= 1);
    }""", arg=routine_id, timeout=10_000)
    home_snapshot = page.evaluate("""async routineId => {
      const [profile, dashboard, history] = await Promise.all([
        window.TrainingProgressStore.getProfile(), window.TrainingProgressStore.getDashboard(),
        window.TrainingProgressStore.getHistory(50)
      ]);
      return {
        profile: {displayName: profile.displayName, sex: profile.sex},
        profileFormOpen: document.querySelector('#profileEditor')?.open === true,
        routine: dashboard.routines.find(item => item.routineId === routineId),
        activeSession: history.find(item => item.routineId === routineId && item.status === 'active')
      };
    }""", routine_id)
    page.reload(wait_until="networkidle")
    page.wait_for_function(
        "!document.documentElement.classList.contains('gymratik-loading') && (!document.querySelector('#appSplash') || getComputedStyle(document.querySelector('#appSplash')).visibility === 'hidden')",
        timeout=60_000,
    )
    page.wait_for_function("document.querySelector('#profileDisplayName')?.value === 'Perfil E2E'", timeout=10_000)
    if page.locator("#profileSex").input_value() != sex:
        raise AssertionError(f"{name}: recargar la portada alteró el sexo/perfil almacenado")
    page.goto(f"http://127.0.0.1:{PORT}/#routines", wait_until="networkidle")
    page.wait_for_function("document.body.dataset.view === 'plan' && !document.querySelector('#routines')?.classList.contains('gk-away')", timeout=10_000)
    day_card = page.locator(f'a.routine-card[href$="{name}"]')
    if day_card.count() != 1:
        raise AssertionError(f"{name}: la portada ya no permite reabrir la misma rutina")
    day_card.click()
    page.wait_for_function("document.querySelector('#summaryActivityStatus')?.dataset.activity === 'rest'", timeout=15_000)
    resumed_card = page.locator("article.card[data-exercise-index]").first
    resumed_progress = resumed_card.locator(".exerciseProgress").inner_text().strip()
    resumed_marker = resumed_card.locator('.exerciseTimerChip[data-kind="set"]').first.inner_text().strip()
    if not re.fullmatch(r"1/\d+", resumed_progress):
        raise AssertionError(f"{name}: volver desde portada perdió el avance de la serie: {resumed_progress!r}")
    if not re.search(r"S1\s*[·\uFFFD]\s*\d+\s*r\s*[·\uFFFD]\s*[\d.]+\s*(?:kg|lb)", resumed_marker, re.IGNORECASE):
        raise AssertionError(f"{name}: volver desde portada perdió repeticiones/carga/tiempo: {resumed_marker!r}")
    page.reload(wait_until="networkidle")
    page.wait_for_function("document.querySelector('#summaryActivityStatus')?.dataset.activity === 'rest'", timeout=15_000)
    if not re.fullmatch(r"1/\d+", page.locator("article.card[data-exercise-index]").first.locator(".exerciseProgress").inner_text().strip()):
        raise AssertionError(f"{name}: recargar la sesión reabierta perdió el progreso actual")
    persistence_roundtrip = {
        "profileAndForm": "perfil preservado; formulario no reaparece",
        "homeReload": "portada recargada con perfil y progreso",
        "session": "portada → misma rutina → recarga; serie, carga, repeticiones y descanso preservados",
        "homeSnapshot": home_snapshot,
    }

    # La pose de descanso permanece; reduced-motion detiene solo la animación.
    page.emulate_media(reduced_motion="reduce")
    page.wait_for_function("getComputedStyle(document.querySelector('#summaryActivityMascot')).animationName === 'none'")
    still = assert_mascot(page, variant, "rest", reduced=True)
    if page.locator("#summaryActivityStatus .summaryActivityIndicator").evaluate("element => getComputedStyle(element).animationName") != "none":
        raise AssertionError(f"{name}: el pulso no respeta prefers-reduced-motion")

    # Gestos largos reales de puntero táctil: cancelar temprano y luego omitir el descanso.
    page.emulate_media(reduced_motion="no-preference")
    rest_button = first.locator(".completeSetButton")
    dispatch_touch_hold(page, rest_button, 4_000, virtual_clock=False)
    if activity.get_attribute("data-activity") != "rest" or "is-holding" in (rest_button.get_attribute("class") or ""):
        raise AssertionError(f"{name}: soltar antes de 5 s no canceló el gesto de descanso")
    # Margen de 150 ms sobre el umbral: el motor de reloj del navegador
    # puede entregar pointerup antes que el timeout al coincidir ambos en 5 s.
    dispatch_touch_hold(page, rest_button, 5_150, virtual_clock=False)
    if activity.get_attribute("data-activity") != "preparing":
        raise AssertionError(f"{name}: mantener 5 s no omitió el descanso e inició preparación")
    page.wait_for_timeout(16_000)
    if activity.get_attribute("data-activity") != "strength":
        raise AssertionError(f"{name}: la preparación de 16 s no inició la serie después del descanso omitido")
    assert_activity_feedback(page, "strength")

    if errors:
        raise AssertionError(f"{name}: errores JavaScript: {errors}")

    result = {
        "routine": name,
        "profileSex": sex or "empty",
        "variant": variant,
        "exercises": exercise_count,
        "exerciseNamesNearSeries": exercise_name_checks,
        "images": images,
        "resourceQuality": resource_quality,
        "cardioMascotAsset": exercise_gif,
        "strengthMascotAsset": strength_asset,
        "restGif": rest_gif,
        "batteryGifPauseResume": battery_motion,
        "backgroundTimer": background_timing,
        "machinePendingVisuals": machine_pending_visuals,
        "reducedMotionAsset": still,
        "startMascotAsset": start_asset,
        "activityVisuals": {"active": active_feedback, "rest": rest_feedback},
        "approvalToast": toast_feedback,
        "homeReturnPersistence": persistence_roundtrip,
        "stableActiveFillTransform": stable_fill,
        "skipGestures": {"rest": "cancelled <5 s; continued at 5 s", "exercise": "cancelled <10 s; skip+undo at 10 s"},
        "progress": progress,
    }
    context.close()
    result["weeklyProgressReset"] = weekly_reset
    result["centralProgressRestore"] = central_restore
    return result


def validate_weekly_progress_rollover(page, name: str) -> dict[str, bool]:
    """Comprueba guardado diario en IndexedDB, caducidad por fecha y reinicio selectivo."""
    routine_id = re.search(r"Rutina_Dia_(\d+)_", name).group(1)
    storage_key = f"fitlovers-day{routine_id}-series-v1"
    page.evaluate("() => window.TrainingProgressStore.clearAll()")

    # Un snapshot heredado de otra fecha migra completo a IndexedDB y queda
    # archivado, pero no aparece como sesión reanudable.
    page.evaluate("storageKey => { const yesterday = new Date(); yesterday.setDate(yesterday.getDate() - 1); yesterday.setHours(12,0,0,0); localStorage.setItem(storageKey, JSON.stringify({e1s1:true,__timing:{sessionStartedAt:yesterday.getTime(),sessionEndedAt:0,warmup:{phase:'done'}}})); }", storage_key)
    prior_date = page.evaluate("async routineId => { const state = await window.TrainingProgressStore.getRoutineState(routineId); const backup = await window.TrainingProgressStore.exportData(); const session = (await window.TrainingProgressStore.getHistory(20)).find(item => item.routineId === routineId); const archived = backup.data.archives.find(item => item.routineId === routineId); return { state, legacyKey:localStorage.getItem(`fitlovers-${routineId}-series-v1`), sessionStatus:session?.status, archivedSeries:archived?.snapshot?.e1s1 === true }; }", f"day{routine_id}")
    if prior_date != {"state": None, "legacyKey": None, "sessionStatus": "expired", "archivedSeries": True}:
        raise AssertionError(f"{name}: la sesión heredada de otra fecha debe conservarse como archivada y no reanudable: {prior_date!r}")
    page.evaluate("() => window.TrainingProgressStore.clearAll()")

    # Captura una sesión de hoy directamente en IndexedDB. La recarga debe
    # restaurar la instantánea completa sin reconstruirla en localStorage.
    same_day = page.evaluate("async routineId => { const trackers=[...document.querySelectorAll('.exerciseTracker[data-series-keys]')]; const keys=trackers.flatMap(item=>item.dataset.seriesKeys.trim().split(/\\s+/).filter(Boolean)); const now=Date.now(); const selected=keys.slice(0,2); const state={__timing:{sessionStartedAt:now-60000,sessionEndedAt:0,warmup:{phase:'done'},exercises:{'1':{startedAt:now-45000,seriesStartedAt:now-20000,seriesTimes:[20000]}}},__performance:{'1':{}}}; selected.forEach((key,index)=>{state[key]=true;state.__performance['1'][key]={title:document.querySelector('article.card[data-exercise-index=\"1\"] .exTitle')?.textContent.trim()||'Ejercicio',reps:10+index,load:40+index,loadUnit:'kg',durationMs:20000+index,updatedAt:now-20000+index};}); const result=await window.TrainingProgressStore.capture({routineId,state,totalExercises:trackers.length,totalSeries:keys.length}); return {source:result.source,keys:selected,totalSeries:keys.length,snapshot:result.record.snapshot,storageKey:`fitlovers-${routineId}-series-v1`}; }", f"day{routine_id}")
    if same_day["source"] != "indexeddb" or not same_day["keys"]:
        raise AssertionError(f"{name}: no se guardó la sesión actual en IndexedDB: {same_day!r}")
    page.reload(wait_until="domcontentloaded")
    page.wait_for_function("expected => { const values=[...document.querySelectorAll('.exerciseProgress')].map(node => Number(node.textContent.split('/')[0])||0); return values.length === 7 && values.reduce((sum,value)=>sum+value,0) === expected; }", arg=len(same_day["keys"]))
    restored = page.evaluate("async ({routineId,storageKey}) => { const state=await window.TrainingProgressStore.getRoutineState(routineId); const backup=await window.TrainingProgressStore.exportData(); const record=backup.data.progress.find(item=>item.routineId===routineId); return {state,legacyKey:localStorage.getItem(storageKey),storedSnapshot:record?.snapshot,progress:[...document.querySelectorAll('.exerciseProgress')].map(node=>node.textContent.trim())}; }", {"routineId": f"day{routine_id}", "storageKey": same_day["storageKey"]})
    restored_count = sum(1 for key in same_day["keys"] if restored["state"].get(key) is True)
    stored_snapshot = restored["storedSnapshot"] or {}
    stored_performance = stored_snapshot.get("__performance", {}).get("1", {})
    captured_performance = same_day["snapshot"].get("__performance", {}).get("1", {})
    stored_timing = stored_snapshot.get("__timing", {})
    captured_timing = same_day["snapshot"].get("__timing", {})
    if (restored_count != len(same_day["keys"])
        or restored["legacyKey"] is not None
        or any(stored_snapshot.get(key) is not True for key in same_day["keys"])
        or stored_performance != captured_performance
        or stored_timing.get("sessionStartedAt") != captured_timing.get("sessionStartedAt")
        or stored_timing.get("exercises", {}).get("1", {}).get("seriesTimes") != captured_timing.get("exercises", {}).get("1", {}).get("seriesTimes")):
        raise AssertionError(f"{name}: la recarga no restauró la instantánea íntegra desde IndexedDB: {restored!r}")

    # Simula que el calendario local avanzó, preservando el snapshot en la BD.
    expired = page.evaluate("async routineId => { const db=await new Promise((resolve,reject)=>{const request=indexedDB.open('entrenamiento-progress');request.onsuccess=()=>resolve(request.result);request.onerror=()=>reject(request.error);}); const yesterday=new Date();yesterday.setDate(yesterday.getDate()-1);yesterday.setHours(12,0,0,0); await new Promise((resolve,reject)=>{const tx=db.transaction(['routineProgress'],'readwrite');const store=tx.objectStore('routineProgress');const request=store.get(routineId);request.onsuccess=()=>{const record=request.result;record.sessionStartedAt=yesterday.getTime();record.snapshot.__timing.sessionStartedAt=yesterday.getTime();store.put(record);};tx.oncomplete=resolve;tx.onerror=()=>reject(tx.error);}); const state=await window.TrainingProgressStore.getRoutineState(routineId);const backup=await window.TrainingProgressStore.exportData();const record=backup.data.progress.find(item=>item.routineId===routineId);const session=(await window.TrainingProgressStore.getHistory(20)).find(item=>item.routineId===routineId);return {state,storedSeries:record?.snapshot?.e1s1===true,sessionStatus:session?.status}; }", f"day{routine_id}")
    if expired != {"state": None, "storedSeries": True, "sessionStatus": "expired"}:
        raise AssertionError(f"{name}: al cambiar la fecha se debe conservar el avance, marcado como no reanudable: {expired!r}")

    # Conserva la cobertura del reinicio: cancelar no muta datos y confirmar
    # elimina solo la rutina elegida, su sesión y su archivo.
    page.evaluate("() => window.TrainingProgressStore.clearAll()")
    page.evaluate("async ({routineId,otherId}) => { const now=Date.now(); await window.TrainingProgressStore.saveProfile({displayName:'Perfil E2E'}); await window.TrainingProgressStore.capture({routineId,totalExercises:7,totalSeries:23,state:{e1s1:true,__timing:{sessionStartedAt:now-30000,warmup:{phase:'done'}}}}); await window.TrainingProgressStore.capture({routineId:otherId,totalExercises:7,totalSeries:23,state:{e2s1:true,__timing:{sessionStartedAt:now-20000,warmup:{phase:'done'}}}}); }", {"routineId": f"day{routine_id}", "otherId": "day2" if routine_id != "2" else "day1"})
    page.reload(wait_until="networkidle")
    page.wait_for_function("!document.documentElement.classList.contains('gymratik-loading') && (!document.querySelector('#appSplash') || getComputedStyle(document.querySelector('#appSplash')).visibility === 'hidden')", timeout=60_000)
    summary = page.locator("#summaryToggle")
    if summary.get_attribute("aria-expanded") != "true":
        click_control(summary)
    reset = page.locator("#resetSession")
    if reset.count() != 1 or reset.locator("xpath=ancestor::*[@id='summaryBody']").count():
        raise AssertionError(f"{name}: Reiniciar día debe ser único y estar fuera del resumen flotante")
    if summary.get_attribute("aria-expanded") == "true":
        click_control(summary)
    page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
    page.wait_for_timeout(80)
    if not reset.is_visible() or "reiniciar día" not in reset.inner_text().lower():
        raise AssertionError(f"{name}: el botón Reiniciar día no está visible al final de la rutina")
    reset_geometry = reset.evaluate("element => { const button=element.getBoundingClientRect(); const overlay=document.querySelector('#floatingSessionSummary')?.getBoundingClientRect(); return {button:{top:button.top,bottom:button.bottom},overlay:overlay?{top:overlay.top,bottom:overlay.bottom}:null}; }")
    if reset_geometry["button"]["top"] < 0 or reset_geometry["button"]["bottom"] > page.viewport_size["height"] or reset_geometry["overlay"] and reset_geometry["button"]["bottom"] > reset_geometry["overlay"]["top"]:
        raise AssertionError(f"{name}: la barra fija tapa el botón Reiniciar día al final de la página: {reset_geometry!r}")

    # A rejected reset is a no-op; confirmation archives this routine's full
    # snapshot and partial session while removing only its resumable state.
    other_routine_id = "2" if routine_id != "2" else "1"
    before_reset = page.evaluate("async () => {const backup=await window.TrainingProgressStore.exportData();return {data:backup.data,profile:await window.TrainingProgressStore.getProfile()};}")
    page.once("dialog", lambda dialog: dialog.dismiss())
    click_control(reset)
    after_cancel = page.evaluate("async () => {const backup=await window.TrainingProgressStore.exportData();return {data:backup.data,profile:await window.TrainingProgressStore.getProfile()};}")
    if before_reset != after_cancel:
        raise AssertionError(f"{name}: cancelar Reiniciar día modificó datos: antes={before_reset!r}; después={after_cancel!r}")

    page.once("dialog", lambda dialog: dialog.accept())
    click_control(reset)
    page.wait_for_function("async ({routineId,otherId}) => { const data=(await window.TrainingProgressStore.exportData()).data; return !data.progress.some(record=>record.routineId===routineId)&&data.progress.some(record=>record.routineId===otherId); }", arg={"routineId": f"day{routine_id}", "otherId": f"day{other_routine_id}"})
    after_confirm = page.evaluate("async () => {const backup=await window.TrainingProgressStore.exportData();return {data:backup.data,profile:await window.TrainingProgressStore.getProfile()};}")
    other_progress = next((record for record in after_confirm["data"]["progress"] if record["routineId"] == f"day{other_routine_id}"), None)
    expected_other = next((record for record in before_reset["data"]["progress"] if record["routineId"] == f"day{other_routine_id}"), None)
    archived = next((item for item in after_confirm["data"]["archives"] if item["routineId"] == f"day{routine_id}" and item["sourceKey"] == "user-reset"), None)
    partial_session = next((item for item in after_confirm["data"]["sessions"] if item["routineId"] == f"day{routine_id}"), None)
    if (other_progress != expected_other or after_confirm["profile"] != before_reset["profile"]
        or archived is None or archived.get("snapshot", {}).get("e1s1") is not True
        or archived.get("snapshot", {}).get("__timing", {}).get("sessionEndReason") != "partial"
        or partial_session is None or partial_session.get("completionKind") != "partial"
        or partial_session.get("status") == "active"):
        raise AssertionError(f"{name}: Reiniciar día no conservó el snapshot cerrado como parcial o alteró otra rutina: antes={before_reset!r}; después={after_confirm!r}")
    page.reload(wait_until="networkidle")
    page.wait_for_function("() => [...document.querySelectorAll('.exerciseProgress')].length > 0 && [...document.querySelectorAll('.exerciseProgress')].every(node => /^0\\//.test(node.textContent.trim()))")
    if page.locator("#summaryToggle").get_attribute("aria-expanded") == "true":
        click_control(page.locator("#summaryToggle"))
    return {"legacyPriorDateArchivedAndNotResumable": True, "sameDaySessionReloadedFromIndexedDB": True, "newDateExpiresButPreservesSnapshot": True, "cancelledResetIsNoOp": True, "confirmedResetArchivesSnapshotAndClosesPartialSession": True, "resetPreservesProfileAndOtherRoutine": True, "resetButtonVisibleAtRoutineEnd": True, "resetButtonNotCoveredByFloatingSummary": True}


def validate_central_progress_restore(browser, name: str) -> dict[str, object]:
    """Restore complete routine state from IndexedDB after a browser-context reload."""
    routine_number = re.search(r"Rutina_Dia_(\d+)_", name).group(1)
    routine_id = f"day{routine_number}"
    storage_key = f"fitlovers-{routine_id}-series-v1"
    context = browser.new_context(viewport={"width": 412, "height": 915}, is_mobile=True, has_touch=True)
    context.add_init_script("sessionStorage.setItem('gymratik-install-confirmed-v1','true');window.__progressUpdateEvents=0;window.addEventListener('training-progress-updated',()=>window.__progressUpdateEvents++)")
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(f"http://127.0.0.1:{PORT}/data/rutinas_autocontenidas/canonicas/{quote(name)}", wait_until="domcontentloaded")
        page.wait_for_function("() => window.TrainingProgressStore?.capture && document.querySelectorAll('.exerciseTracker[data-series-keys]').length === 7")
        page.wait_for_function("() => window.__progressUpdateEvents > 0 && !document.querySelector('article.card[data-exercise-index]')?.inert")
        seeded = page.evaluate("""async ({routineId, storageKey}) => {
          const trackers = [...document.querySelectorAll('.exerciseTracker[data-series-keys]')];
          const keys = trackers.flatMap(tracker => tracker.dataset.seriesKeys.trim().split(/\\s+/).filter(Boolean));
          const selected = keys.slice(0, 15);
          const startedAt = Date.now() - 60000;
          const state = { __timing: { sessionStartedAt: startedAt, sessionEndedAt: 0, warmup: { phase: 'done' } }, __performance: {} };
          selected.forEach(key => {
            state[key] = true;
            const match = key.match(/^e(\\d+)s(\\d+)$/);
            const exerciseId = match[1];
            state.__performance[exerciseId] ||= {};
            state.__performance[exerciseId][key] = {
              title: trackers[Number(exerciseId) - 1].closest('article')?.querySelector('.exTitle')?.textContent.trim() || `Ejercicio ${exerciseId}`,
              reps: 10, load: 40, loadUnit: 'kg', durationMs: 20000, updatedAt: startedAt + 20000
            };
          });
          const captured = await window.TrainingProgressStore.capture({routineId, state, totalExercises: trackers.length, totalSeries: keys.length});
          const central = await window.TrainingProgressStore.getRoutineState(routineId);
          localStorage.removeItem(storageKey);
          return { expectedSeries: selected.length, totalSeries: keys.length, captureSource: captured.source, centralSeries: Object.keys(central || {}).filter(key => /^e\\d+s\\d+$/.test(key) && central[key] === true).length };
        }""", {"routineId": routine_id, "storageKey": storage_key})
        if seeded["centralSeries"] != seeded["expectedSeries"]:
            raise AssertionError(f"{name}: la preparación de la prueba no persistió las series en el almacén central: {seeded}")
        page.reload(wait_until="domcontentloaded")
        try:
            page.wait_for_function("expected => { const values=[...document.querySelectorAll('.exerciseProgress')].map(node => Number(node.textContent.split('/')[0])||0); return values.length === 7 && values.reduce((sum,value)=>sum+value,0) === expected; }", arg=seeded["expectedSeries"], timeout=10000)
        except Exception as error:
            diagnostic = page.evaluate("async ({routineId, storageKey}) => ({headline:document.querySelector('#summaryHeadline')?.textContent, local:localStorage.getItem(storageKey), central:await window.TrainingProgressStore?.getRoutineState(routineId), progress:[...document.querySelectorAll('.exerciseProgress')].map(node=>node.textContent.trim())})", {"routineId": routine_id, "storageKey": storage_key})
            raise AssertionError(f"{name}: no se restauró el progreso central después de borrar la copia local; datos={diagnostic}; erroresJS={errors}") from error
        restored = page.evaluate("async ({routineId,storageKey}) => ({headline:document.querySelector('#summaryHeadline')?.textContent, sets:document.querySelector('#summarySets')?.textContent, local:localStorage.getItem(storageKey), central:await window.TrainingProgressStore.getRoutineState(routineId), progress:[...document.querySelectorAll('.exerciseProgress')].map(node=>node.textContent.trim())})", {"routineId": routine_id, "storageKey": storage_key})
        central_series = sum(1 for key, value in restored["central"].items() if re.fullmatch(r"e\d+s\d+", key) and value is True)
        if not re.search(rf"\b{seeded['expectedSeries']}/{seeded['totalSeries']} series\b", restored["headline"] or ""):
            raise AssertionError(f"{name}: la barra global no refleja las series restauradas: {restored}")
        if central_series != seeded["expectedSeries"] or restored["local"] is not None:
            raise AssertionError(f"{name}: el estado debe restaurarse desde IndexedDB sin snapshot operativo en localStorage: {restored}")
        if errors:
            raise AssertionError(f"{name}: errores JavaScript durante la restauración central: {errors}")
        return {"routine": routine_id, "seriesRestored": central_series, "seriesPlanned": seeded["totalSeries"], "source": "indexeddb", "errorFree": True}
    finally:
        context.close()


def validate_keyboard_focus_and_finite_feedback(browser, name: str, sex: str) -> dict:
    """Verifica foco, bloqueo reversible y movimiento finito con teclado móvil."""
    context = browser.new_context(
        viewport={"width": 390, "height": 844},
        device_scale_factor=2,
        is_mobile=True,
        has_touch=True,
    )
    context.add_init_script("sessionStorage.setItem('gymratik-install-confirmed-v1', 'true')")
    page = context.new_page()
    try:
        page.goto(f"http://127.0.0.1:{PORT}/data/rutinas_autocontenidas/canonicas/{quote(name)}", wait_until="domcontentloaded")
        page.wait_for_function("() => [...document.querySelectorAll('link[rel=stylesheet]')].every(link => link.sheet)")
        if sex:
            page.evaluate("sex => window.TrainingProgressStore.saveProfile({sex})", sex)
        summary = page.locator("#summaryToggle")
        if summary.get_attribute("aria-expanded") != "false":
            click_control(summary)
        if not page.locator("#summaryBody").evaluate("element => element.hidden"):
            raise AssertionError(f"{name}: el resumen debe iniciar plegado para verificar el foco persistente")

        motion_states = page.evaluate("""() => {
          const toggle = document.querySelector('#summaryToggle');
          const original = toggle.getAttribute('data-activity');
          const states = ['start','ready','rest','preparing','approximation','strength','cardio','mobility','complete'];
          const result = Object.fromEntries(states.map(state => {
            toggle.setAttribute('data-activity', state);
            const style = getComputedStyle(toggle, '::after');
            return [state, {name:style.animationName, duration:style.animationDuration, iterations:style.animationIterationCount}];
          }));
          if (original === null) toggle.removeAttribute('data-activity'); else toggle.setAttribute('data-activity', original);
          return result;
        }""")
        for state, motion in motion_states.items():
            if motion["name"] == "none" or motion["iterations"] != "1" or motion["duration"] != "0.65s":
                raise AssertionError(f"{name}: el estado {state} debe usar un pulso finito de 650 ms: {motion}")

        card = page.locator('article.card[data-exercise-index="1"]')
        technique_summary = card.locator(".techAccordion summary")
        machine_button = card.locator(".machinePendingToggle")
        control_locator = card.locator("button,input,select,textarea,a,summary,[tabindex]")
        original_control_handles = [control_locator.nth(index).element_handle() for index in range(control_locator.count())]
        original_controls = [handle.evaluate("""control => ({disabled:'disabled' in control ? control.disabled : null,
            tabindex:control.getAttribute('tabindex'), ariaDisabled:control.getAttribute('aria-disabled')})""")
            for handle in original_control_handles]
        if not original_controls or not technique_summary.is_visible() or card.locator(".techAccordion").get_attribute("open") is not None:
            raise AssertionError(f"{name}: no se pudo capturar el control de técnica inicialmente cerrado")

        technique_summary.focus()
        shift_tab_steps = 0
        while shift_tab_steps < 12 and not machine_button.evaluate("element => document.activeElement === element"):
            page.keyboard.press("Shift+Tab")
            shift_tab_steps += 1
            if not card.evaluate("element => element.contains(document.activeElement)"):
                raise AssertionError(f"{name}: la navegación inversa salió del ejercicio antes de llegar a máquina ocupada")
        if not machine_button.evaluate("element => document.activeElement === element"):
            raise AssertionError(f"{name}: el control de máquina ocupada no se alcanza con Shift+Tab")
        focus_state = card.evaluate("""element => {
          const badge = document.querySelector('.summaryFocusBadge');
          const toggle = document.querySelector('#summaryToggle');
          const current = document.querySelector('.summaryExercise[data-exercise="1"]');
          const style = getComputedStyle(toggle);
          return {focused:element.classList.contains('is-exercise-focused'),
            badgeVisible:!!badge && getComputedStyle(badge).display !== 'none' && badge.getClientRects().length > 0,
            badgeText:badge?.textContent?.trim(), currentExercise:current?.classList.contains('isCurrent'),
            cardFocusRing:getComputedStyle(element).boxShadow !== 'none',
            summaryExpanded:toggle.getAttribute('aria-expanded'), animation:style.animationName,
            duration:style.animationDuration, iterations:style.animationIterationCount};
        }""")
        if (not focus_state["focused"] or not focus_state["badgeVisible"] or not focus_state["currentExercise"]
            or not focus_state["cardFocusRing"] or focus_state["summaryExpanded"] != "false"):
            raise AssertionError(f"{name}: el foco del ejercicio no es visible con el resumen plegado: {focus_state}")
        if focus_state["animation"] != "exerciseBarPulse" or focus_state["iterations"] != "1" or focus_state["duration"] != "0.55s":
            raise AssertionError(f"{name}: el indicador de foco debe ser una microanimación finita: {focus_state}")

        page.keyboard.press("Space")
        page.wait_for_function(
            "element => element.getAttribute('aria-pressed') === 'true' && element.closest('article')?.dataset.machineOccupied === 'true'",
            arg=machine_button.element_handle(),
        )
        locked_state = card.evaluate("""element => {
          const machine = element.querySelector('.machinePendingToggle');
          const controls = [...element.querySelectorAll('button,input,select,textarea,a,summary,[tabindex]')].filter(control => control !== machine);
          return {machinePressed:machine.getAttribute('aria-pressed'), machineLabel:machine.getAttribute('aria-label'),
            controls:controls.length, allInert:controls.length > 0 && controls.every(control =>
              control.getAttribute('aria-disabled') === 'true' &&
              (('disabled' in control && control.disabled) || control.getAttribute('tabindex') === '-1')),
            summaryTabindex:element.querySelector('.techAccordion summary')?.getAttribute('tabindex'),
            summaryAriaDisabled:element.querySelector('.techAccordion summary')?.getAttribute('aria-disabled')};
        }""")
        if locked_state["machinePressed"] != "true" or not locked_state["allInert"] or locked_state["summaryTabindex"] != "-1":
            raise AssertionError(f"{name}: los controles bloqueados por máquina ocupada siguen interactivos: {locked_state}")
        if locked_state["machineLabel"] != "Desactivar máquina ocupada para este ejercicio":
            raise AssertionError(f"{name}: el botón ocupado no explica cómo liberar el control: {locked_state}")
        machine_motion = machine_button.evaluate("element => {const style=getComputedStyle(element);return {name:style.animationName,duration:style.animationDuration,iterations:style.animationIterationCount};}")
        if machine_motion != {"name":"machineWaitingPulse","duration":"0.65s","iterations":"1"}:
            raise AssertionError(f"{name}: el estado ocupado debe usar un pulso finito de 650 ms: {machine_motion}")

        page.emulate_media(reduced_motion="reduce")
        reduced_motion = page.evaluate("""() => ({focus:getComputedStyle(document.querySelector('#summaryToggle')).animationName,
          status:getComputedStyle(document.querySelector('#summaryToggle'),'::after').animationName,
          occupied:getComputedStyle(document.querySelector('.machinePendingToggle')).animationName})""")
        if any(value != "none" for value in reduced_motion.values()):
            raise AssertionError(f"{name}: movimiento reducido no apagó las microanimaciones de estado: {reduced_motion}")
        page.evaluate("document.documentElement.dataset.powerMode = 'lite'")
        lite_motion = page.evaluate("""() => ({focus:getComputedStyle(document.querySelector('#summaryToggle')).animationName,
          status:getComputedStyle(document.querySelector('#summaryToggle'),'::after').animationName,
          occupied:getComputedStyle(document.querySelector('.machinePendingToggle')).animationName})""")
        if any(value != "none" for value in lite_motion.values()):
            raise AssertionError(f"{name}: Lite no apagó las microanimaciones de estado: {lite_motion}")
        page.evaluate("document.documentElement.dataset.powerMode = 'full'")
        page.emulate_media(reduced_motion="no-preference")

        technique_summary.evaluate("element => element.click()")
        if card.locator(".techAccordion").get_attribute("open") is not None:
            raise AssertionError(f"{name}: el control de técnica se activó mientras la máquina estaba ocupada")

        page.keyboard.press("Space")
        page.wait_for_function(
            "element => element.getAttribute('aria-pressed') === 'false' && element.closest('article')?.dataset.machineOccupied === 'false'",
            arg=machine_button.element_handle(),
        )
        restored_controls = 0
        differences = []
        for index, (handle, before) in enumerate(zip(original_control_handles, original_controls)):
            if not handle.evaluate("control => control.isConnected"):
                continue
            after = handle.evaluate("""control => ({disabled:'disabled' in control ? control.disabled : null,
              tabindex:control.getAttribute('tabindex'), ariaDisabled:control.getAttribute('aria-disabled')})""")
            restored_controls += 1
            if after != before:
                differences.append((index, before, after))
        if differences or technique_summary.get_attribute("tabindex") is not None or technique_summary.get_attribute("aria-disabled") is not None:
            raise AssertionError(f"{name}: liberar la máquina no restauró controles aún presentes; diferencias={differences[:4]}")
        tab_steps = 0
        while tab_steps < 12 and not technique_summary.evaluate("element => document.activeElement === element"):
            page.keyboard.press("Tab")
            tab_steps += 1
            if not card.evaluate("element => element.contains(document.activeElement)"):
                raise AssertionError(f"{name}: la navegación restaurada salió del ejercicio antes del control de técnica")
        if not technique_summary.evaluate("element => document.activeElement === element"):
            raise AssertionError(f"{name}: al liberar la máquina no se restaura la navegación por teclado al control de técnica")
        return {"routine":name,"collapsedSummaryFocus":focus_state,"activityStates":len(motion_states),
            "occupiedControlsLocked":locked_state["controls"],"controlsRestored":restored_controls,
            "machineMotion":machine_motion,"reducedMotion":reduced_motion,"liteMotion":lite_motion,
            "keyboardStepsToMachine":shift_tab_steps,"keyboardStepsAfterUnlock":tab_steps}
    finally:
        context.close()


def validate_machine_pending_layer(browser, name: str, sex: str) -> dict:
    """Verifica el botón ocupado y la mascota sin depender del flujo de calentamiento."""
    context = browser.new_context(
        viewport={"width": 412, "height": 915},
        device_scale_factor=2,
        is_mobile=True,
        has_touch=True,
    )
    context.add_init_script("sessionStorage.setItem('gymratik-install-confirmed-v1', 'true')")
    page = context.new_page()
    try:
        page.goto(f"http://127.0.0.1:{PORT}/data/rutinas_autocontenidas/canonicas/{quote(name)}", wait_until="domcontentloaded")
        page.wait_for_function("() => [...document.querySelectorAll('link[rel=stylesheet]')].every(link => link.sheet)")
        if sex:
            page.evaluate("sex => window.TrainingProgressStore.saveProfile({sex})", sex)
        if page.locator("#summaryToggle").get_attribute("aria-expanded") == "true":
            click_control(page.locator("#summaryToggle"))
        mascot_layouts = []
        for width, height in RESPONSIVE_VIEWPORTS:
            page.set_viewport_size({"width": width, "height": height})
            mascot_layouts.append({"viewport": [width, height], **assert_summary_mascot_layout(page, name)})
        page.set_viewport_size({"width": 412, "height": 915})
        assert_animation_changes(page, page.locator("#summaryActivityMascot"))

        card = page.locator("article.card[data-exercise-index]").first
        button = card.locator(".machinePendingToggle")
        button.scroll_into_view_if_needed()
        if button.get_attribute("aria-pressed") != "false":
            raise AssertionError(f"{name}: el primer ejercicio no inicia con máquina disponible")
        click_control(button)
        page.wait_for_function("element => element.closest('article.card')?.dataset.machineOccupied === 'true'", arg=button.element_handle())
        layer_state = card.evaluate("""element => {
          const tracker=element.querySelector('.exerciseTracker');
          const button=element.querySelector('.machinePendingToggle');
          const style=getComputedStyle(button), trackerStyle=getComputedStyle(tracker);
          const rect=button.getBoundingClientRect();
          const hit=document.elementFromPoint(rect.left+rect.width/2,rect.top+rect.height/2);
          return {
            trackerZ:Number(trackerStyle.zIndex),overlayZ:Number(getComputedStyle(element,'::after').zIndex),
            buttonZ:Number(style.zIndex),filter:style.filter,opacity:Number(style.opacity),pointerEvents:style.pointerEvents,
            animation:style.animationName,duration:style.animationDuration,iterations:style.animationIterationCount,hitTargetIsButton:hit===button||button.contains(hit)
          };
        }""")
        if layer_state["trackerZ"] <= layer_state["overlayZ"] or layer_state["buttonZ"] < 12:
            raise AssertionError(f"{name}: el botón ocupado queda debajo del velo ámbar: {layer_state}")
        if layer_state["filter"] != "none" or layer_state["opacity"] < .99 or layer_state["pointerEvents"] != "auto" or not layer_state["hitTargetIsButton"]:
            raise AssertionError(f"{name}: el botón ocupado no es totalmente visible e interactivo: {layer_state}")
        if layer_state["animation"] != "machineWaitingPulse" or layer_state["duration"] != "0.65s" or layer_state["iterations"] != "1":
            raise AssertionError(f"{name}: el botón ocupado perdió su pulso finito uniforme: {layer_state}")
        return {"routine":name,"mascot":{"widthPx":page.locator('#summaryActivityMascot').evaluate("element => getComputedStyle(element).width"),"animation":page.locator('#summaryActivityMascot').evaluate("element => getComputedStyle(element).animationName"),"responsiveLayouts":mascot_layouts},"occupiedButton":layer_state}
    finally:
        context.close()


def validate_approximation_moves_to_first_available(browser, name: str, sex: str) -> None:
    """La aproximación pertenece al primer ejercicio libre, no al índice 1 fijo."""
    context = browser.new_context(
        viewport={"width": 412, "height": 915},
        device_scale_factor=2,
        is_mobile=True,
        has_touch=True,
    )
    context.add_init_script("sessionStorage.setItem('gymratik-install-confirmed-v1', 'true')")
    page = context.new_page()
    try:
        page.goto(f"http://127.0.0.1:{PORT}/data/rutinas_autocontenidas/canonicas/{quote(name)}", wait_until="domcontentloaded")
        page.wait_for_function("() => [...document.querySelectorAll('link[rel=stylesheet]')].every(link => link.sheet)")
        cards = page.locator("article.card[data-exercise-index]")
        if cards.count() < 2:
            raise AssertionError(f"{name}: se requieren al menos dos ejercicios para probar el cambio de aproximación")
        install_test_clock(page)
        if sex:
            page.evaluate("sex => window.TrainingProgressStore.saveProfile({sex})", sex)

        first, second = cards.nth(0), cards.nth(1)
        warmup = page.locator("#warmupAction")
        click_control(warmup)
        advance_test_clock(page, 16_000)
        complete_cardio_minimum(page, warmup, name)
        if warmup.get_attribute("data-phase") != "done":
            raise AssertionError(f"{name}: no se completó la preparación general de la regresión")
        advance_test_clock(page, 2_600)

        pending = first.locator(".machinePendingToggle")
        if pending.get_attribute("aria-pressed") != "false":
            raise AssertionError(f"{name}: el primer ejercicio no inicia disponible")
        pending.evaluate("button => button.scrollIntoView({block:'center',behavior:'instant'})")
        click_control(pending)
        page.wait_for_function(
            "button => button.closest('article.card')?.dataset.machineOccupied === 'true'",
            arg=pending.element_handle(),
        )
        pending.scroll_into_view_if_needed()
        layer_state = first.evaluate("""card => {
          const tracker = card.querySelector('.exerciseTracker');
          const toggle = card.querySelector('.machinePendingToggle');
          const style = getComputedStyle(toggle);
          const rect = toggle.getBoundingClientRect();
          const hit = document.elementFromPoint(rect.left + rect.width / 2, rect.top + rect.height / 2);
          return {
            trackerZ: Number(getComputedStyle(tracker).zIndex),
            overlayZ: Number(getComputedStyle(card, '::after').zIndex),
            toggleFilter: style.filter,
            toggleOpacity: Number(style.opacity),
            animation: style.animationName,
            duration: style.animationDuration,
            iterations: style.animationIterationCount,
            toggleZ: Number(style.zIndex),
            hitTargetIsToggle: hit === toggle || toggle.contains(hit),
            hitTarget: hit ? {tag: hit.tagName, id: hit.id, className: String(hit.className), text: (hit.textContent || '').trim().slice(0, 80)} : null,
            buttonRect: {left: rect.left, top: rect.top, right: rect.right, bottom: rect.bottom},
          };
        }""")
        if layer_state["trackerZ"] <= layer_state["overlayZ"]:
            raise AssertionError(f"{name}: el selector de máquina pendiente queda debajo del velo ámbar: {layer_state}")
        if layer_state["toggleFilter"] != "none" or layer_state["toggleOpacity"] < 0.99:
            raise AssertionError(f"{name}: el selector de máquina pendiente no permanece nítido y visible: {layer_state}")
        if layer_state["animation"] != "machineWaitingPulse" or layer_state["duration"] != "0.65s" or layer_state["iterations"] != "1" or layer_state["toggleZ"] < 12 or not layer_state["hitTargetIsToggle"]:
            raise AssertionError(f"{name}: el estado ocupado carece del pulso finito sobre el velo: {layer_state}")
        first_marker = first.locator(".warmupSet")
        second_marker = second.locator(".warmupSet")
        if first_marker.count() != 0 or second_marker.count() != 1 or second_marker.get_attribute("data-key") != "w2":
            raise AssertionError(
                f"{name}: al ocupar el ejercicio 1, la aproximación no se trasladó exclusivamente al 2 "
                f"(marcadores 1={first_marker.count()}, 2={second_marker.count()})"
            )

        first_hint = first.locator(".exerciseWarmupHint")
        second_hint = second.locator(".exerciseWarmupHint")
        if first_hint.count() or not second_hint.is_visible():
            raise AssertionError(f"{name}: la indicación de aproximación no quedó únicamente en el primer ejercicio disponible")
        if "aproximación" not in second.locator(".completeSetButton").inner_text().lower():
            raise AssertionError(f"{name}: el botón del primer ejercicio disponible no ofrece iniciar la aproximación")
    finally:
        context.close()


def validate_active_exercise_switch_decision(browser, name: str, sex: str) -> dict[str, bool]:
    """Switch away from a live set and verify both occupied/cancel decisions."""
    results = {}
    for mark_busy in (True, False):
        context = browser.new_context(
            viewport={"width": 412, "height": 915},
            device_scale_factor=2,
            is_mobile=True,
            has_touch=True,
        )
        context.add_init_script("sessionStorage.setItem('gymratik-install-confirmed-v1', 'true')")
        page = context.new_page()
        page.goto(f"http://127.0.0.1:{PORT}/data/rutinas_autocontenidas/canonicas/{quote(name)}", wait_until="domcontentloaded")
        page.wait_for_function("() => [...document.querySelectorAll('link[rel=stylesheet]')].every(link => link.sheet)")
        install_test_clock(page)
        if sex:
            page.evaluate("sex => window.TrainingProgressStore.saveProfile({sex})", sex)
        cards = page.locator("article.card[data-exercise-index]")
        first, second = cards.nth(0), cards.nth(1)
        first_button = first.locator(".completeSetButton")
        second_button = second.locator(".completeSetButton")
        warmup = page.locator("#warmupAction")
        click_control(warmup)
        advance_test_clock(page, 16_000)
        complete_cardio_minimum(page, warmup, name)
        if warmup.get_attribute("data-phase") != "done":
            context.close()
            raise AssertionError(f"{name}: no se completó el calentamiento para probar el cambio de ejercicio")
        advance_test_clock(page, 2_600)

        if first.locator(".warmupSet").count():
            click_control(first_button)
            advance_test_clock(page, 16_000)
            select_valid_performance(first)
            click_control(first_button)
            warmup_saved = read_routine_state(page, re.search(r"Rutina_Dia_(\d+)_", name).group(1)).get("w1") is True
            if not warmup_saved:
                context.close()
                raise AssertionError(f"{name}: no se guardó la aproximación previa al cambio de ejercicio")
            advance_test_clock(page, 600_000)
            select_valid_performance(first)
            click_control(first_button)
            advance_test_clock(page, 16_000)
        else:
            select_valid_performance(first)
            click_control(first_button)
            advance_test_clock(page, 16_000)

        click_control(first_button)
        first_progress = first.locator(".exerciseProgress").inner_text().strip()
        if not re.match(r"1/\d+", first_progress):
            context.close()
            raise AssertionError(f"{name}: no se conservó una serie completada antes del cambio: {first_progress!r}")
        advance_test_clock(page, 600_000)
        click_control(first_button)
        advance_test_clock(page, 16_000)
        routine_id = re.search(r"Rutina_Dia_(\d+)_", name).group(1)
        state_key = f"day{routine_id}"

        dialog_result = {}

        def answer_dialog(dialog):
            dialog_result["message"] = dialog.message
            if mark_busy:
                dialog.accept()
            else:
                dialog.dismiss()

        page.once("dialog", answer_dialog)
        click_control(second_button)
        if "message" not in dialog_result:
            context.close()
            raise AssertionError(f"{name}: no preguntó qué hacer con la serie en curso al iniciar el ejercicio 2")
        snapshot = page.evaluate("""async routineId => {
          const state=await window.TrainingProgressStore.getRoutineState(routineId)||{};
          const first=state.__timing?.exercises?.['1']||{};
          const next=state.__timing?.exercises?.['2']||{};
          const keys=document.querySelector('article.card[data-exercise-index="1"] .exerciseTracker[data-series-keys]')?.dataset.seriesKeys.trim().split(/\\s+/)||[];
          return {
            completedSeries:keys.filter(key=>state[key]===true).length,
            firstSeriesPreserved:keys.length>0&&state[keys[0]]===true,
            inProgressSeriesStillComplete:keys.length>1&&state[keys[1]]===true,
            previousSeriesTimer:Number(first.seriesStartedAt)||0,
            previousRestTimer:Number(first.restStartedAt)||0,
            previousBusy:state.p1===true,
            nextPreparation:Number(next.preparationEndsAt)||0,
            nextPreparationKind:next.preparationKind,
            now:Date.now(),
          };
        }""", state_key)
        expected_kind = "series"
        if not snapshot["firstSeriesPreserved"] or snapshot["inProgressSeriesStillComplete"]:
            context.close()
            raise AssertionError(f"{name}: cambiar de ejercicio alteró las series completadas o guardó la serie cancelada: {snapshot}")
        if snapshot["previousSeriesTimer"] or snapshot["previousRestTimer"]:
            context.close()
            raise AssertionError(f"{name}: quedó activo el temporizador de la serie descartada: {snapshot}")
        if snapshot["previousBusy"] != mark_busy:
            context.close()
            raise AssertionError(f"{name}: la decisión de máquina ocupada no se guardó correctamente: {snapshot}")
        if snapshot["nextPreparation"] <= snapshot["now"] or snapshot["nextPreparationKind"] != expected_kind:
            context.close()
            raise AssertionError(f"{name}: no continuó la preparación del ejercicio elegido: esperado={expected_kind}, resultado={snapshot}")
        results["markBusy" if mark_busy else "discardCurrentSet"] = True
        context.close()
    return results


def validate_primary_set_buttons(browser, name: str, sex: str, exercise_limit: int | None = None) -> dict[str, int]:
    """Exercise each card's dynamic and skip controls in a clean session."""
    routine_number = re.search(r"Rutina_Dia_(\d+)_", name).group(1)
    routine_id = f"day{routine_number}"
    context_settings = {
        "viewport": {"width": 412, "height": 915},
        "device_scale_factor": 2,
        "is_mobile": True,
        "has_touch": True,
    }
    confirmation = validate_missing_performance_confirmation(browser, name)
    validate_approximation_moves_to_first_available(browser, name, sex)
    switch_decisions = validate_active_exercise_switch_decision(browser, name, sex)
    checked = 0
    skipped = 0
    hold_style_checks = []
    initial_context = browser.new_context(**context_settings)
    initial_context.add_init_script("sessionStorage.setItem('gymratik-install-confirmed-v1', 'true')")
    initial_page = initial_context.new_page()
    initial_page.goto(f"http://127.0.0.1:{PORT}/data/rutinas_autocontenidas/canonicas/{quote(name)}", wait_until="domcontentloaded")
    initial_page.wait_for_function("() => [...document.querySelectorAll('link[rel=stylesheet]')].every(link => link.sheet)")
    initial_page.wait_for_selector("article.card[data-exercise-index] .completeSetButton")
    exercise_count = initial_page.locator("article.card[data-exercise-index]").count()
    context = initial_context
    page = initial_page
    install_test_clock(page)
    exercised_count = exercise_count if exercise_limit is None else max(1, min(exercise_count, exercise_limit))
    for index in range(exercised_count):
        page.goto(f"http://127.0.0.1:{PORT}/data/rutinas_autocontenidas/canonicas/{quote(name)}", wait_until="domcontentloaded")
        page.wait_for_function("() => [...document.querySelectorAll('link[rel=stylesheet]')].every(link => link.sheet)")
        page.wait_for_selector("article.card[data-exercise-index] .completeSetButton")
        if sex:
            page.evaluate("sex => window.TrainingProgressStore.saveProfile({sex})", sex)
        mascot_variant = sex if sex in {"male", "female"} else "neutral"
        assert_mascot(page, mascot_variant, "start")

        card = page.locator("article.card[data-exercise-index]").nth(index)
        button = card.locator(".completeSetButton")
        segments = card.locator(".seriesProgressSegment").count()
        button.scroll_into_view_if_needed()
        # Establish the regular-set draft before finishing warm-up. Once the
        # warm-up is done, the same selector changes to its separate load mode.
        select_valid_performance(card)

        warmup = page.locator("#warmupAction")
        click_control(warmup)
        assert_mascot(page, mascot_variant, "preparing")
        advance_test_clock(page, 16_000)
        if warmup.get_attribute("data-phase") != "cardio":
            context.close()
            raise AssertionError(f"{name}: no se pudo completar el calentamiento antes del botón del ejercicio {index + 1}")
        assert_mascot(page, mascot_variant, "cardio")
        complete_cardio_minimum(page, warmup, name)
        if warmup.get_attribute("data-phase") != "done":
            context.close()
            raise AssertionError(f"{name}: el calentamiento no finalizó antes del ejercicio {index + 1}")
        # Let the short "session just started" banner expire after the timed
        # cardio and mobility transitions.
        advance_test_clock(page, 2_600)
        assert_mascot(page, mascot_variant, "ready")

        if card.locator(".warmupSet").count():
            normal_draft_before = page.evaluate(
                "async exercise => { const day=location.pathname.match(/Rutina_Dia_(\\d+)/)?.[1]||'1'; const state=await window.TrainingProgressStore.getRoutineState(`day${day}`)||{}; return state.__performanceDraft?.[String(exercise)]; }",
                index + 1,
            )
            click_control(button)
            warmup_progress = card.locator(".approximationProgress")
            if page.locator("#summaryActivityStatus").get_attribute("data-activity") != "preparing" or "Preparación de aproximación" not in button.inner_text():
                context.close()
                raise AssertionError(f"{name}: al iniciar la aproximación no mostró su preparación de 16 s en el ejercicio {index + 1}")
            advance_test_clock(page, 16_000)
            if page.locator("#summaryActivityStatus").get_attribute("data-activity") != "approximation" or not warmup_progress.is_visible():
                context.close()
                raise AssertionError(f"{name}: la aproximación no inició actividad ni mostró su progreso separado tras 16 s en el ejercicio {index + 1}")
            assert_mascot(page, mascot_variant, "approximation")
            if warmup_progress.get_attribute("aria-valuenow") != "0" or card.locator(".exerciseProgress").inner_text().strip() != f"0/{segments}":
                context.close()
                raise AssertionError(f"{name}: la aproximación se mezcló con el contador de series efectivas en el ejercicio {index + 1}")
            hint = card.locator(".exerciseWarmupHint")
            if not hint.is_visible() or "carga ligera" not in hint.inner_text().lower():
                context.close()
                raise AssertionError(f"{name}: faltó el consejo visual de aproximación cuando correspondía en el ejercicio {index + 1}")
            warmup_control_state = card.evaluate("""element => ({
              labels:[...element.querySelectorAll('[data-load-mode]')].map(label=>({mode:label.dataset.loadMode,text:label.textContent.trim()})),
              mode:element.querySelector('[data-load-mode]')?.dataset.loadMode,
              selected:element.querySelector('.performanceLoadValue')?.dataset.selected,
              warmupLoadControls:element.querySelectorAll('.performanceWarmupLoad').length,
              loadText:element.querySelector('.performanceLoadValue')?.textContent?.trim(),
              unit:element.querySelector('.performanceLoadUnit')?.value,
              normalSnapshot:element.querySelector('.performanceEntry')?.__routineItem?.performanceWarmupNormalSnapshot,
              warmupMode:element.querySelector('.performanceEntry')?.__routineItem?.performanceWarmupMode,
              warmupMarker:element.querySelector('.warmupSet')?.dataset.key,
              hintVisible:!element.querySelector('.exerciseWarmupHint')?.hidden,
              trackerClass:element.querySelector('.exerciseTracker')?.className,
            })""")
            if warmup_control_state["mode"] != "approximation" or warmup_control_state["labels"][0]["text"] != "Peso de aproximación" or warmup_control_state["selected"] != "false" or warmup_control_state["warmupLoadControls"]:
                context.close()
                raise AssertionError(f"{name}: el selector no entró vacío en modo aproximación independiente en el ejercicio {index + 1}: {warmup_control_state}")
            select_valid_performance(card)
            advance_test_clock(page, 20_000)
            click_control(button)
            warmup_record = read_routine_state(page, routine_id).get("__warmupPerformance", {}).get(str(index + 1))
            if not warmup_record or not warmup_record.get("durationMs") or warmup_progress.get_attribute("aria-valuenow") != "1":
                context.close()
                raise AssertionError(f"{name}: no guardó por separado repeticiones/carga/duración de la aproximación: {warmup_record}")
            normal_draft_after = page.evaluate(
                "async exercise => { const day=location.pathname.match(/Rutina_Dia_(\\d+)/)?.[1]||'1'; const state=await window.TrainingProgressStore.getRoutineState(`day${day}`)||{}; return state.__performanceDraft?.[String(exercise)]; }",
                index + 1,
            )
            if warmup_record.get("load") is None or warmup_record.get("loadKg") is None or not normal_draft_before or normal_draft_after != normal_draft_before:
                context.close()
                raise AssertionError(f"{name}: il peso de aproximación no se guardó aparte o sobrescribió el borrador normal: aproximación={warmup_record}, normal antes={normal_draft_before}, después={normal_draft_after}")
            if card.locator('[data-load-mode="approximation"]').count() or card.locator(".exerciseWarmupHint:visible,.approximationProgress:visible").count():
                context.close()
                raise AssertionError(f"{name}: dejó indicadores de aproximación después de completar la única serie permitida")
            if card.locator(".exerciseProgress").inner_text().strip() != f"0/{segments}" or hint.is_visible():
                context.close()
                raise AssertionError(f"{name}: la aproximación cambió el volumen efectivo o dejó su ayuda visible fuera de turno")
            if page.locator("#summaryActivityStatus").get_attribute("data-activity") != "rest":
                context.close()
                raise AssertionError(f"{name}: al completar la aproximación no comenzó el descanso antes de las series efectivas")
            assert_mascot(page, mascot_variant, "rest")
            if getattr(page, "_gt6_physical_hold", None):
                dispatch_touch_hold(page, button, 5_150)
            else:
                advance_test_clock(page, 600_000)
                click_control(button)
            assert_mascot(page, mascot_variant, "preparing")
        else:
            if card.locator(".exerciseWarmupHint:visible,.approximationProgress:visible").count():
                context.close()
                raise AssertionError(f"{name}: mostró contenido de aproximación donde no corresponde, ejercicio {index + 1}")
            click_control(button)
            assert_mascot(page, mascot_variant, "preparing")
        if page.locator("#summaryActivityStatus").get_attribute("data-activity") != "preparing":
            status = page.evaluate("async () => { const day=location.pathname.match(/Rutina_Dia_(\\d+)/)?.[1]||'1'; const state=await window.TrainingProgressStore.getRoutineState(`day${day}`)||{}; return {activity:document.querySelector('#summaryActivityStatus')?.dataset.activity,button:document.querySelector('article.card[data-exercise-index] .completeSetButton')?.outerHTML,rest:document.querySelector('article.card[data-exercise-index] .metric.rest .timeCue')?.textContent,timing:state.__timing}; }")
            raise AssertionError(f"{name}: el botón principal del ejercicio {index + 1} no inició preparación: {status}")
        advance_test_clock(page, 16_000)
        if page.locator("#summaryActivityStatus").get_attribute("data-activity") != "strength":
            context.close()
            raise AssertionError(f"{name}: el botón principal del ejercicio {index + 1} no pasó de preparación a actividad")
        assert_mascot(page, mascot_variant, "strength")
        active_set_chip = card.locator('.exerciseTimerChip[data-kind="active-set"]')
        active_series = active_set_chip.evaluate("element => ({index:element.dataset.seriesIndex,status:element.dataset.setStatus,label:element.querySelector('.exerciseTimerLabel')?.textContent,value:element.querySelector('.exerciseTimerValue')?.textContent})") if active_set_chip.count() == 1 else None
        all_series_chips = card.locator('.exerciseTimerChip[data-series-index]').evaluate_all("nodes => nodes.map(node => ({index:Number(node.dataset.seriesIndex),status:node.dataset.setStatus}))")
        if active_set_chip.count() != 1 or not active_set_chip.is_visible() or active_series["index"] != "1" or active_series["status"] != "active" or not active_series["label"].startswith("S1 ·") or not re.fullmatch(r"\d{2}:\d{2}(?::\d{2})?", active_series["value"] or "") or len(all_series_chips) != segments or [entry["index"] for entry in all_series_chips] != list(range(1, segments + 1)) or [entry["status"] for entry in all_series_chips] != ["active"] + ["pending"] * (segments - 1):
            context.close()
            raise AssertionError(f"{name}: durante una serie, todas las pills deben seguir visibles y marcar una activa con su tiempo: activa={active_series}, series={all_series_chips}")
        if active_set_chip.evaluate("element => getComputedStyle(element, '::before').animationName") != "timerActivityPulse":
            context.close()
            raise AssertionError(f"{name}: la ficha del cronómetro no anima durante la serie activa")
        select_valid_performance(card)
        click_control(button)
        if page.locator("#summaryActivityStatus").get_attribute("data-activity") != "rest":
            context.close()
            raise AssertionError(f"{name}: el botón principal del ejercicio {index + 1} no completó la serie ni inició descanso")
        assert_mascot(page, mascot_variant, "rest")
        active_rest_chip = card.locator('.exerciseTimerChip[data-kind="active-rest"]')
        if active_rest_chip.count() != 1 or not active_rest_chip.is_visible():
            context.close()
            raise AssertionError(f"{name}: el cronómetro no cambió a ficha de descanso después de la serie")
        if active_rest_chip.evaluate("element => getComputedStyle(element, '::before').animationName") != "timerActivityPulse":
            context.close()
            raise AssertionError(f"{name}: la ficha del cronómetro no anima durante el descanso")
        expected_progress = f"1/{segments}"
        if card.locator(".exerciseProgress").inner_text().strip() != expected_progress:
            context.close()
            raise AssertionError(f"{name}: el contador del ejercicio {index + 1} no registró la serie: esperado={expected_progress}, actual={card.locator('.exerciseProgress').inner_text().strip()!r}")

        skip_button = card.locator(".skipExerciseButton")
        skip_status = card.locator(".holdFeedback")
        tracker = card.locator(".exerciseTracker")
        completed_before_skip = card.locator(".seriesProgressSegment.is-complete").count()
        exercise_series_total = card.locator(".seriesProgressSegment").count()
        skip_button.scroll_into_view_if_needed()
        skip_style_probe = dispatch_touch_hold(page, skip_button, 9_000, progress_probe_at_ms=5_000)
        hold_style_checks.append(
            assert_hold_animation_contract(
                skip_style_probe,
                name,
                index + 1,
                "saltar ejercicio",
                10_000,
            )
        )
        if "exerciseSkipped" in (tracker.get_attribute("class") or ""):
            context.close()
            raise AssertionError(f"{name}: omitir ejercicio {index + 1} se activó antes de cumplir 10 s")
        dispatch_touch_hold(page, skip_button, 10_500)
        if "exerciseSkipped" not in (tracker.get_attribute("class") or ""):
            state = skip_button.evaluate("element => ({className:element.className, disabled:element.disabled, style:element.getAttribute('style'), aria:element.getAttribute('aria-label'), feedback:element.closest('.exerciseTracker')?.querySelector('.holdFeedback')?.textContent})")
            context.close()
            raise AssertionError(f"{name}: mantener 10 s no omitió el ejercicio {index + 1}: state={state}")
        if card.locator(".seriesProgressSegment.is-complete").count() != completed_before_skip or skip_status.inner_text().strip() != "Ejercicio omitido":
            context.close()
            raise AssertionError(f"{name}: la omisión del ejercicio {index + 1} fabricó series o no confirmó el resultado")
        undo = card.locator(".exerciseUndoButton[aria-label^='Deshacer el ejercicio']")
        page.once("dialog", lambda dialog: dialog.accept())
        click_control(undo)
        if "exerciseSkipped" in (tracker.get_attribute("class") or "") or card.locator(".exerciseProgress").inner_text().strip() != f"0/{exercise_series_total}":
            context.close()
            raise AssertionError(f"{name}: deshacer omisión no restauró el progreso del ejercicio {index + 1}")
        checked += 1
        skipped += 1
        page.evaluate("async () => { await window.TrainingProgressStore.clearAll(); }")
    # Reutiliza la misma pestaña/contexto en Android: Chromium puede cerrar el
    # target remoto al descartar y recrear contextos repetidamente.
    # Al terminar la primera tarjeta se verifica el descanso de transición
    # mostrado en la barra global y su valor mínimo prescrito.
    install_test_clock(page)
    page.goto(f"http://127.0.0.1:{PORT}/data/rutinas_autocontenidas/canonicas/{quote(name)}", wait_until="domcontentloaded")
    page.wait_for_selector("article.card[data-exercise-index] .completeSetButton")
    warmup = page.locator("#warmupAction")
    click_control(warmup)
    advance_test_clock(page, 16_000)
    complete_cardio_minimum(page, warmup, name)
    card = page.locator("article.card[data-exercise-index]").first
    button = card.locator(".completeSetButton")
    select_valid_performance(card)
    click_control(button)  # inicia aproximación
    advance_test_clock(page, 20_000)
    click_control(button)  # completa aproximación, con contador aparte
    if page.locator("#summaryActivityStatus").get_attribute("data-activity") != "rest":
        context.close()
        raise AssertionError(f"{name}: la aproximación no inició descanso antes del ciclo de series")
    dispatch_touch_hold(page, button, 5_150)
    if page.locator("#summaryActivityStatus").get_attribute("data-activity") != "preparing":
        context.close()
        raise AssertionError(f"{name}: omitir el descanso de aproximación no inició preparación")
    for series_index in range(card.locator(".seriesProgressSegment").count()):
        activity_state = page.locator("#summaryActivityStatus").get_attribute("data-activity")
        if activity_state not in ("preparing", "strength"):
            click_control(button)
            activity_state = page.locator("#summaryActivityStatus").get_attribute("data-activity")
        if activity_state == "preparing":
            advance_test_clock(page, 16_000)
        if page.locator("#summaryActivityStatus").get_attribute("data-activity") != "strength":
            diagnostic = page.evaluate("""async () => { const day=location.pathname.match(/Rutina_Dia_(\\d+)/)?.[1]||'1'; const state=await window.TrainingProgressStore.getRoutineState(`day${day}`)||{}; return {activity: document.querySelector('#summaryActivityStatus')?.dataset.activity,
              label: document.querySelector('#summaryActivityStatus')?.innerText,
              button: document.querySelector('article.card[data-exercise-index] .completeSetButton')?.getAttribute('aria-label'),
              timing:state.__timing}; }""")
            context.close()
            raise AssertionError(f"{name}: preparación incorrecta antes de serie {series_index + 1}: {diagnostic}")
        select_valid_performance(card)
        click_control(button)
        expected = "rest"
        actual = page.locator("#summaryActivityStatus").get_attribute("data-activity")
        if actual != expected:
            context.close()
            raise AssertionError(f"{name}: resultado tras serie {series_index + 1}: esperado={expected}, actual={actual}")
        if series_index + 1 == card.locator(".seriesProgressSegment").count() and card.locator('.exerciseTimerChip[data-kind="active-set"],.exerciseTimerChip[data-kind="active-rest"]').count():
            context.close()
            raise AssertionError(f"{name}: el contador sigue activo después de completar el ejercicio")
        if series_index < card.locator(".seriesProgressSegment").count() - 1:
            # Mantener >5 s evita una carrera del simulador justo en el límite.
            dispatch_touch_hold(page, button, 5_150)
            if page.locator("#summaryActivityStatus").get_attribute("data-activity") != "preparing":
                diagnostic = page.evaluate("""async () => { const day=location.pathname.match(/Rutina_Dia_(\\d+)/)?.[1]||'1'; const state=await window.TrainingProgressStore.getRoutineState(`day${day}`)||{}; return {
                  activity:document.querySelector('#summaryActivityStatus')?.dataset.activity || '',
                  label:document.querySelector('#summaryActivityStatus')?.innerText || '',
                  button:document.querySelector('article.card[data-exercise-index] .completeSetButton')?.getAttribute('aria-label') || '',
                  timing:state.__timing
                }; }""")
                context.close()
                raise AssertionError(f"{name}: omitir el descanso debe iniciar preparación, no una serie inmediata: {diagnostic}")
            advance_test_clock(page, 16_000)
            if page.locator("#summaryActivityStatus").get_attribute("data-activity") != "strength":
                diagnostic = page.evaluate("""async () => { const day=location.pathname.match(/Rutina_Dia_(\\d+)/)?.[1]||'1'; const state=await window.TrainingProgressStore.getRoutineState(`day${day}`)||{}; return {
                  activity:document.querySelector('#summaryActivityStatus')?.dataset.activity || '',
                  label:document.querySelector('#summaryActivityStatus')?.innerText || '',
                  button:document.querySelector('article.card[data-exercise-index] .completeSetButton')?.getAttribute('aria-label') || '',
                  timing:state.__timing
                }; }""")
                context.close()
                raise AssertionError(f"{name}: completar preparación de 16 s tras omitir descanso falló después de serie {series_index + 1}: {diagnostic}")
    if card.locator('.exerciseTimerChip[data-kind="active-set"],.exerciseTimerChip[data-kind="active-rest"]').count():
        context.close()
        raise AssertionError(f"{name}: la tarjeta completada conserva un temporizador activo de serie o descanso")
    transition = page.evaluate("""async routineId => {
      const state = await window.TrainingProgressStore.getRoutineState(`day${routineId}`) || {};
      return state.__timing?.interExerciseRest || null;
    }""", re.search(r"Rutina_Dia_(\d+)_", name).group(1))
    if not transition or transition["minMs"] <= 0 or transition["fromExerciseIndex"] != 0:
        context.close()
        raise AssertionError(f"{name}: no guardó descanso global del mínimo prescrito al completar el ejercicio: {transition!r}")
    prescribed = card.locator(".metric.rest .timeCue").inner_text().strip()
    prescribed_match = re.search(r"(\d+(?:[.,]\d+)?)\s*(min|s)\b", prescribed, re.IGNORECASE)
    if not prescribed_match:
        context.close()
        raise AssertionError(f"{name}: no se pudo interpretar el mínimo de descanso prescrito: {prescribed!r}")
    prescribed_value = float(prescribed_match.group(1).replace(",", "."))
    prescribed_ms = round(prescribed_value * (60_000 if prescribed_match.group(2).lower() == "min" else 1_000))
    if transition["minMs"] != prescribed_ms:
        context.close()
        raise AssertionError(f"{name}: el descanso global no usó el mínimo prescrito del ejercicio que terminó: {transition['minMs']} ms != {prescribed_ms} ms ({prescribed!r})")
    status = page.locator("#summaryActivityStatus")
    if status.get_attribute("data-activity") != "rest" or "transcurridos" not in page.locator("#summaryActivityHeadline").inner_text().lower() or "restantes" not in (page.locator("#summaryActivityLabel").text_content() or "").lower():
        context.close()
        raise AssertionError(f"{name}: la barra global no muestra el descanso transcurrido: {status.get_attribute('data-activity')!r}, {page.locator('#summaryActivityHeadline').inner_text()!r}")
    next_button = page.locator("article.card[data-exercise-index]").nth(1).locator(".completeSetButton")
    if re.search(r"Rutina_Dia_(\d+)_", name).group(1) == "1":
        dispatch_touch_hold(page, next_button, 5_150)
        if status.get_attribute("data-activity") != "preparing":
            context.close()
            raise AssertionError(f"{name}: mantener 5 s no omitió el descanso entre ejercicios: {status.get_attribute('data-activity')!r}")
    else:
        # Deja margen suficiente para que el clic y el tick de UI no crucen el
        # límite mínimo; un segundo hacía que esta comprobación fuera una carrera.
        advance_test_clock(page, max(0, transition["minMs"] - 10_000))
        click_control(next_button)
        if status.get_attribute("data-activity") != "rest":
            context.close()
            raise AssertionError(f"{name}: el siguiente ejercicio inició antes del mínimo de descanso")
        # La barra se refresca cada segundo; deja pasar un tick completo tras
        # el mínimo para no depender de la fase del intervalo.
        advance_test_clock(page, 12_000)
        if status.get_attribute("data-activity") != "ready":
            diagnostic = page.evaluate("""async routineId => {
              const timing = (await window.TrainingProgressStore.getRoutineState(`day${routineId}`) || {}).__timing;
              const transition = timing?.interExerciseRest;
              return {now:Date.now(), activity:document.querySelector('#summaryActivityStatus')?.dataset.activity,
                label:document.querySelector('#summaryActivityLabel')?.textContent,
                clock:document.querySelector('#summaryActivityClock')?.textContent,
                transition, remaining:transition ? transition.minMs - (Date.now() - transition.startedAt) : null};
            }""", re.search(r"Rutina_Dia_(\d+)_", name).group(1))
            context.close()
            raise AssertionError(f"{name}: el descanso global no pasó a listo tras superar el mínimo: {diagnostic}")
        click_control(next_button)
        if status.get_attribute("data-activity") != "preparing":
            context.close()
            raise AssertionError(f"{name}: el siguiente ejercicio no inició preparación después del descanso mínimo")
    resumed_transition = page.evaluate("""async routineId => (await window.TrainingProgressStore.getRoutineState(`day${routineId}`) || {}).__timing?.interExerciseRest || null""", re.search(r"Rutina_Dia_(\d+)_", name).group(1))
    if resumed_transition:
        context.close()
        raise AssertionError(f"{name}: iniciar el siguiente ejercicio no consumió el descanso de transición: {resumed_transition!r}")
    context.close()
    return {"primarySetButtonsTested": checked, "exerciseSkipButtonsTested": skipped, "holdStyleChecks": hold_style_checks, "exerciseSwitchDecisions": switch_decisions, "exerciseCompletionRestTested": True, **confirmation}


def validate_every_effective_series(browser, name: str, sex: str) -> dict:
    """Completa y verifica cada serie efectiva de cada ejercicio en contexto aislado."""
    context = browser.new_context(
        viewport={"width": 412, "height": 915},
        device_scale_factor=2,
        is_mobile=True,
        has_touch=True,
        reduced_motion="no-preference",
        service_workers="block",
    )
    context.add_init_script("sessionStorage.setItem('gymratik-install-confirmed-v1', 'true')")
    page = context.new_page()
    install_test_clock(page)
    routine_id = name.split("_")[2]
    url = f"http://127.0.0.1:{PORT}/data/rutinas_autocontenidas/canonicas/{quote(name)}"
    validated_sets = 0
    exercise_results = []
    try:
        page.goto(url, wait_until="domcontentloaded")
        page.wait_for_selector("article.card[data-exercise-index] .completeSetButton")
        exercise_count = page.locator("article.card[data-exercise-index]").count()
        for exercise_index in range(exercise_count):
            awaitable_clear = page.evaluate("async () => { await window.TrainingProgressStore.clearAll(); }")
            if awaitable_clear is False:
                raise AssertionError(f"{name}: no se pudo aislar el progreso antes del ejercicio {exercise_index + 1}")
            history_exercise_id = page.locator("article.card[data-exercise-index]").nth(exercise_index).get_attribute("data-history-exercise-id") or str(exercise_index + 1)
            page.evaluate("""({routineId, exerciseNumber, historyExerciseId}) => {
              const key = 'entrenamiento-progress-fallback-v3';
              const fallback = JSON.parse(localStorage.getItem(key) || '{}');
              fallback.progress ||= {}; fallback.sessions ||= {}; fallback.activity ||= {}; fallback.profiles ||= {};
              const startedAt = Date.now() - 24 * 60 * 60 * 1000;
              const canonicalRoutineId = `day${routineId}`;
              const sessionId = `synthetic-warmup:${canonicalRoutineId}:${exerciseNumber}`;
              fallback.sessions[sessionId] = {
                sessionId, routineId: canonicalRoutineId, startedAt, endedAt: startedAt + 30 * 60 * 1000,
                status: 'completed', completionKind: 'complete', completedSeries: 0, totalSeries: 0,
                updatedAt: startedAt + 30 * 60 * 1000,
                performance: [{ exerciseId: String(historyExerciseId), setNumber: 1, reps: 10, load: 20, loadUnit: 'kg', loadKg: 20, loadSelected: true, updatedAt: startedAt + 1200 }],
                warmupPerformance: [{ exerciseId: String(historyExerciseId), load: 17.89, loadUnit: 'kg', loadKg: 17.89, updatedAt: startedAt + 1000 }]
              };
              localStorage.setItem(key, JSON.stringify(fallback));
            }""", {"routineId": routine_id, "exerciseNumber": exercise_index + 1, "historyExerciseId": history_exercise_id})
            page.goto(url, wait_until="domcontentloaded")
            page.wait_for_selector("article.card[data-exercise-index] .completeSetButton")
            if sex:
                page.evaluate("sex => window.TrainingProgressStore.saveProfile({sex})", sex)
            warmup = page.locator("#warmupAction")
            click_control(warmup)
            advance_test_clock(page, 16_000)
            if warmup.get_attribute("data-phase") != "cardio":
                raise AssertionError(f"{name}: calentamiento no pasó a cardio antes del ejercicio {exercise_index + 1}")
            complete_cardio_minimum(page, warmup, name)
            if warmup.get_attribute("data-phase") != "done":
                raise AssertionError(f"{name}: calentamiento no concluyó antes del ejercicio {exercise_index + 1}")
            advance_test_clock(page, 2_600)

            card = page.locator("article.card[data-exercise-index]").nth(exercise_index)
            exercise_number = exercise_index + 1
            if card.locator(".warmupSet").count():
                prior_approximation = card.locator(".performanceWarmupLast")
                prior_load = card.locator(".performanceLoadValue")
                if not prior_approximation.is_visible() or "Última aproximación registrada: 17.89 kg." not in prior_approximation.inner_text():
                    raise AssertionError(f"{name}: ejercicio {exercise_number} no mostró su última carga de aproximación histórica: {prior_approximation.inner_text()!r}")
                if "aproximación" not in (prior_load.get_attribute("aria-label") or "") or prior_load.inner_text().strip() != "17.89 kg":
                    raise AssertionError(f"{name}: ejercicio {exercise_number} no precargó el peso exacto de aproximación: {prior_load.inner_text()!r}, aria={prior_load.get_attribute('aria-label')!r}")
            button = card.locator(".completeSetButton")
            segments = card.locator(".seriesProgressSegment")
            # The canonical card format is shared across every exercise/day:
            # four compact metrics plus one collapsed, three-step technique guide.
            metrics = card.locator(".coach .metrics .metric")
            metric_labels = metrics.locator(".metricLabel").all_text_contents()
            technique = card.locator("details.techAccordion")
            technique_steps = technique.locator(".techSteps > .techStep")
            technique_schema = technique_steps.evaluate_all("nodes => nodes.map(node => [...node.classList].find(name => ['setup','move','warning'].includes(name)) || '')") if technique.count() == 1 else []
            technique_titles = technique.locator(".techStepTitle span").all_text_contents() if technique.count() == 1 else []
            if metrics.count() != 4 or metric_labels != ["Series", "Repeticiones", "Descanso", "Duración aprox."] or technique.count() != 1 or technique.locator("summary").inner_text().strip() != "Técnica esencial" or technique.get_attribute("open") is not None or technique_schema != ["setup", "move", "warning"] or technique_titles != ["Posición", "Movimiento", "Evita"]:
                raise AssertionError(f"{name}: formato de tarjeta/técnica no uniforme en ejercicio {exercise_number}: metrics={metric_labels}, technique={technique.count()}, schema={technique_schema}, titles={technique_titles}")
            series_count = segments.count()
            keys = card.locator(".exerciseTracker").get_attribute("data-series-keys").split()
            if len(keys) != series_count or series_count == 0:
                raise AssertionError(f"{name}: ejercicio {exercise_number} tiene claves/segmentos inconsistentes: {keys}, {series_count}")
            button.scroll_into_view_if_needed()
            select_valid_performance(card)
            normal_history = card.locator(".performanceNormalLast")
            if normal_history.count() != 1 or not normal_history.is_visible() or "Última serie normal registrada: 20 kg." not in normal_history.inner_text():
                raise AssertionError(f"{name}: ejercicio {exercise_number} no mostró el último peso de serie normal: {normal_history.inner_text() if normal_history.count() else 'sin badge'}")
            progress_before_manual_enter = card.locator(".exerciseProgress").inner_text().strip()
            unit_selector = card.locator("select.performanceLoadUnit")
            load_display = card.locator(".performanceLoadValue")
            for unit, pattern in (("kg", r"\d+(?:\.\d{1,2})? kg"), ("lb", r"\d+(?:\.\d{1,2})? lb")):
                unit_selector.select_option(unit)
                shown = load_display.inner_text().strip()
                if not re.fullmatch(pattern, shown):
                    raise AssertionError(f"{name}: formato de carga {unit} inválido en ejercicio {exercise_number}: {shown!r}")
                click_control(load_display)
                direct = card.locator("input.performanceLoadDirect")
                entered = direct.input_value().strip()
                if not re.fullmatch(r"\d+(?:\.\d{1,2})?", entered):
                    raise AssertionError(f"{name}: editor manual {unit} no usa precisión uniforme en ejercicio {exercise_number}: {entered!r}")
                direct.press("Enter")
                if card.locator(".exerciseProgress").inner_text().strip() != progress_before_manual_enter:
                    raise AssertionError(f"{name}: Enter en la carga registró una serie en ejercicio {exercise_number}")
                shown = load_display.inner_text().strip()
                if not re.fullmatch(pattern, shown):
                    raise AssertionError(f"{name}: Enter dejó formato de carga {unit} inválido en ejercicio {exercise_number}: {shown!r}")
            unit_selector.select_option("kg")
            select_valid_performance(card)
            if card.locator(".warmupSet").count():
                click_control(button)
                if page.locator("#summaryActivityStatus").get_attribute("data-activity") != "preparing" or "Preparación de aproximación" not in button.inner_text():
                    raise AssertionError(f"{name}: ejercicio {exercise_number} no indicó la preparación de 16 s de la aproximación")
                advance_test_clock(page, 16_000)
                if page.locator("#summaryActivityStatus").get_attribute("data-activity") != "approximation":
                    raise AssertionError(f"{name}: ejercicio {exercise_number} no inició la aproximación tras 16 s de preparación")
                advance_test_clock(page, 20_000)
                click_control(button)
                warmup_record = page.evaluate(
                    "async exercise => { const state=await window.TrainingProgressStore.getRoutineState(`day%s`)||{}; return state.__warmupPerformance?.[String(exercise)]; }" % routine_id,
                    exercise_number,
                )
                if not warmup_record or not warmup_record.get("durationMs"):
                    raise AssertionError(f"{name}: ejercicio {exercise_number} no conservó su aproximación por separado")
                if card.locator(".exerciseProgress").inner_text().strip() != f"0/{series_count}":
                    raise AssertionError(f"{name}: aproximación contó como serie efectiva en ejercicio {exercise_number}")
                advance_test_clock(page, 600_000)
                click_control(button)
            else:
                click_control(button)
            if page.locator("#summaryActivityStatus").get_attribute("data-activity") != "preparing":
                raise AssertionError(f"{name}: ejercicio {exercise_number} no entró en preparación")

            for series_index, key in enumerate(keys):
                if series_index and page.locator("#summaryActivityStatus").get_attribute("data-activity") == "rest":
                    dispatch_touch_hold(page, button, 5_150)
                if page.locator("#summaryActivityStatus").get_attribute("data-activity") != "preparing":
                    raise AssertionError(f"{name}: ejercicio {exercise_number}, serie {series_index + 1} no inició preparación")
                advance_test_clock(page, 16_000)
                if page.locator("#summaryActivityStatus").get_attribute("data-activity") != "strength":
                    raise AssertionError(f"{name}: ejercicio {exercise_number}, serie {series_index + 1} no inició actividad")
                timer = card.locator('.exerciseTimerChip[data-kind="active-set"]')
                if timer.count() != 1 or not timer.is_visible() or timer.evaluate("element => getComputedStyle(element, '::before').animationName") != "timerActivityPulse":
                    raise AssertionError(f"{name}: indicador de serie no está visible y animado en ejercicio {exercise_number}, serie {series_index + 1}")
                series_chips = card.locator('.exerciseTimerChip[data-series-index]')
                series_state = series_chips.evaluate_all("nodes => nodes.map(node => ({index:Number(node.dataset.seriesIndex),status:node.dataset.setStatus,label:node.querySelector('.exerciseTimerLabel')?.innerText || ''}))")
                expected_states = ["complete" if index < series_index else "active" if index == series_index else "pending" for index in range(series_count)]
                if len(series_state) != series_count or [entry["index"] for entry in series_state] != list(range(1, series_count + 1)) or [entry["status"] for entry in series_state] != expected_states or any(not entry["label"].startswith(f"S{index + 1} ·") for index, entry in enumerate(series_state)):
                    raise AssertionError(f"{name}: las pills deben incluir todas las series en orden y distinguir completada/activa/pendiente en ejercicio {exercise_number}, serie {series_index + 1}: {series_state}")
                select_valid_performance(card)
                advance_test_clock(page, 1_000)
                click_control(button)
                progress = f"{series_index + 1}/{series_count}"
                if card.locator(".exerciseProgress").inner_text().strip() != progress:
                    raise AssertionError(f"{name}: contador incorrecto ejercicio {exercise_number}, serie {series_index + 1}: {card.locator('.exerciseProgress').inner_text().strip()!r}")
                if "is-complete" not in (segments.nth(series_index).get_attribute("class") or ""):
                    raise AssertionError(f"{name}: segmento de progreso no quedó completo para {key}")
                saved = wait_for_saved_series(page, routine_id, exercise_number, key)
                record = saved.get("performance") or {}
                if not saved.get("done") or not record.get("reps") or record.get("load") is None or not record.get("durationMs"):
                    raise AssertionError(f"{name}: serie {key} no guardó estado, repeticiones, carga y duración: {saved}")
                series_pill = card.locator(f'.exerciseTimerChip[data-series-index="{series_index + 1}"]')
                page.wait_for_function(
                    "args => { const card=document.querySelector(`article.card[data-exercise-index=\"${args.exercise}\"]`); return card?.querySelector(`.exerciseTimerChip[data-series-index=\"${args.series}\"]`)?.dataset.setStatus === 'complete'; }",
                    arg={"exercise": exercise_number, "series": series_index + 1},
                )
                pill_label = series_pill.locator(".exerciseTimerLabel").inner_text().strip()
                normalized_pill_label = pill_label.lower()
                displayed_load = f"{float(record['load']):.2f}".rstrip("0").rstrip(".")
                if f"{record['reps']}r" not in normalized_pill_label or f"{displayed_load} {record['loadUnit']}" not in normalized_pill_label or series_pill.locator(".exerciseTimerValue").inner_text().strip() in {"Pendiente", "Sin tiempo"}:
                    raise AssertionError(f"{name}: la pill {key} no muestra repeticiones, carga y tiempo registrados: {pill_label!r}, {series_pill.inner_text()!r}, {record}")
                final_set = series_index + 1 == series_count
                # This pass isolates one exercise at a time; its transition rest
                # remains active because the rest of the routine is incomplete.
                expected_activity = "rest"
                if page.locator("#summaryActivityStatus").get_attribute("data-activity") != expected_activity:
                    raise AssertionError(f"{name}: completar {key} dejó actividad inesperada; esperado={expected_activity}")
                if final_set:
                    if card.locator('.exerciseTimerChip[data-kind="active-set"],.exerciseTimerChip[data-kind="active-rest"]').count():
                        raise AssertionError(f"{name}: el contador de la tarjeta {exercise_number} siguió activo al terminar su ejercicio")
                    transition = page.evaluate("async exercise => { const state=await window.TrainingProgressStore.getRoutineState(`day%s`)||{}; return state.__timing?.interExerciseRest || null; }" % routine_id, exercise_number)
                    rest_text = card.locator(".metric.rest .timeCue").inner_text().strip()
                    prescribed_match = re.search(r"(\d+(?:[.,]\d+)?)\s*(min|s)\b", rest_text, re.IGNORECASE)
                    if not transition or transition["fromExerciseIndex"] != exercise_number - 1 or not prescribed_match:
                        raise AssertionError(f"{name}: ejercicio {exercise_number} no creó su descanso de transición según la prescripción: {transition!r}, {rest_text!r}")
                    prescribed_value = float(prescribed_match.group(1).replace(",", "."))
                    prescribed_ms = round(prescribed_value * (60_000 if prescribed_match.group(2).lower() == "min" else 1_000))
                    if transition["minMs"] != prescribed_ms:
                        raise AssertionError(f"{name}: ejercicio {exercise_number} usó {transition['minMs']} ms; la prescripción mínima es {prescribed_ms} ms ({rest_text!r})")
                else:
                    rest = card.locator('.exerciseTimerChip[data-kind="active-rest"]')
                    if rest.count() != 1 or not rest.is_visible() or rest.evaluate("element => getComputedStyle(element, '::before').animationName") != "timerActivityPulse":
                        raise AssertionError(f"{name}: indicador de descanso no está visible y animado tras {key}")
                    advance_test_clock(page, 3_000)
                    elapsed_chip = rest.locator(".exerciseTimerValue").inner_text().strip()
                    remaining_counter = card.locator(".exerciseRest").inner_text().strip()
                    remaining_match = re.search(r"(\d+:\d{2})", remaining_counter)
                    remaining_action = button.inner_text().strip()
                    action_match = re.search(r"(\d+:\d{2})", remaining_action)
                    elapsed_state = page.evaluate("async exercise => { const state=await window.TrainingProgressStore.getRoutineState(`day%s`)||{}; const timing=state.__timing?.exercises?.[String(exercise)]; return {now:Date.now(),restStartedAt:Number(timing?.restStartedAt)||0}; }" % routine_id, exercise_number)
                    elapsed_seconds = max(0, (elapsed_state["now"] - elapsed_state["restStartedAt"]) // 1000)
                    expected_elapsed = f"{elapsed_seconds // 60:02d}:{elapsed_seconds % 60:02d}"
                    remaining_seconds = int(remaining_match.group(1).split(":")[0]) * 60 + int(remaining_match.group(1).split(":")[1]) if remaining_match else 0
                    action_seconds = int(action_match.group(1).split(":")[0]) * 60 + int(action_match.group(1).split(":")[1]) if action_match else 0
                    badge_match = re.search(r"(\d+):(\d{2})", elapsed_chip)
                    badge_seconds = int(badge_match.group(1)) * 60 + int(badge_match.group(2)) if badge_match else -1
                    # The DOM refreshes once per second; allow the sampled badge
                    # to trail Date.now() by one tick, but never accept a countdown
                    # there or a remaining-time value in the active-rest counter.
                    if elapsed_seconds < 2 or badge_seconds < 0 or abs(badge_seconds - elapsed_seconds) > 1 or "restante" not in remaining_counter.lower() or remaining_seconds <= elapsed_seconds or "descanso" not in remaining_action.lower() or action_seconds <= elapsed_seconds:
                        raise AssertionError(f"{name}: la pastilla debe reflejar el tiempo ya descansado y el contador/acción el restante; badge={elapsed_chip!r} esperado={expected_elapsed!r}, contador={remaining_counter!r}, acción={remaining_action!r}")
                validated_sets += 1
            exercise_results.append({"exercise": exercise_number, "effectiveSeries": series_count, "seriesKeys": keys, "allCompleted": True, "uniformCardFormat": True, "manualLoadEnterAndUnits": True})
    finally:
        context.close()
    return {"exercisesWithAllSeriesValidated": len(exercise_results), "effectiveSeriesValidated": validated_sets, "uniformCardFormatsValidated": len(exercise_results), "manualLoadFormatsValidated": len(exercise_results), "seriesResults": exercise_results}


def validate_completed_session_celebration(browser, name: str, sex: str, variant: str) -> dict[str, str | bool]:
    """Rehidrata una sesión completada aislada y comprueba su celebración persistente."""
    context = browser.new_context(
        viewport={"width": 412, "height": 915}, device_scale_factor=2,
        is_mobile=True, has_touch=True, reduced_motion="no-preference", service_workers="block",
    )
    context.add_init_script("sessionStorage.setItem('gymratik-install-confirmed-v1', 'true')")
    page = context.new_page()
    page.add_init_script("""(() => {
      window.__gymratikCountObserved = false;
      window.__gymratikCountChanged = false;
      new MutationObserver(records => records.forEach(record => {
        const node = record.target.nodeType === Node.ELEMENT_NODE ? record.target : record.target.parentElement;
        if (node?.id !== 'sessionRecapSets') return;
        if (record.type === 'attributes' && record.attributeName === 'class' &&
            (node.classList.contains('isCounting') || String(record.oldValue || '').includes('isCounting'))) {
          window.__gymratikCountObserved = true;
        }
        if ((record.type === 'childList' || record.type === 'characterData') && node.classList.contains('isCounting') &&
            node.textContent !== node.getAttribute('aria-label')) window.__gymratikCountChanged = true;
      })).observe(document, {subtree:true, attributes:true, attributeFilter:['class'], attributeOldValue:true, childList:true, characterData:true});
    })()""")
    page.goto(f"http://127.0.0.1:{PORT}/data/rutinas_autocontenidas/canonicas/{quote(name)}", wait_until="networkidle")
    if sex:
        page.evaluate("sex => window.TrainingProgressStore.saveProfile({sex})", sex)
    routine_number = re.search(r"Rutina_Dia_(\d+)_", name).group(1)
    routine_id = f"day{routine_number}"
    final_key = page.evaluate("""async routineId => {
      const trackers = [...document.querySelectorAll('.exerciseTracker[data-series-keys]')];
      const lastTracker = trackers.at(-1);
      const keys = lastTracker.dataset.seriesKeys.trim().split(/\\s+/).filter(Boolean);
      const allKeys = trackers.flatMap(tracker => tracker.dataset.seriesKeys.trim().split(/\\s+/).filter(Boolean));
      const state = Object.fromEntries(allKeys.map(seriesKey => [seriesKey, true]));
      const finalSeriesKey = keys.at(-1);
      state[finalSeriesKey] = false;
      for (let index = 1; index <= trackers.length; index += 1) state[`w${index}`] = true;
      const now = Date.now();
      state.__timing = {
        sessionStartedAt: now - 60_000, sessionEndedAt: 0, sessionEndReason: '',
        warmup: {phase:'done'}, exercises: {
          [String(trackers.length)]: {startedAt:now - 30_000, seriesStartedAt:now - 5_000, seriesTimes:new Array(keys.length - 1).fill(5_000), restTimes:[]}
        }
      };
      await window.TrainingProgressStore.capture({routineId,state,totalExercises:trackers.length,totalSeries:allKeys.length});
      return finalSeriesKey;
    }""", routine_id)
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector("article.card[data-exercise-index] .completeSetButton")
    final_card = page.locator("article.card[data-exercise-index]").last
    final_button = final_card.locator(".completeSetButton")
    select_valid_performance(final_card)
    click_control(final_button)
    try:
        page.wait_for_function("document.querySelector('#summaryActivityStatus')?.dataset.activity === 'complete'")
    except Exception as error:
        status = page.evaluate("""() => ({
          activity: document.querySelector('#summaryActivityStatus')?.dataset.activity,
          summary: document.querySelector('#summaryActivityLabel')?.textContent,
          buttonDisabled: document.querySelector('article.card:last-of-type .completeSetButton')?.disabled,
          buttonText: document.querySelector('article.card:last-of-type .completeSetButton')?.textContent,
          completionPanel: document.querySelector('#sessionCompletionPanel')?.hidden,
          mascotSrc: document.querySelector('#summaryActivityMascot')?.getAttribute('src'),
          mascotCurrentSrc: document.querySelector('#summaryActivityMascot')?.currentSrc
        })""")
        context.close()
        raise AssertionError(f"{name}: no llegó a la celebración; estado={status}, errores={page_errors}") from error
    final_state = read_routine_state(page, routine_id)
    if final_state.get(final_key) is not True or not (final_state.get("__timing", {}).get("sessionEndedAt") or 0) or final_state.get("__timing", {}).get("sessionEndReason") != "complete" or final_state.get("__timing", {}).get("interExerciseRest") is not None:
        context.close()
        raise AssertionError(f"{name}: la última serie no cerró la rutina sin descanso final: {final_state.get('__timing')}")
    if final_card.locator('.exerciseTimerChip[data-kind="active-set"],.exerciseTimerChip[data-kind="active-rest"]').count():
        context.close()
        raise AssertionError(f"{name}: al cerrar la rutina quedó un temporizador activo en la última tarjeta")
    page.evaluate("""async routineId => {
      await window.TrainingProgressStore.clearAll();
      const trackers=[...document.querySelectorAll('.exerciseTracker')];
      const state = {};
      trackers.forEach(tracker => {
        (tracker.dataset.seriesKeys || '').trim().split(/\\s+/).filter(Boolean).forEach(seriesKey => { state[seriesKey] = true; });
      });
      const now = Date.now();
      state.__timing = { sessionStartedAt: now - 60000, sessionEndedAt: now, sessionEndReason:'complete', warmup:{phase:'done'}, exercises: {} };
      await window.TrainingProgressStore.capture({routineId,state,totalExercises:trackers.length,totalSeries:Object.keys(state).filter(key=>/^e\\d+s\\d+$/.test(key)).length});
    }""", routine_id)
    page.reload(wait_until="networkidle")
    page.wait_for_function("document.querySelector('#summaryActivityStatus')?.dataset.activity === 'complete'")
    page.wait_for_function("expected => window.gymratikMascotVariant === expected", arg=variant)
    assert_mascot(page, variant, "celebration")
    page.wait_for_timeout(100)
    page.wait_for_function("window.__gymratikCountObserved === true")
    page.wait_for_function("window.__gymratikCountChanged === true")
    count_up_start = page.locator("#sessionRecapSets").evaluate("node => ({value:node.getAttribute('aria-label'), active:node.classList.contains('isCounting')})")
    set_totals = [int(value) for value in re.findall(r"\d+", count_up_start["value"] or "")]
    if len(set_totals) != 2 or set_totals[0] != set_totals[1]:
        context.close()
        raise AssertionError(f"{name}: las métricas del resumen no iniciaron el conteo animado: {count_up_start}")
    page.locator("#sessionMuscleMap").scroll_into_view_if_needed()
    page.wait_for_function("[...document.querySelectorAll('#sessionMuscleMap img')].length === 2 && [...document.querySelectorAll('#sessionMuscleMap img')].every(image => image.complete && image.naturalWidth > 0)")
    page.wait_for_function("[...document.querySelectorAll('#sessionRecap .isCounting')].length === 0 && [...document.querySelectorAll('#sessionRecap .sessionRecapMetric dd, #sessionRingPercent, #sessionRecap .sessionMuscleRowCount')].every(node => !node.getAttribute('aria-label') || node.textContent === node.getAttribute('aria-label'))")
    recap_graphs = page.locator("#sessionRecap").evaluate("element => ({percent: element.querySelector('#sessionRingPercent')?.textContent, ringLabel: element.querySelector('#sessionProgressRing')?.getAttribute('aria-label'), milestoneTitle: element.querySelector('#sessionMilestoneTitle')?.textContent, milestoneDetail: element.querySelector('#sessionMilestoneDetail')?.textContent, milestoneVisible: getComputedStyle(element.querySelector('#sessionMilestone')).display !== 'none', muscleRows: element.querySelectorAll('.sessionMuscleRow').length, anatomyImages: [...element.querySelectorAll('#sessionMuscleMap img')].map(image => ({src: image.getAttribute('src'), animation: getComputedStyle(image).animationName})), completeBars: [...element.querySelectorAll('.sessionMuscleBar')].every(bar => bar.getAttribute('aria-valuenow') === bar.getAttribute('aria-valuemax'))})")
    if recap_graphs["percent"] != "100%" or "series confirmadas" not in (recap_graphs["ringLabel"] or "") or recap_graphs["milestoneTitle"] != "¡Meta cumplida!" or not recap_graphs["milestoneVisible"] or "series" not in (recap_graphs["milestoneDetail"] or "") or "ejercicios completados" not in (recap_graphs["milestoneDetail"] or "") or recap_graphs["muscleRows"] < 1 or len(recap_graphs["anatomyImages"]) != 2 or not recap_graphs["completeBars"] or any("musculos_generados/" not in image["src"] or image["animation"] != "muscleGrowthPulse" for image in recap_graphs["anatomyImages"]):
        context.close()
        raise AssertionError(f"{name}: faltan ilustraciones anatómicas cargadas, barras completas o progreso: {recap_graphs}")
    page.emulate_media(reduced_motion="reduce")
    page.locator("#sessionCompletionPanel").evaluate("element => element.classList.add('sessionCelebrating')")
    reduced_celebration_motion = page.locator("#sessionCompletionPanel").evaluate("element => ({panel:getComputedStyle(element).animationName, milestone:getComputedStyle(element.querySelector('#sessionMilestone')).animationName})")
    if reduced_celebration_motion["panel"] != "none" or reduced_celebration_motion["milestone"] != "none":
        context.close()
        raise AssertionError(f"{name}: el resumen final ignora movimiento reducido: {reduced_celebration_motion}")
    reduced_motion_state = page.locator("#sessionMuscleMap").evaluate("element => [...element.querySelectorAll('img')].map(image => ({animation: getComputedStyle(image).animationName, willChange: getComputedStyle(image).willChange, glow: getComputedStyle(image.parentElement, '::after').animationName}))")
    if any(image["animation"] != "none" or image["willChange"] != "auto" or image["glow"] != "none" for image in reduced_motion_state):
        context.close()
        raise AssertionError(f"{name}: las ilustraciones musculares ignoran movimiento reducido: {reduced_motion_state}")
    page.emulate_media(reduced_motion="no-preference")
    page.wait_for_function("expected => { const image=document.querySelector('#summaryActivityMascot'); return image?.classList.contains('hasActivityMotion') && image.getAttribute('src')?.endsWith(expected+'-activity-celebration-50fps.webp'); }", arg=variant)
    if page.locator(".exerciseTimerChip[data-kind^='active-']").count() != 0:
        context.close()
        raise AssertionError(f"{name}: quedó animado un cronómetro de serie/descanso tras completar la rutina")
    effects = page.locator(".summaryMascotWrap").evaluate("element => { const mascot=element.querySelector('#summaryActivityMascot'); return {before:getComputedStyle(element,'::before').content,after:getComputedStyle(element,'::after').content,motion:getComputedStyle(mascot).animationName,animatedAsset:mascot.classList.contains('hasActivityMotion'),src:mascot.getAttribute('src'),requestedSrc:mascot.dataset.requestedSrc,loadedSrc:mascot.dataset.loadedSrc,complete:mascot.complete,naturalWidth:mascot.naturalWidth,label:document.querySelector('#summaryActivityLabel')?.textContent}; }")
    if effects["motion"] != "none" or not effects["animatedAsset"] or not effects["src"].endswith(f"{variant}-activity-celebration-50fps.webp") or effects["before"] in ("none", "normal") or effects["after"] in ("none", "normal") or effects["label"] != "Rutina completada":
        context.close()
        raise AssertionError(f"{name}: no se mostró la celebración completa: {effects}")
    if not page.locator("#summaryActivityMascot").is_visible():
        context.close()
        raise AssertionError(f"{name}: la mascota de celebración desapareció del resumen")
    sound_toggle = page.locator("#soundToggle")
    haptics_toggle = page.locator("#hapticsToggle")
    if sound_toggle.get_attribute("aria-pressed") != "true" or haptics_toggle.get_attribute("aria-pressed") != "true":
        context.close()
        raise AssertionError(f"{name}: las preferencias iniciales de sonido/vibración no están activadas")
    click_control(sound_toggle)
    click_control(haptics_toggle)
    if sound_toggle.get_attribute("aria-pressed") != "false" or haptics_toggle.get_attribute("aria-pressed") != "false":
        context.close()
        raise AssertionError(f"{name}: no se pudieron desactivar sonido y vibración")
    preference_keys = page.evaluate("key => ({sound: localStorage.getItem(key), haptics: localStorage.getItem('gymratik-haptics-v1')})", f"fitlovers-day{name.split('_')[2]}-sound-v1")
    if preference_keys["sound"] != "off" or preference_keys["haptics"] != "off":
        context.close()
        raise AssertionError(f"{name}: la preferencia de vibración no se guardó: {preference_keys}")
    page.reload(wait_until="networkidle")
    page.wait_for_function("document.querySelector('#summaryActivityStatus')?.dataset.activity === 'complete'")
    if page.locator("#soundToggle").get_attribute("aria-pressed") != "false" or page.locator("#hapticsToggle").get_attribute("aria-pressed") != "false":
        context.close()
        raise AssertionError(f"{name}: las preferencias de sonido/vibración no sobrevivieron a la recarga")
    assert_animation_changes(page, page.locator("#summaryActivityMascot"))
    page.evaluate("() => window.scrollTo({top:0,behavior:'instant'})")
    page.wait_for_timeout(250)
    capture_visual(page, f"day-{name.split('_')[2]}-celebration-mobile.png")
    context.close()
    return {"completedSessionCelebration": True, "mascotAnimation": "secuencia WebP de celebración a 50 fps", "soundAndHapticsPreferencesPersist": True}


def validate_installed_offline_package(browser) -> dict:
    """Install the generated worker, then render every routine with network off."""
    context = browser.new_context(
        viewport={"width": 412, "height": 915},
        device_scale_factor=2,
        is_mobile=True,
        has_touch=True,
        service_workers="allow",
    )
    context.add_init_script(
        "sessionStorage.setItem('gymratik-install-confirmed-v1', 'true');"
        "localStorage.setItem('gymratik-network-preference-v2', 'always');"
    )
    service_worker_logs = []
    page_console = []
    devtools_worker_events = []
    def collect_worker_logs(worker) -> None:
        worker.on("console", lambda message: service_worker_logs.append(message.text))
    context.on("serviceworker", collect_worker_logs)
    page = context.new_page()
    page.on("console", lambda message: page_console.append({"type": message.type, "text": message.text[:500]}))
    devtools = context.new_cdp_session(page)
    devtools.on("ServiceWorker.workerErrorReported", lambda event: devtools_worker_events.append({"event": "error", **event}))
    devtools.on("ServiceWorker.workerVersionUpdated", lambda event: devtools_worker_events.append({"event": "version", **event}))
    devtools.send("ServiceWorker.enable")
    offline_page_errors = []
    offline_failed_requests = []
    offline_cancelled_requests = []
    offline_bad_responses = []
    origin = f"http://127.0.0.1:{PORT}/"
    page.on("pageerror", lambda error: offline_page_errors.append(str(error)))

    def record_failed_request(request) -> None:
        if request.url.startswith(origin):
            failure = request.failure or "fallo sin detalle"
            record = {"url": request.url, "failure": failure}
            if "ERR_ABORTED" in failure:
                offline_cancelled_requests.append(record)
            else:
                offline_failed_requests.append(record)

    def record_bad_response(response) -> None:
        if response.status >= 400 and response.url.startswith(origin):
            offline_bad_responses.append({"url": response.url, "status": response.status})

    page.on("requestfailed", record_failed_request)
    page.on("response", record_bad_response)
    expected_cache_name = service_worker_cache_name((ROOT / "sw.js").read_text(encoding="utf-8"))
    print("Sintético: abriendo portada para instalar el precache offline", flush=True)
    page.goto(f"http://127.0.0.1:{PORT}/", wait_until="domcontentloaded")
    print("Sintético: portada cargada; esperando marcador de precache completo", flush=True)
    page.wait_for_function(
        "async cacheName => { const cache = await caches.open(cacheName); "
        "return Boolean(await cache.match(new URL('./__gymratik_complete__', location.origin + '/').href)); }",
        arg=expected_cache_name,
        timeout=120_000,
    )
    print("Sintético: precache completo; esperando control del service worker", flush=True)
    page.evaluate("""() => {
      const events = window.__gymratikWorkerLifecycle = [];
      const describe = worker => worker ? {state: worker.state, scriptURL: worker.scriptURL} : null;
      const watch = (worker, label) => {
        if (!worker) return;
        events.push({event: 'observed', label, worker: describe(worker)});
        worker.addEventListener('statechange', () => events.push({event: 'statechange', label, worker: describe(worker), at: Date.now()}));
      };
      navigator.serviceWorker.addEventListener('controllerchange', () => events.push({event: 'controllerchange', at: Date.now()}));
      navigator.serviceWorker.getRegistration('./').then(registration => {
        events.push({event: 'registration', present: Boolean(registration), at: Date.now()});
        if (!registration) return;
        watch(registration.installing, 'installing');
        watch(registration.waiting, 'waiting');
        watch(registration.active, 'active');
        registration.addEventListener('updatefound', () => watch(registration.installing, 'updatefound'));
      });
    }""")
    registration_snapshot = page.evaluate("""async () => {
      const rows = await navigator.serviceWorker.getRegistrations();
      const describe = worker => worker ? {state:worker.state, scriptURL:worker.scriptURL} : null;
      return {url:location.href, registrations:rows.map(row=>({scope:row.scope,active:describe(row.active),waiting:describe(row.waiting),installing:describe(row.installing)})), controller:describe(navigator.serviceWorker.controller)};
    }""")
    print(f"Sintético: estado de registro {registration_snapshot}", flush=True)
    try:
        page.wait_for_function("navigator.serviceWorker.controller !== null", timeout=30_000)
    except Exception as error:
        worker_state = page.evaluate("""async () => {
          const registration = await navigator.serviceWorker.getRegistration('./');
          const describe = worker => worker ? {state:worker.state, scriptURL:worker.scriptURL} : null;
          const cacheNames = await caches.keys();
          const marker = await caches.open("CACHE_NAME_PLACEHOLDER").then(cache=>cache.match(new URL('./__gymratik_complete__', location.origin + '/'))).then(Boolean).catch(error=>String(error));
          return {controller:describe(navigator.serviceWorker.controller), active:describe(registration?.active), waiting:describe(registration?.waiting), installing:describe(registration?.installing), registrations:await navigator.serviceWorker.getRegistrations().then(rows=>rows.map(row=>({scope:row.scope,active:describe(row.active),waiting:describe(row.waiting),installing:describe(row.installing)}))), caches:cacheNames, expectedCacheMarker:marker, online:navigator.onLine, splash:document.querySelector('#splashNetworkState')?.textContent};
        }""".replace("CACHE_NAME_PLACEHOLDER", expected_cache_name))
        worker_state["pageErrors"] = offline_page_errors
        worker_state["failedRequests"] = offline_failed_requests
        worker_state["serviceWorkerLogs"] = service_worker_logs
        worker_state["pageConsole"] = page_console[-30:]
        worker_state["lifecycleEvents"] = page.evaluate("window.__gymratikWorkerLifecycle || []")
        worker_state["devtoolsWorkerEvents"] = devtools_worker_events[-50:]
        raise AssertionError(f"Service worker no tomó control tras completar precache; estado={worker_state}") from error
    expected_precache = build_precache()
    cache_summary = page.evaluate(
        "async ({expected, cacheName}) => { const names = (await caches.keys()).filter(name => name.startsWith('entrenamiento-pwa-')); "
        "const cache = await caches.open(cacheName); "
        "const missing = []; for (const path of expected) { "
        "if (!await cache.match(new URL(path, location.origin + '/').href)) missing.push(path); } "
        "return {names, cacheName, entries: (await cache.keys()).length, expected: expected.length, missing}; }",
        {"expected": expected_precache, "cacheName": expected_cache_name},
    )
    if expected_cache_name not in cache_summary["names"] or cache_summary["missing"]:
        raise AssertionError(f"El paquete instalado no contiene todo el precache: {cache_summary}")

    context.set_offline(True)
    page.goto(origin, wait_until="domcontentloaded")
    manifest_icons = page.evaluate(
        """async () => {
          const response = await fetch('./manifest.webmanifest');
          if (!response.ok) throw new Error(`manifest offline HTTP ${response.status}`);
          const manifest = await response.json();
          return await Promise.all(manifest.icons.map(async icon => {
            const image = new Image();
            image.src = new URL(icon.src, location.href).href;
            await image.decode();
            return {src: icon.src, declared: icon.sizes, width: image.naturalWidth, height: image.naturalHeight};
          }));
        }"""
    )
    for icon in manifest_icons:
        if icon["declared"] != f'{icon["width"]}x{icon["height"]}' or icon["width"] != icon["height"]:
            raise AssertionError(f"Icono PWA incorrecto o no decodificable sin conexión: {icon}")
    if {icon["width"] for icon in manifest_icons} != {192, 512}:
        raise AssertionError(f"Se esperan iconos instalables de 192 y 512 px: {manifest_icons}")
    portrait_urls = sorted(quote_portrait_resources())
    if not set(portrait_urls) <= set(expected_precache):
        raise AssertionError(f"Hay retratos de frases fuera del precache: {portrait_urls}")
    portrait_audit = page.evaluate("""async paths => {
      const failures=[];
      for(const path of paths){
        try{const response=await fetch(path);if(!response.ok)throw new Error(`HTTP ${response.status}`);const bitmap=await createImageBitmap(await response.blob());if(bitmap.width<80||bitmap.height<80)throw new Error(`dimensión ${bitmap.width}x${bitmap.height}`);bitmap.close();}
        catch(error){failures.push({path,error:String(error)});}
      }
      return {count:paths.length,failures};
    }""", portrait_urls)
    if portrait_audit["count"] != len(portrait_urls) or portrait_audit["failures"]:
        raise AssertionError(f"Retratos de citas no decodificables sin conexión: {portrait_audit}")
    offline_results = []
    for name, _sex, _variant in ROUTINES:
        page.goto(f"{origin}data/rutinas_autocontenidas/canonicas/{quote(name)}", wait_until="domcontentloaded")
        page.wait_for_load_state("networkidle")
        if not page.evaluate("Boolean(navigator.serviceWorker.controller)"):
            raise AssertionError(f"{name}: documento abierto sin estar controlado por el service worker")
        inventory = assert_image_inventory(page, name)
        resource_quality = assert_visual_resource_quality(page, name)
        offline_results.append({"routine": name, **inventory, "resourceQuality": resource_quality})
        offline_gif = page.locator(".routineExerciseGif:visible").first
        if offline_gif.count() == 0:
            offline_gif = page.locator('img[src*="/videos/"]:visible,img[data-battery-motion-src*="/videos/"]:visible').first
        if offline_gif.count() == 0:
            raise AssertionError(f"{name}: no se encontró un GIF visible para validar sin conexión")
        offline_gif.scroll_into_view_if_needed()
        assert_animation_changes(page, offline_gif)
    # Usa una ruta profunda no precacheada: las rutas canónicas sí existen en
    # Cache API y deben continuar abriendo su rutina, no sustituirse por portada.
    deep_link = f"{origin}offline/deep-link.html?e2e=offline-fallback"
    page.goto(deep_link, wait_until="domcontentloaded")
    page.wait_for_load_state("networkidle")
    page.wait_for_function("!document.documentElement.classList.contains('gymratik-loading')", timeout=10_000)
    fallback_heading = page.locator("#pageTitle").inner_text().strip()
    base_href = page.locator("base").get_attribute("href")
    fallback_inventory = assert_image_inventory(page, "respaldo offline desde ruta profunda")
    if fallback_heading != "Empieza a tu ritmo." or base_href != origin:
        raise AssertionError(f"El respaldo offline no fija la raíz de la PWA: heading={fallback_heading!r}, base={base_href!r}")
    capture_visual(page, "offline-deep-link-fallback-home.png")
    offline_results.append({"routine": "respaldo offline desde ruta profunda", **fallback_inventory, "base": base_href})
    runtime_failures = {
        "pageErrors": offline_page_errors,
        "failedRequiredRequests": offline_failed_requests,
        "badRequiredResponses": offline_bad_responses,
    }
    if any(runtime_failures.values()):
        raise AssertionError(f"Fallos de recursos/runtime en el paquete offline: {runtime_failures}")
    context.close()
    return {"cache": cache_summary, "manifestIcons": manifest_icons, "offlineRoutines": offline_results, "runtime": {**runtime_failures, "cancelledSupersededRequests": offline_cancelled_requests}}


def validate_responsive_layout(browser) -> dict:
    """Comprueba desbordamientos, controles y solapamiento con el resumen en tamaños móviles."""
    results = []
    suspicious_load = None
    for name, _sex, _variant in ROUTINES:
        for width, height in RESPONSIVE_VIEWPORTS:
            context = browser.new_context(
                viewport={"width": width, "height": height},
                device_scale_factor=2 if width < 640 else 1,
                is_mobile=True,
                has_touch=True,
            )
            context.add_init_script("sessionStorage.setItem('gymratik-install-confirmed-v1', 'true')")
            page = context.new_page()
            page_errors = []
            page.on("pageerror", lambda error: page_errors.append(str(error)))
            install_test_clock(page)
            page.goto(f"http://127.0.0.1:{PORT}/data/rutinas_autocontenidas/canonicas/{quote(name)}", wait_until="networkidle")
            page.wait_for_function("() => [...document.querySelectorAll('link[rel=stylesheet]')].every(link => link.sheet)")
            advance_test_clock(page, 1_000)
            try:
                page.locator(".performanceEntry").first.wait_for(state="visible")
            except Exception as error:
                diagnosis = page.evaluate("""() => ({title:document.title,readyState:document.readyState,bodyText:document.body.innerText.slice(0,500),cards:document.querySelectorAll('article.card').length,entries:document.querySelectorAll('.performanceEntry').length,loading:document.documentElement.className})""")
                raise AssertionError(f"{name} {width}x{height}: no aparece el control de carga; pageErrors={page_errors}, estado={diagnosis}") from error
            page.evaluate("async () => { await document.fonts.ready; }")
            advance_test_clock(page, 100)
            layout = page.evaluate("""() => {
              const rect = element => { const r = element.getBoundingClientRect(); return {left:r.left,right:r.right,top:r.top,bottom:r.bottom,width:r.width,height:r.height}; };
              const entry = document.querySelector('.performanceEntry');
              const controls = [...entry.querySelectorAll('button,input,select,[role=button]')].map(rect);
              const offenders = [...document.body.querySelectorAll('*')].map(element => ({element,box:rect(element),scrollWidth:element.scrollWidth,clientWidth:element.clientWidth})).filter(item => item.box.right>innerWidth+1 || item.box.left < -1 || item.scrollWidth>item.clientWidth+2).slice(0,30).map(item => ({tag:item.element.tagName,id:item.element.id,className:String(item.element.className).slice(0,100),box:item.box,scrollWidth:item.scrollWidth,clientWidth:item.clientWidth}));
              const edgeOverflow=[...document.body.querySelectorAll('*')].map(element=>({element,box:rect(element)})).filter(item=>item.box.right>innerWidth+1||item.box.left < -1).slice(0,30).map(item=>({tag:item.element.tagName,id:item.element.id,className:String(item.element.className).slice(0,100),box:item.box}));
              const card=entry.closest('.card');
              const ancestry=[]; for(let node=entry;node&&node!==card;node=node.parentElement){const s=getComputedStyle(node);ancestry.push({tag:node.tagName,className:String(node.className),box:rect(node),display:s.display,gridColumns:s.gridTemplateColumns,overflow:s.overflow});}
              const responsiveElements=[...document.querySelectorAll('.page,.hero,.hero>div,.heroMeta,.heroDetails,.muscleDayGrid,.muscleDayItem,.muscleDayVisual,.performanceFieldTitleRow,.performanceFieldLabel')].slice(0,22).map(element=>{const s=getComputedStyle(element);return {className:String(element.className).slice(0,60),box:rect(element),scrollWidth:element.scrollWidth,clientWidth:element.clientWidth,display:s.display,gridColumns:s.gridTemplateColumns,minWidth:s.minWidth,overflow:s.overflow,text:(element.innerText||'').trim().replace(/\\s+/g,' ').slice(0,70)}});
              const homeLink=document.querySelector('.routine-home-link'), eyebrow=document.querySelector('.hero .eyebrow');
              const headerGap=homeLink&&eyebrow?eyebrow.getBoundingClientRect().top-homeLink.getBoundingClientRect().bottom:null;
              const contextDisclosure=document.querySelector('.routineContextDisclosure');
              return {viewport:{width:innerWidth,height:innerHeight},documentWidth:document.documentElement.scrollWidth,bodyWidth:document.body.scrollWidth,entry:rect(entry),card:rect(card),cardGrid:getComputedStyle(card).gridTemplateColumns,cardChildren:[...card.children].map(child=>({className:String(child.className),box:rect(child),gridColumn:getComputedStyle(child).gridColumn,order:getComputedStyle(child).order})),contextDisclosure:contextDisclosure?{native:contextDisclosure.tagName==='DETAILS',open:contextDisclosure.open,summary:contextDisclosure.querySelector('summary')?.innerText.trim()}:null,headerGap,ancestry,controls,offenders,edgeOverflow,responsiveElements};
            }""")
            if not layout["contextDisclosure"] or not layout["contextDisclosure"]["native"] or layout["contextDisclosure"]["open"] or not layout["contextDisclosure"]["summary"]:
                raise AssertionError(f"{name} {width}x{height}: el contexto debe ser un desplegable nativo, rotulado y cerrado al entrar")
            card_orders = {child["className"]: child["order"] for child in layout["cardChildren"]}
            if width <= 820 and not (card_orders.get("meta") == "1" and card_orders.get("visual") == "2" and card_orders.get("coach") == "3"):
                raise AssertionError(f"{name} {width}x{height}: la referencia debe seguir al encabezado y preceder al registro en móvil: {card_orders}")
            if width > 820 and any(card_orders.get(section) != "0" for section in ("meta", "visual", "coach")):
                raise AssertionError(f"{name} {width}x{height}: el orden de escritorio debe permanecer intacto: {card_orders}")
            disclosure_summary = page.locator(".routineContextDisclosure > summary")
            disclosure_summary.focus()
            page.keyboard.press("Enter")
            if page.locator(".routineContextDisclosure").get_attribute("open") is None:
                raise AssertionError(f"{name} {width}x{height}: Enter no expande el contexto")
            context_columns = page.locator(".routineContextBody").evaluate("element => getComputedStyle(element).gridTemplateColumns.split(/\\s+/).filter(Boolean).length")
            expected_columns = 1 if width <= 680 else 2
            if context_columns != expected_columns:
                raise AssertionError(f"{name} {width}x{height}: columnas del contexto esperado={expected_columns}, observado={context_columns}")
            page.keyboard.press("Enter")
            visual_audit = page.evaluate("""() => {
              const techniqueAccordions=[...document.querySelectorAll('article.card details.techAccordion')];
              const accordionsCollapsedByDefault=techniqueAccordions.every(details=>!details.open);
              const hiddenWhenCollapsed=details=>{const section=details.querySelector('.techSteps,.techniqueSteps');return Boolean(section&&getComputedStyle(section).display==='none'&&section.getBoundingClientRect().height===0)};
              const collapsedContentHiddenByDefault=techniqueAccordions.length>0&&techniqueAccordions.every(hiddenWhenCollapsed);
              if(techniqueAccordions[0]) techniqueAccordions[0].querySelector('summary')?.click();
              const accordionTapWorks=Boolean(techniqueAccordions[0]?.open);
              techniqueAccordions.forEach(details=>{details.open=true});
              const visible = element => { const box=element.getBoundingClientRect(), style=getComputedStyle(element); return box.width>0&&box.height>0&&style.display!=='none'&&style.visibility!=='hidden'&&Number(style.opacity)!==0; };
              const box = element => { const r=element.getBoundingClientRect(); return {left:r.left,right:r.right,top:r.top,bottom:r.bottom,width:r.width,height:r.height}; };
              const positioned = [...document.querySelectorAll('article.card,.performanceEntry,.exerciseTracker,.warmupSteps,.warmupVisual,.muscleDayGrid,#summaryToggle,#floatingSessionSummary')].filter(visible).map(element=>({tag:element.tagName,id:element.id,className:String(element.className).slice(0,90),box:box(element)}));
              const controls = [...document.querySelectorAll('button:not([hidden]),input:not([hidden]),select:not([hidden]),[role=button]:not([hidden])')].filter(visible).map(element=>({tag:element.tagName,id:element.id,className:String(element.className).slice(0,80),label:(element.getAttribute('aria-label')||element.innerText||element.getAttribute('title')||'').trim().slice(0,80),box:box(element)}));
              const textSelector = '.exTitle,.zone,.coachHeader,.techStepTitle,.techStepText,.phaseLabel,.source,.performanceFieldTitle,.metricLabel,.metricVal,.warmupIndex,.warmupHead h2,.warmupCopy h3,.warmupCopy p,.warmupInstructions,.warmupMediaLabel';
              const text = [...document.querySelectorAll(textSelector)].filter(visible).map(element=>{const s=getComputedStyle(element);return {tag:element.tagName,className:String(element.className).slice(0,70),text:(element.innerText||element.textContent||'').trim().replace(/\\s+/g,' ').slice(0,100),box:box(element),scrollWidth:element.scrollWidth,clientWidth:element.clientWidth,scrollHeight:element.scrollHeight,clientHeight:element.clientHeight,overflowX:s.overflowX,overflowY:s.overflowY,textOverflow:s.textOverflow,lineClamp:s.webkitLineClamp};});
              const clippedText = text.filter(item => (item.scrollWidth>item.clientWidth+2 && ['hidden','clip'].includes(item.overflowX) && item.textOverflow!=='ellipsis') || (item.scrollHeight>item.clientHeight+2 && ['hidden','clip'].includes(item.overflowY) && item.lineClamp==='none'));
              const offscreen = positioned.filter(item=>item.box.left < -1 || item.box.right > innerWidth+1);
              const clippedControls = controls.filter(item=>item.box.left < -1 || item.box.right > innerWidth+1 || item.box.width<32 || item.box.height<32);
              const missingExerciseParts = [...document.querySelectorAll('article.card[data-exercise-index]')].map(card=>{const technique=card.querySelector('.techSteps,.techniqueSteps');return {exercise:card.dataset.exerciseIndex,title:card.querySelector('.exTitle')?.textContent.trim()||'',technique:Boolean(technique?.innerText.trim()),techniqueCharacters:technique?.innerText.trim().length||0,cta:card.querySelectorAll('.completeSetButton').length,reps:card.querySelectorAll('input.performanceReps').length,load:card.querySelectorAll('input.performanceLoad').length,progress:card.querySelectorAll('.seriesProgressSegment').length};}).filter(item=>!item.title||!item.technique||item.cta!==1||item.reps!==1||item.load!==1||item.progress===0);
              const detachedTechniqueSections=[...document.querySelectorAll('.techSteps,.techniqueSteps')].filter(section=>!section.closest('article.card')).map(section=>({text:(section.innerText||'').trim().slice(0,90),parent:section.parentElement?.tagName+'.'+String(section.parentElement?.className||''),grandparent:section.parentElement?.parentElement?.tagName+'.'+String(section.parentElement?.parentElement?.className||'')}));
              const allExerciseCards=[...document.querySelectorAll('article.card[data-exercise-index]')];
              const cardTopology={total:allExerciseCards.length,insideRoutineGrid:document.querySelectorAll('main.cards>article.card[data-exercise-index]').length,detached:allExerciseCards.filter(card=>card.parentElement!==document.querySelector('main.cards')).map(card=>card.dataset.exerciseIndex)};
              const expandedTechniqueVisible=techniqueAccordions.length>0&&techniqueAccordions.every(details=>{const section=details.querySelector('.techSteps,.techniqueSteps');return Boolean(section&&visible(section)&&section.textContent.trim().length>0)});
              techniqueAccordions.forEach(details=>{details.open=false});
              const collapsedContentHiddenAfterClose=techniqueAccordions.length>0&&techniqueAccordions.every(hiddenWhenCollapsed);
              return {positioned:positioned.length,controls:controls.length,textNodes:text.length,offscreen,clippedText,clippedControls,missingExerciseParts,detachedTechniqueSections,cardTopology,accordions:{count:techniqueAccordions.length,collapsedByDefault:accordionsCollapsedByDefault,contentHiddenByDefault:collapsedContentHiddenByDefault,tapWorks:accordionTapWorks,expandedTechniqueVisible,contentHiddenAfterClose:collapsedContentHiddenAfterClose}};
            }""")
            if layout["documentWidth"] > width:
                raise AssertionError(f"{name} {width}x{height}: el documento permite desplazamiento horizontal: ancho={layout['documentWidth']}, viewport={width}, bordes={layout['edgeOverflow']}, elementosConOverflow={layout['offenders']}")
            if layout["headerGap"] is None or layout["headerGap"] < 8:
                raise AssertionError(f"{name} {width}x{height}: el botón Portada invade o queda demasiado cerca de la etiqueta del encabezado: separación={layout['headerGap']} px")
            if layout["entry"]["left"] < -1 or layout["entry"]["right"] > width + 1:
                raise AssertionError(f"{name} {width}x{height}: zona de registro fuera del viewport: {layout['entry']}")
            if any(control["left"] < -1 or control["right"] > width + 1 for control in layout["controls"]):
                raise AssertionError(f"{name} {width}x{height}: control recortado horizontalmente: {layout['controls']}")
            if visual_audit["offscreen"] or visual_audit["clippedText"] or visual_audit["clippedControls"] or visual_audit["missingExerciseParts"] or visual_audit["detachedTechniqueSections"] or visual_audit["cardTopology"]["total"] != visual_audit["cardTopology"]["insideRoutineGrid"] or visual_audit["accordions"]["count"] != visual_audit["cardTopology"]["total"] or not visual_audit["accordions"]["collapsedByDefault"] or not visual_audit["accordions"]["contentHiddenByDefault"] or not visual_audit["accordions"]["tapWorks"] or not visual_audit["accordions"]["expandedTechniqueVisible"] or not visual_audit["accordions"]["contentHiddenAfterClose"]:
                raise AssertionError(f"{name} {width}x{height}: auditoría de geometría visual falló: {visual_audit}")
            if width <= 640:
                mobile_clearance = page.evaluate("""() => {
                  const page=document.querySelector('.page');
                  const summary=document.querySelector('#floatingSessionSummary');
                  const firstCard=document.querySelector('main.cards article.card');
                  return {
                    summaryHeight:summary?.getBoundingClientRect().height || 0,
                    pageBottomPadding:parseFloat(getComputedStyle(page).paddingBottom) || 0,
                    zoneDisplay:firstCard ? getComputedStyle(firstCard.querySelector('.zone')).display : 'missing',
                    chipRowDisplay:firstCard ? getComputedStyle(firstCard.querySelector('.chipRow')).display : 'missing'
                  };
                }""")
                if mobile_clearance["pageBottomPadding"] < mobile_clearance["summaryHeight"] + 12 or mobile_clearance["zoneDisplay"] == "none" or mobile_clearance["chipRowDisplay"] != "none":
                    raise AssertionError(f"{name} {width}x{height}: la barra invade el espacio desplazable o las etiquetas del ejercicio no se leen como zona única: {mobile_clearance}")
                phase_layout = page.locator("main.cards article.card .phaseRow").first.evaluate("""row => {
                  const rect = element => { const r=element.getBoundingClientRect(); return {left:r.left,right:r.right,top:r.top,bottom:r.bottom,width:r.width}; };
                  return {row:rect(row),start:rect(row.querySelector(':scope > .phaseCol')),arrow:rect(row.querySelector(':scope > .swap')),end:rect([...row.querySelectorAll(':scope > .phaseCol')][1])};
                }""")
                if phase_layout["start"]["width"] < phase_layout["row"]["width"] * .9 or phase_layout["end"]["width"] < phase_layout["row"]["width"] * .9 or phase_layout["start"]["bottom"] > phase_layout["arrow"]["top"] + 1 or phase_layout["arrow"]["bottom"] > phase_layout["end"]["top"] + 1:
                    raise AssertionError(f"{name} {width}x{height}: inicio, flecha y final deben ocupar filas legibles en móvil: {phase_layout}")

            overlap = None
            summary_visible_rows = None
            if width <= 640:
                warmup = page.locator("#warmupAction")
                warmup.scroll_into_view_if_needed()
                click_control(warmup)
                advance_test_clock(page, 16_000)
                complete_cardio_minimum(page, warmup, name)
                button = page.locator("article.card[data-exercise-index]").first.locator(".completeSetButton")
                button.scroll_into_view_if_needed()
                first_card = page.locator("article.card[data-exercise-index]").first
                select_valid_performance(first_card)
                click_control(button)  # inicia aproximación
                advance_test_clock(page, 20_000)
                click_control(button)  # registra aproximación
                dispatch_touch_hold(page, button, 5_150, virtual_clock=True)
                if page.locator("#summaryActivityStatus").get_attribute("data-activity") != "preparing":
                    state = page.evaluate("""async () => { const day=location.pathname.match(/Rutina_Dia_(\\d+)/)?.[1]||'1'; const routine=await window.TrainingProgressStore.getRoutineState(`day${day}`)||{}; return {activity:document.querySelector('#summaryActivityStatus')?.dataset.activity,
                      activityText:document.querySelector('#summaryActivityStatus')?.innerText,
                      button:[...document.querySelectorAll('.completeSetButton')].slice(0,2).map(element=>({text:element.innerText,
                        className:element.className,connected:element.isConnected,hidden:element.hidden,disabled:element.disabled})),
                      warmup:document.querySelector('#warmupAction')?.innerText,
                      timers:routine.__timing}; }""")
                    raise AssertionError(f"{name} {width}x{height}: omitir descanso de aproximación no inició la preparación: {state}")
                advance_test_clock(page, 16_000)
                summary = page.locator("#floatingSessionSummary")
                if page.locator("#summaryToggle").get_attribute("aria-expanded") != "true":
                    click_control(page.locator("#summaryToggle"))
                button.scroll_into_view_if_needed()
                overlap = page.evaluate("""() => {
                  const button = document.querySelector('.completeSetButton');
                  const panel = document.querySelector('#floatingSessionSummary');
                  const a = button.getBoundingClientRect(), b = panel.getBoundingClientRect();
                  return {button:{left:a.left,right:a.right,top:a.top,bottom:a.bottom},panel:{left:b.left,right:b.right,top:b.top,bottom:b.bottom},intersects:a.left<b.right&&a.right>b.left&&a.top<b.bottom&&a.bottom>b.top};
                }""")
                if overlap["intersects"]:
                    raise AssertionError(f"{name} {width}x{height}: resumen flotante tapa el botón de acción: {overlap}")
                summary_visible_rows = summary.locator(".sessionSummaryList").evaluate("element => {const bounds=element.getBoundingClientRect(),panel=document.querySelector('#floatingSessionSummary'),toggle=document.querySelector('#summaryToggle'),body=document.querySelector('#summaryBody');const rect=node=>{const r=node.getBoundingClientRect();return {top:r.top,bottom:r.bottom,height:r.height}};const rows=[...element.querySelectorAll('.summaryExercise')].map(row=>{const r=row.getBoundingClientRect();return {top:r.top,bottom:r.bottom}});return {viewport:[innerWidth,innerHeight],visible:rows.filter(row=>row.top>=bounds.top-1&&row.bottom<=bounds.bottom+1).length,clientHeight:element.clientHeight,scrollHeight:element.scrollHeight,panel:rect(panel),panelMax:getComputedStyle(panel).maxHeight,toggleExpanded:toggle?.getAttribute('aria-expanded'),adjacentBody:toggle?.nextElementSibling===body,matchingBodies:[...toggle.parentElement.children].filter(node=>node===body).length,body:rect(body),bodyDisplay:getComputedStyle(body).display,totalsDisplay:getComputedStyle(body.querySelector('.summaryTotals')).display,statusDisplay:getComputedStyle(body.querySelector('.summaryActivityStatus')).display,timeDisplay:getComputedStyle(body.querySelector('#summaryElapsed')).display,bodyChildren:[...body.children].map(node=>({className:node.className,box:rect(node),flex:getComputedStyle(node).flex,minHeight:getComputedStyle(node).minHeight,display:getComputedStyle(node).display,position:getComputedStyle(node).position})),rows};}")
                if summary_visible_rows["visible"] != 3:
                    raise AssertionError(f"{name} {width}x{height}: el resumen flotante no deja exactamente tres ejercicios visibles: {summary_visible_rows}")
            if SCREENSHOT_DIR is not None and width in (320, 412):
                screenshot_card = page.locator('article.card[data-exercise-index="1"]')
                screenshot_card.evaluate("element => element.scrollIntoView({block:'start',behavior:'instant'})")
                wait_for_finite_animations(page, 'article.card[data-exercise-index="1"]')
                page.add_style_tag(content="article.card .meta,article.card .visual,article.card .coach,article.card .phaseRow,article.card .phaseCol,article.card .phaseLabel,article.card .source,article.card .photo,article.card .photo img.realphoto{opacity:1!important;visibility:visible!important;transform:none!important;animation:none!important;transition:none!important}")
                capture_visual(page, f"responsive-day-{name.split('_')[2]}-{width}x{height}.png")
            results.append({"routine": name, "viewport": f"{width}x{height}", "horizontalOverflow": False, "visualGeometry": visual_audit, "actionPanelOverlap": overlap, "summaryVisibleRows": summary_visible_rows})
            context.close()
    return {"viewports": len(RESPONSIVE_VIEWPORTS), "routineViewportChecks": results}


def validate_motivation_card(browser, widths=(320, 360, 412, 530)) -> dict:
    """Render every sourced bodybuilder quote and verify each offline portrait on phones."""
    results = []
    verified_portraits = 0
    for width in widths:
        context = browser.new_context(
            viewport={"width": width, "height": 915},
            device_scale_factor=2,
            is_mobile=True,
            has_touch=True,
        )
        context.add_init_script("sessionStorage.setItem('gymratik-install-confirmed-v1', 'true');")
        page = context.new_page()
        portrait_failures = []
        portrait_responses = []
        page.on("requestfailed", lambda request: portrait_failures.append({"url": request.url, "failure": request.failure}) if "/frases_fitness/retratos/" in request.url else None)
        page.on("response", lambda response: portrait_responses.append({"url": response.url, "status": response.status}) if "/frases_fitness/retratos/" in response.url else None)
        page.goto(f"http://127.0.0.1:{PORT}/data/rutinas_autocontenidas/canonicas/{quote(ROUTINES[0][0])}", wait_until="domcontentloaded")
        page.wait_for_function("window.fitnessQuotesData?.quotes?.length >= 24")
        page.locator("#sessionCompletionPanel").evaluate("element => { element.hidden = false; }")
        page.locator("#summaryToggle").evaluate("element => element.setAttribute('aria-expanded', 'false')")
        page.locator("#summaryBody").evaluate("element => { element.hidden = true; }")
        if width == widths[0]:
            completion_motion = page.evaluate("""() => {
              const panel=document.getElementById('sessionCompletionPanel');
              panel.classList.add('sessionCelebrating');
              return {panel:getComputedStyle(panel).animationName,milestone:getComputedStyle(document.getElementById('sessionMilestone')).animationName};
            }""")
            if "sessionArrival" not in completion_motion["panel"] or "milestonePop" not in completion_motion["milestone"]:
                context.close()
                raise AssertionError(f"El resumen final no activa sus animaciones: {completion_motion}")
            page.emulate_media(reduced_motion="reduce")
            reduced_completion_motion = page.evaluate("""() => ({
              panel:getComputedStyle(document.getElementById('sessionCompletionPanel')).animationName,
              milestone:getComputedStyle(document.getElementById('sessionMilestone')).animationName
            })""")
            page.emulate_media(reduced_motion="no-preference")
            if reduced_completion_motion["panel"] != "none" or reduced_completion_motion["milestone"] != "none":
                context.close()
                raise AssertionError(f"El resumen final no respeta movimiento reducido: {reduced_completion_motion}")
        bodybuilder_quotes = page.evaluate("() => window.fitnessQuotesData.quotes.filter(item => item.quoteType === 'bodybuilder')")
        authors = {item["author"] for item in bodybuilder_quotes}
        if len(bodybuilder_quotes) < 24 or len(authors) < 8:
            context.close()
            raise AssertionError(f"El catálogo no tiene variedad suficiente: quotes={len(bodybuilder_quotes)}, authors={sorted(authors)}")
        last_quote_index = -1
        for selected_quote in bodybuilder_quotes:
            target_index = page.evaluate("""target => {
              const quotes=window.fitnessQuotesData.quotes;
              const targetIndex=quotes.findIndex(item=>item.author===target.author&&item.quoteEs===target.quoteEs);
              const featured=quotes.flatMap((item,index)=>item.quoteType==='bodybuilder'&&item.sourceUrl?[index]:[]);
              const previous=Number.parseInt(localStorage.getItem('gymratik-motivation-rotation-v1')??'-1',10);
              const eligible=featured.filter(index=>index!==previous);
              const position=eligible.indexOf(targetIndex);
              if(targetIndex<0||position<0)throw new Error(`No se pudo seleccionar sin repetir ${target.author}`);
              Math.random=()=>(position+.1)/eligible.length;
              document.getElementById('newMotivation').click();
              return targetIndex;
            }""", selected_quote)
            if target_index == last_quote_index:
                context.close()
                raise AssertionError(f"La rotación repitió la misma cita de {selected_quote['author']}")
            last_quote_index = target_index
            try:
                page.wait_for_function("""expected => {
                  const image=document.getElementById('motivationPortrait');
                  const note=document.getElementById('motivationNote');
                  return image?.complete&&image.naturalWidth>0&&!image.hidden&&image.alt===`Retrato de ${expected.author}`
                    &&document.getElementById('motivationMessage')?.textContent===`“${expected.quoteEs}”`
                    &&note?.dataset.quoteType==='bodybuilder'&&note.textContent.includes(expected.author);
                }""", arg=selected_quote, timeout=8_000)
            except Exception as error:
                diagnosis = page.evaluate("""() => {const image=document.getElementById('motivationPortrait');return {src:image?.getAttribute('src'),resolvedSrc:image?.src,complete:image?.complete,naturalWidth:image?.naturalWidth,hidden:image?.hidden,alt:image?.alt,quote:document.getElementById('motivationMessage')?.textContent,author:document.getElementById('motivationNote')?.textContent,credit:document.getElementById('motivationPhotoCredit')?.textContent}}""")
                context.close()
                raise AssertionError(f"No se mostró/decoficó el retrato de {selected_quote['author']}: {diagnosis}") from error
            photo_credit = page.locator("#motivationPhotoCredit")
            if not photo_credit.is_visible() or not photo_credit.text_content() or not (photo_credit.get_attribute("href") or "").startswith("https://"):
                context.close()
                raise AssertionError(f"El retrato de {selected_quote['author']} no presenta crédito visible y enlazado")
            verified_portraits += 1
            if width == widths[0] and selected_quote == bodybuilder_quotes[0]:
                page.evaluate("() => { const panel=document.getElementById('sessionCompletionPanel'); window.scrollTo(0, Math.max(0, panel.getBoundingClientRect().top + window.scrollY - 16)); }")
                layout = page.evaluate("""() => {
                  const panel=document.querySelector('#sessionCompletionPanel'),message=document.querySelector('#motivationMessage'),image=document.querySelector('#motivationPortrait'),credit=document.querySelector('#motivationPhotoCredit'),source=document.querySelector('#motivationNote');
                  const box=node=>{const r=node.getBoundingClientRect();return {left:r.left,right:r.right,top:r.top,bottom:r.bottom,width:r.width,height:r.height}};
                  const style=getComputedStyle(message);
                  const children=[...panel.children].map(node=>({className:node.className,visible:!['none','contents'].includes(getComputedStyle(node).display),box:box(node),scrollWidth:node.scrollWidth,clientWidth:node.clientWidth}));
                  const milestone=document.getElementById('sessionMilestone');
                  const completionToast=document.getElementById('gymratikEncouragement');
                  return {viewport:innerWidth,panel:box(panel),children,milestone:box(milestone),milestoneTitle:document.getElementById('sessionMilestoneTitle')?.textContent,completionToastVisible:!!completionToast&&getComputedStyle(completionToast).display!=='none'&&getComputedStyle(completionToast).visibility!=='hidden', message:box(message),messageScrollWidth:message.scrollWidth,messageClientWidth:message.clientWidth,messageScrollHeight:message.scrollHeight,messageClientHeight:message.clientHeight,messageOverflow:style.overflow,quote:message.textContent,author:source.textContent,quoteType:source.dataset.quoteType,source:source.href,portrait:box(image),portraitNaturalWidth:image.naturalWidth,portraitAlt:image.alt,photoCredit:credit.textContent,photoCreditHref:credit.href,photoCreditDisplay:getComputedStyle(credit).display};
                }""")
                if SCREENSHOT_DIR is not None:
                    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
                    page.screenshot(path=str(SCREENSHOT_DIR / f"quote-card-{width}px.png"), full_page=False)
                if layout["portraitNaturalWidth"] < 250 or layout["portrait"]["width"] < 35 or layout["portrait"]["height"] < 35:
                    context.close()
                    raise AssertionError(f"El retrato no tiene tamaño visible a {width}px: {layout}")
                if layout["completionToastVisible"]:
                    context.close()
                    raise AssertionError(f"El toast de series cubre el panel y el retrato de cierre a {width}px: {layout}")
                if layout["panel"]["left"] < -1 or layout["panel"]["right"] > width + 1 or any(child["visible"] and (child["box"]["left"] < layout["panel"]["left"] or child["box"]["right"] > layout["panel"]["right"] or child["scrollWidth"] > child["clientWidth"] + 3) for child in layout["children"]):
                    context.close()
                    raise AssertionError(f"La cita o sus créditos desbordan el panel a {width}px: {layout}")
                if layout["messageScrollWidth"] > layout["messageClientWidth"] + 1 or layout["messageScrollHeight"] > layout["messageClientHeight"] + 1 or layout["messageOverflow"] in ("hidden", "clip"):
                    context.close()
                    raise AssertionError(f"El texto de la cita se recorta a {width}px: {layout}")
                if not layout["photoCredit"] or not layout["photoCreditHref"].startswith("https://") or layout["photoCreditDisplay"] == "none":
                    context.close()
                    raise AssertionError(f"Falta crédito fotográfico visible y enlazado a {width}px: {layout}")
                layout["allBodybuilderPortraitsVerified"] = len(bodybuilder_quotes)
        page.evaluate("() => { const panel=document.getElementById('sessionCompletionPanel'); window.scrollTo(0, Math.max(0, panel.getBoundingClientRect().top + window.scrollY - 16)); }")
        try:
            page.wait_for_function("document.getElementById('motivationPortrait')?.complete && document.getElementById('motivationPortrait')?.naturalWidth > 0", timeout=8_000)
        except Exception as error:
            diagnosis = page.evaluate("""() => {const image=document.getElementById('motivationPortrait');return {src:image?.getAttribute('src'),resolvedSrc:image?.src,complete:image?.complete,naturalWidth:image?.naturalWidth,naturalHeight:image?.naturalHeight,hidden:image?.hidden,loading:image?.loading,alt:image?.alt,quote:document.getElementById('motivationMessage')?.textContent,author:document.getElementById('motivationNote')?.textContent,portraitData:window.fitnessQuotesData?.quotes?.find(item=>item.author==='Arnold Schwarzenegger')?.portrait}}""")
            context.close()
            raise AssertionError(f"Retrato de la frase no se cargó/decodificó: diagnosis={diagnosis}, failed={portrait_failures}, responses={portrait_responses}") from error
        layout = page.evaluate("""() => {
          const panel=document.querySelector('#sessionCompletionPanel'), message=document.querySelector('#motivationMessage'), image=document.querySelector('#motivationPortrait'), credit=document.querySelector('#motivationPhotoCredit'), source=document.querySelector('#motivationNote');
          const box=node=>{const r=node.getBoundingClientRect();return {left:r.left,right:r.right,top:r.top,bottom:r.bottom,width:r.width,height:r.height}};
          const style=getComputedStyle(message);
          const overflowingDescendants=[...panel.querySelectorAll('*')].map(node=>({tag:node.tagName,id:node.id,className:typeof node.className==='string'?node.className:'',box:box(node),scrollWidth:node.scrollWidth,clientWidth:node.clientWidth})).filter(node=>node.box.left<box(panel).left-1||node.box.right>box(panel).right+1||node.scrollWidth>node.clientWidth+3);
          return {viewport:innerWidth,panel:box(panel),panelClientWidth:panel.clientWidth,panelScrollWidth:panel.scrollWidth,overflowingDescendants,children:[...panel.children].map(node=>({className:node.className,visible:!['none','contents'].includes(getComputedStyle(node).display),box:box(node),scrollWidth:node.scrollWidth,clientWidth:node.clientWidth})),message:box(message),messageScrollWidth:message.scrollWidth,messageClientWidth:message.clientWidth,messageScrollHeight:message.scrollHeight,messageClientHeight:message.clientHeight,messageOverflow:style.overflow,quote:message.textContent,author:source.textContent,quoteType:source.dataset.quoteType,source:source.href,portrait:box(image),portraitNaturalWidth:image.naturalWidth,portraitAlt:image.alt,photoCredit:credit.textContent,photoCreditHref:credit.href};
        }""")
        if SCREENSHOT_DIR is not None:
            SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(SCREENSHOT_DIR / f"quote-card-{width}px.png"), full_page=False)
        if portrait_failures:
            context.close()
            raise AssertionError(f"Fallaron solicitudes de retratos a {width}px: {portrait_failures}")
        page.evaluate("() => document.getElementById('motivationPortrait')?.onerror?.(new Event('error'))")
        page.wait_for_function("() => { const image=document.getElementById('motivationPortrait'),stage=image?.closest('.motivationPortrait'); return image?.dataset.mascotFallback === 'true' && image.complete && image.naturalWidth > 0 && image.hidden && stage?.classList.contains('isMascot') && getComputedStyle(stage).animationName.includes('completionMascotPose'); }")
        fallback = page.evaluate("() => { const image=document.getElementById('motivationPortrait'),stage=image.closest('.motivationPortrait'),wrap=image.closest('.motivationPhotoWrap'); return {mascotVisible:stage.classList.contains('isMascot'), imageHidden:image.hidden, initialsHidden:document.getElementById('motivationInitials').hidden, mascotFallback:image.dataset.mascotFallback, source:new URL(image.src).pathname, variant:stage.dataset.mascotVariant, background:getComputedStyle(stage).backgroundImage, animation:getComputedStyle(stage).animationName, borderRadius:getComputedStyle(stage).borderRadius, snackPresent:!!wrap?.querySelector('.completionSnack')}; }")
        if not fallback["mascotVisible"] or not fallback["imageHidden"] or not fallback["initialsHidden"] or fallback["mascotFallback"] != "true" or fallback["variant"] not in ("male", "female", "neutral") or "/data/profile/mascot-motion/" not in fallback["source"] or "completionMascotPose" not in fallback["animation"] or fallback["snackPresent"] or fallback["borderRadius"] == "50%":
            context.close()
            raise AssertionError(f"La cita no usó la mascota local al fallar el retrato: {fallback}")
        if width == widths[0] and "layout" in locals():
            layout["brokenPortraitMascotFallback"] = fallback
            results.append(layout)
        context.close()
    return {"viewports": results, "bodybuilderQuotes": len(bodybuilder_quotes), "authors": len(authors), "verifiedPortraitDisplays": verified_portraits, "quotePortraitAndTextVerified": True}


def validate_configuration(browser) -> dict:
    """Exercise network preferences and profile settings through the installed-PWA UI."""
    context = browser.new_context(viewport={"width": 412, "height": 915}, service_workers="block")
    context.add_init_script("sessionStorage.setItem('gymratik-install-confirmed-v1', 'true');localStorage.setItem('gymratik-network-preference-v2','ask');sessionStorage.setItem('gymratik-network-permission-v1-answer','denied');")
    page = context.new_page()
    page.goto(f"http://127.0.0.1:{PORT}/", wait_until="domcontentloaded")
    page.wait_for_function("!document.querySelector('#appSplash') || getComputedStyle(document.querySelector('#appSplash')).visibility === 'hidden'", timeout=15_000)
    page.locator('.mobile-primary-nav a[href="#profile"]').click()
    page.wait_for_function("document.body.dataset.view === 'profile' && !document.querySelector('#profile')?.classList.contains('gk-away')", timeout=10_000)
    editor = page.locator("#profileEditor")
    if not editor.evaluate("element => element.open"):
        click_control(page.locator("#profileEditorSummary"))

    preference = page.locator("#networkPreference")
    if preference.input_value() != "ask":
        context.close()
        raise AssertionError(f"La preferencia de red inicial debe ser ask: {preference.input_value()!r}")
    expected_status = {
        "always": "cualquier conexión",
        "wifi": "identifique Wi‑Fi",
        "ask": "redes móviles o de tipo desconocido",
    }
    for value in ("always", "wifi", "ask"):
        preference.select_option(value)
        status = page.locator("#networkPreferenceStatus").inner_text()
        saved = page.evaluate("() => localStorage.getItem('gymratik-network-preference-v2')")
        if saved != value or expected_status[value] not in status:
            context.close()
            raise AssertionError(f"La preferencia {value!r} no guardó o explicó su política: saved={saved!r}, status={status!r}")
    page.reload(wait_until="domcontentloaded")
    page.wait_for_function("!document.querySelector('#appSplash') || getComputedStyle(document.querySelector('#appSplash')).visibility === 'hidden'", timeout=15_000)
    if not editor.evaluate("element => element.open"):
        click_control(page.locator("#profileEditorSummary"))
    if page.locator("#networkPreference").input_value() != "ask":
        context.close()
        raise AssertionError("La preferencia de red ask no sobrevivió a la recarga")

    extra = page.locator(".profile-extra")
    if not extra.evaluate("element => element.open"):
        click_control(extra.locator("summary"))
    page.locator("#profileDisplayName").fill("Perfil configuración E2E")
    page.locator("#profileBirthDate").fill("1990-02-03")
    page.locator("#profileSex").select_option("female")
    page.locator("#profileHeightCm").fill("165")
    page.locator("#profileGoal").select_option("hypertrophy")
    page.locator("#profileUnits").select_option("imperial")
    page.locator('input[name="reminderDay"][value="1"]').check()
    page.locator('input[name="reminderDay"][value="5"]').check()
    page.locator("#remindersEnabled").check()
    save_document_time_origin = page.evaluate("() => performance.timeOrigin")
    context.set_offline(True)
    page.locator("#saveProfileButton").click()
    page.wait_for_function(
        "document.querySelector('#profileStatus')?.dataset.state === 'success' && "
        "document.querySelector('#profileStatus')?.textContent === 'Perfil guardado en este dispositivo.' && "
        "document.querySelector('#profileEditor')?.open === false",
        timeout=10_000,
    )
    save_ui_state = page.evaluate(
        "expected => { const status=document.querySelector('#profileStatus'); const rect=status?.getBoundingClientRect(); "
        "return {sameDocument:performance.timeOrigin===expected, name:document.querySelector('#profileDisplayName')?.value, "
        "summary:document.querySelector('#profileEditorSummary')?.textContent.trim(), "
        "editorOpen:document.querySelector('#profileEditor')?.open, status:status?.textContent, state:status?.dataset.state, "
        "statusRect:rect?{top:rect.top,bottom:rect.bottom}:null, viewportHeight:innerHeight, scrollY}; }",
        save_document_time_origin,
    )
    if not (
        save_ui_state["sameDocument"]
        and save_ui_state["name"] == "Perfil configuración E2E"
        and save_ui_state["summary"] == "Editar datos del perfil"
        and save_ui_state["editorOpen"] is False
        and save_ui_state["state"] == "success"
        and save_ui_state["statusRect"]["bottom"] > 0
        and save_ui_state["statusRect"]["top"] < save_ui_state["viewportHeight"]
    ):
        context.close()
        raise AssertionError(f"Guardar el perfil debe reflejarlo y anunciarlo sin recargar la portada: {save_ui_state}")
    profile = page.evaluate("async () => await window.TrainingProgressStore.getProfile()")
    expected_profile = {
        "displayName": "Perfil configuración E2E",
        "birthDate": "1990-02-03",
        "sex": "female",
        "heightCm": 165,
        "goal": "hypertrophy",
        "units": "imperial",
        "reminderDays": [1, 5],
        "remindersEnabled": True,
    }
    if any(profile.get(key) != value for key, value in expected_profile.items()):
        context.close()
        raise AssertionError(f"El perfil/configuración no persistió los valores confirmados: {profile}")
    context.set_offline(False)
    context.close()
    return {
        "networkPreferences": ["always", "wifi", "ask"],
        "profileSettingsPersisted": expected_profile,
        "profileSave": {
            "status": save_ui_state["status"],
            "editorClosed": not save_ui_state["editorOpen"],
            "pageReloaded": not save_ui_state["sameDocument"],
            "savedWithoutNetwork": True,
            "confirmationVisible": save_ui_state["statusRect"]["bottom"] > 0
            and save_ui_state["statusRect"]["top"] < save_ui_state["viewportHeight"],
            "indexedDBReadback": True,
        },
    }


def validate_first_run_home(browser) -> dict:
    """Verify a fresh local profile does not displace the home training action."""
    context = browser.new_context(viewport={"width": 390, "height": 844}, service_workers="block")
    context.add_init_script(
        "sessionStorage.setItem('gymratik-install-confirmed-v1','true');"
        "localStorage.setItem('gymratik-network-preference-v2','ask');"
        "sessionStorage.setItem('gymratik-network-permission-v1-answer','denied');"
    )
    page = context.new_page()
    page.goto(f"http://127.0.0.1:{PORT}/", wait_until="domcontentloaded")
    page.wait_for_function(
        "!document.querySelector('#appSplash') || getComputedStyle(document.querySelector('#appSplash')).visibility === 'hidden'",
        timeout=15_000,
    )
    page.wait_for_function(
        "document.querySelector('#recommendationQuality')?.dataset.quality !== 'loading'",
        timeout=10_000,
    )
    page.evaluate("window.scrollTo({top:0,behavior:'instant'})")
    state = page.evaluate(
        """() => {
          const cta = document.querySelector('#nextSessionCta').getBoundingClientRect();
          return {
            hash: location.hash,
            profileOpen: document.querySelector('#profileEditor').open,
            profileLabel: document.querySelector('#profileEditorSummary').textContent.trim(),
            profileSaveLabel: document.querySelector('#saveProfileButton').textContent.trim(),
            ctaLabel: document.querySelector('#nextSessionCta').textContent.trim(),
            ctaBounds: { top: cta.top, bottom: cta.bottom },
            viewportHeight: innerHeight,
            title: document.querySelector('#pageTitle').textContent.trim()
          };
        }"""
    )
    if state["hash"] == "#profile" or state["profileOpen"]:
        context.close()
        raise AssertionError(f"El perfil opcional se abrió automáticamente al iniciar: {state}")
    if state["ctaLabel"] != "Empezar Día 1" or not (0 <= state["ctaBounds"]["top"] < state["ctaBounds"]["bottom"] <= state["viewportHeight"]):
        context.close()
        raise AssertionError(f"El CTA de inicio no quedó visible en el primer viewport móvil: {state}")
    if state["profileSaveLabel"] != "Guardar perfil":
        context.close()
        raise AssertionError(f"La acción del perfil opcional conserva una etiqueta confusa: {state}")
    page.wait_for_function("document.querySelector('#storageProtectionStatus')?.dataset.state !== 'pending'", timeout=5_000)
    storage_protection = page.evaluate(
        """() => ({
          buttonDisabled: document.querySelector('#persistButton').disabled,
          statusText: document.querySelector('#storageProtectionStatus').textContent.trim(),
          statusRole: document.querySelector('#storageProtectionStatus').getAttribute('role'),
          state: document.querySelector('#storageProtectionStatus').dataset.state
        })"""
    )
    if storage_protection["statusRole"] != "status" or not storage_protection["statusText"] or storage_protection["state"] == "pending" or (storage_protection["state"] == "protected" and not storage_protection["buttonDisabled"]) or (storage_protection["state"] == "idle" and storage_protection["buttonDisabled"]):
        context.close()
        raise AssertionError(f"El control de persistencia no refleja el estado del navegador: {storage_protection}")
    state["storageProtection"] = storage_protection
    page.locator('.mobile-primary-nav a[href="#profile"]').click()
    page.wait_for_function(
        "location.hash === '#profile' && document.body.dataset.view === 'profile' && "
        "!document.querySelector('#profile')?.classList.contains('gk-away') && "
        "document.querySelector('#profileTitle')?.getBoundingClientRect().height > 0",
        timeout=5_000,
    )
    page.locator('#networkPreference').evaluate("element => element.scrollIntoView({block:'center', behavior:'instant'})")
    page.wait_for_function("Math.abs(document.querySelector('#networkPreference').getBoundingClientRect().top - innerHeight / 2) < 80", timeout=2_000)
    settings = page.evaluate(
        """() => ({
          profileOpen: document.querySelector('#profileEditor').open,
          profileHeading: document.querySelector('#profileTitle')?.textContent.trim() || '',
          heading: document.querySelector('#appSettingsTitle')?.textContent.trim() || '',
          displayModeVisible: (() => { const node = document.querySelector('#displayModeLiteToggle').closest('label'); const box = node.getBoundingClientRect(); const navTop = document.querySelector('.mobile-primary-nav').getBoundingClientRect().top; return Boolean(box.width && box.height && box.top >= 0 && box.bottom <= navTop && getComputedStyle(node).visibility !== 'hidden'); })(),
          networkPreferenceVisible: (() => { const node = document.querySelector('#networkPreference'); const box = node.getBoundingClientRect(); const navTop = document.querySelector('.mobile-primary-nav').getBoundingClientRect().top; return Boolean(box.width && box.height && box.top >= 0 && box.bottom <= navTop && getComputedStyle(node).visibility !== 'hidden'); })()
        })"""
    )
    page.locator('.backup-settings').scroll_into_view_if_needed()
    backup_settings = page.evaluate(
        """() => {
          const fieldset = document.querySelector('.backup-settings');
          const exportButton = document.querySelector('#exportDataButton');
          const importButton = document.querySelector('#importDataButton');
          const status = document.querySelector('#dataBackupStatus');
          const notice = document.querySelector('#localDataBackupNotice');
          const manualCallout = notice?.querySelector('.backup-guidance-callout');
          const details = document.querySelector('#backupStorageDetails');
          return {
            profileOpen: document.querySelector('#profileEditor').open,
            legend: fieldset?.querySelector('legend')?.textContent.trim() || '',
            manualTitle: notice?.querySelector('.backup-guidance-copy strong')?.textContent.trim() || '',
            manualCopy: notice?.querySelector('.backup-guidance-copy p')?.textContent.trim() || '',
            manualCalloutVisible: Boolean(manualCallout?.getBoundingClientRect().width && getComputedStyle(manualCallout).visibility !== 'hidden'),
            detailsInitiallyClosed: details?.open === false,
            detailsSummary: details?.querySelector('summary')?.textContent.trim() || '',
            exportVisible: Boolean(exportButton?.getBoundingClientRect().width && getComputedStyle(exportButton).visibility !== 'hidden'),
            importVisible: Boolean(importButton?.getBoundingClientRect().width && getComputedStyle(importButton).visibility !== 'hidden'),
            statusAccessible: status?.getAttribute('role') === 'status' && status?.getAttribute('aria-live') === 'polite',
            statusText: status?.textContent.trim() || ''
          };
        }"""
    )
    page.locator('#backupStorageDetails > summary').click()
    page.wait_for_function("document.querySelector('#backupStorageDetails')?.open === true", timeout=2_000)
    backup_settings["detailsExpandWorks"] = "IndexedDB «entrenamiento-progress» v8" in page.locator("#backupStorageDetails").inner_text()
    page.locator('#backupStorageDetails > summary').click()
    page.wait_for_function("document.querySelector('#backupStorageDetails')?.open === false", timeout=2_000)
    with page.expect_download(timeout=10_000) as download_info:
        page.locator('#exportDataButton').click()
    download = download_info.value
    page.wait_for_function("document.querySelector('#dataBackupStatus')?.dataset.state === 'success'", timeout=5_000)
    backup_json = page.evaluate("async () => JSON.stringify(await window.TrainingProgressStore.exportData())")
    page.locator('#importDataInput').set_input_files({"name": "respaldo-invalido.json", "mimeType": "application/json", "buffer": b"{"})
    page.wait_for_function("document.querySelector('#dataBackupStatus')?.dataset.state === 'error' && document.querySelector('#dataBackupStatus')?.textContent.includes('JSON válido')", timeout=5_000)
    invalid_json_feedback = page.evaluate("() => ({ message:document.querySelector('#dataBackupStatus')?.textContent.trim(), dialogOpen:document.querySelector('#dataActionDialog')?.open })")
    expected_import_preview = page.evaluate("json => window.TrainingProgressStore.previewImport(JSON.parse(json))", backup_json)
    page.locator('#importDataInput').set_input_files({"name": "respaldo-prueba.json", "mimeType": "application/json", "buffer": backup_json.encode("utf-8")})
    page.locator('#dataActionDialog').wait_for(state="visible", timeout=5_000)
    import_preview_state = page.evaluate(
        """() => ({
          visible: !document.querySelector('#dataActionPreview')?.hidden,
          describedBy: document.querySelector('#dataActionDialog')?.getAttribute('aria-describedby'),
          counts: {
            routines: document.querySelector('#importPreviewRoutines')?.textContent.trim(),
            sessions: document.querySelector('#importPreviewSessions')?.textContent.trim(),
            performanceRecords: document.querySelector('#importPreviewPerformance')?.textContent.trim(),
            activity: document.querySelector('#importPreviewActivity')?.textContent.trim(),
            archives: document.querySelector('#importPreviewArchives')?.textContent.trim()
          },
          message: document.querySelector('#dataActionMessage')?.textContent.trim()
        })"""
    )
    dialog_copy = page.evaluate(
        """() => ({
          title: document.querySelector('#dataActionTitle').textContent.trim(),
          message: document.querySelector('#dataActionMessage').textContent.trim(),
          confirmLabel: document.querySelector('#dataActionConfirm').textContent.trim(),
          focusedCancel: document.activeElement?.id === 'dataActionCancel'
        })"""
    )
    page.keyboard.press("Tab")
    dialog_copy["tabMovesToConfirm"] = page.evaluate("document.activeElement?.id === 'dataActionConfirm'")
    page.keyboard.press("Tab")
    dialog_copy["activeAfterSecondTab"] = page.evaluate("document.activeElement?.id || document.activeElement?.tagName || ''")
    dialog_copy["tabCyclesInsideDialog"] = dialog_copy["activeAfterSecondTab"] == "dataActionCancel"
    page.keyboard.press("Shift+Tab")
    dialog_copy["reverseTabCyclesInsideDialog"] = page.evaluate("document.activeElement?.id === 'dataActionConfirm'")
    page.locator('#dataActionCancel').click()
    page.wait_for_function("document.querySelector('#dataBackupStatus')?.textContent.includes('Importación cancelada')", timeout=5_000)
    cancel_focus_restored = page.evaluate("document.activeElement?.id === 'importDataButton'")
    page.locator('#importDataInput').set_input_files({"name": "respaldo-prueba.json", "mimeType": "application/json", "buffer": backup_json.encode("utf-8")})
    page.locator('#dataActionDialog').wait_for(state="visible", timeout=5_000)
    page.keyboard.press("Escape")
    page.wait_for_function("document.querySelector('#dataBackupStatus')?.textContent.includes('Importación cancelada') && !document.querySelector('#dataActionDialog').open", timeout=5_000)
    escape_focus_restored = page.evaluate("document.activeElement?.id === 'importDataButton'")
    page.locator('#importDataInput').set_input_files({"name": "respaldo-prueba.json", "mimeType": "application/json", "buffer": backup_json.encode("utf-8")})
    page.locator('#dataActionDialog').wait_for(state="visible", timeout=5_000)
    page.locator('#dataActionConfirm').click()
    page.wait_for_function("document.querySelector('#dataBackupStatus')?.dataset.state === 'success' && document.querySelector('#dataBackupStatus')?.textContent.includes('importado correctamente')", timeout=10_000)
    page.evaluate("sessionStorage.removeItem('gymratik-install-confirmed-v1'); document.querySelector('#exportDataButton').click()")
    page.wait_for_function("document.querySelector('#dataBackupStatus')?.dataset.state === 'blocked'", timeout=5_000)
    page.evaluate("sessionStorage.setItem('gymratik-install-confirmed-v1','true')")
    reset_button = page.locator('#resetAllButton')
    reset_button.scroll_into_view_if_needed()
    reset_button.click()
    page.locator('#dataActionDialog').wait_for(state="visible", timeout=5_000)
    reset_dialog_copy = page.evaluate(
        """() => ({
          title: document.querySelector('#dataActionTitle').textContent.trim(),
          message: document.querySelector('#dataActionMessage').textContent.trim(),
          confirmLabel: document.querySelector('#dataActionConfirm').textContent.trim(),
          importPreviewHidden: document.querySelector('#dataActionPreview')?.hidden === true,
          describedBy: document.querySelector('#dataActionDialog')?.getAttribute('aria-describedby')
        })"""
    )
    page.locator('#dataActionCancel').click()
    page.wait_for_function("document.querySelector('#resetNote')?.textContent.includes('No se borró')", timeout=5_000)
    reset_cancel_focus_restored = page.evaluate("document.activeElement?.id === 'resetAllButton'")
    reset_button.click()
    page.locator('#dataActionDialog').wait_for(state="visible", timeout=5_000)
    page.locator('#dataActionConfirm').click()
    page.wait_for_function("document.querySelector('#resetNote')?.textContent.includes('Registros reiniciados') && !document.querySelector('#resetAllButton').disabled", timeout=10_000)
    reset_confirm_focus_restored = page.evaluate("document.activeElement?.id === 'resetAllButton'")
    backup_actions = page.evaluate(
        """() => ({
          exportedFile: document.querySelector('#exportDataButton').disabled === false,
          statusState: document.querySelector('#dataBackupStatus').dataset.state,
          statusText: document.querySelector('#dataBackupStatus').textContent.trim()
        })"""
    )
    context.close()
    if settings["profileOpen"] or settings["profileHeading"] != "Mi perfil y ajustes" or settings["heading"] != "Ajustes de la app" or not settings["displayModeVisible"] or not settings["networkPreferenceVisible"]:
        raise AssertionError(f"Los ajustes no están disponibles sin abrir el perfil opcional: {settings}")
    if backup_settings["profileOpen"] or backup_settings["legend"] != "Datos locales y respaldo" or backup_settings["manualTitle"] != "El respaldo es manual" or "no se crea ni se sincroniza automáticamente" not in backup_settings["manualCopy"].lower() or not backup_settings["manualCalloutVisible"] or not backup_settings["detailsInitiallyClosed"] or backup_settings["detailsSummary"] != "Ver qué se guarda y cómo funciona" or not backup_settings["detailsExpandWorks"] or not backup_settings["exportVisible"] or not backup_settings["importVisible"] or not backup_settings["statusAccessible"]:
        raise AssertionError(f"El respaldo local no está disponible con feedback accesible fuera del perfil: {backup_settings}")
    expected_preview_counts = {key: str(value) for key, value in expected_import_preview["counts"].items()}
    if invalid_json_feedback["dialogOpen"] or "JSON válido" not in invalid_json_feedback["message"]:
        raise AssertionError(f"Un archivo JSON corrupto debe mostrar un error accionable antes de confirmar: {invalid_json_feedback}")
    if not import_preview_state["visible"] or import_preview_state["counts"] != expected_preview_counts or import_preview_state["describedBy"] != "dataActionMessage dataActionPreview" or "reemplazará los datos locales actuales" not in import_preview_state["message"]:
        raise AssertionError(f"El diálogo no muestra o anuncia con precisión el contenido que reemplazará: expected={expected_preview_counts}, actual={import_preview_state}")
    if not download.suggested_filename.startswith("gymratik-respaldo-") or not backup_actions["exportedFile"] or backup_actions["statusState"] != "blocked" or "Instala Gymratik" not in backup_actions["statusText"]:
        raise AssertionError(f"El flujo de respaldo no entregó el archivo o el estado contextual esperado: {backup_actions}")
    if dialog_copy["title"] != "Reemplazar datos locales" or "reemplazará los datos locales actuales" not in dialog_copy["message"] or dialog_copy["confirmLabel"] != "Importar y reemplazar" or not dialog_copy["focusedCancel"] or not dialog_copy["tabMovesToConfirm"] or not dialog_copy["tabCyclesInsideDialog"] or not dialog_copy["reverseTabCyclesInsideDialog"] or not cancel_focus_restored or not escape_focus_restored:
        raise AssertionError(f"La confirmación de importación no explica el reemplazo o no administra el foco: {dialog_copy}, cancelFocus={cancel_focus_restored}, escapeFocus={escape_focus_restored}")
    if reset_dialog_copy["title"] != "Reiniciar registros locales" or "Se borrarán sesiones, series, actividad y snapshots" not in reset_dialog_copy["message"] or reset_dialog_copy["confirmLabel"] != "Reiniciar registros" or not reset_dialog_copy["importPreviewHidden"] or reset_dialog_copy["describedBy"] != "dataActionMessage" or not reset_cancel_focus_restored or not reset_confirm_focus_restored:
        raise AssertionError(f"La confirmación de reinicio no explica el alcance o no restaura el foco: {reset_dialog_copy}, cancelFocus={reset_cancel_focus_restored}, confirmFocus={reset_confirm_focus_restored}")
    state["settings"] = settings
    state["backupSettings"] = backup_settings
    state["backupActions"] = {"filename": download.suggested_filename, "validatedStates": ["success", "error", "cancelled", "blocked"], "invalidJsonFeedback": invalid_json_feedback, "importPreview": import_preview_state, "confirmationDialog": dialog_copy, "cancelFocusRestored": cancel_focus_restored, "escapeFocusRestored": escape_focus_restored, "resetDialog": reset_dialog_copy, "resetCancelFocusRestored": reset_cancel_focus_restored, "resetConfirmFocusRestored": reset_confirm_focus_restored}
    return state


def validate_plate_picker_layout(browser, routines=ROUTINES) -> list[dict]:
    """Comprueba legibilidad, ajuste y traspaso de la suma al control de carga."""
    results = []
    for name, _sex, _variant in routines:
        for width, height in ((320, 568), (412, 915)):
            context = browser.new_context(
                viewport={"width": width, "height": height},
                device_scale_factor=2,
                is_mobile=True,
                has_touch=True,
            )
            context.add_init_script("sessionStorage.setItem('gymratik-install-confirmed-v1','true')")
            page = context.new_page()
            page.goto(f"http://127.0.0.1:{PORT}/data/rutinas_autocontenidas/canonicas/{quote(name)}", wait_until="networkidle")
            toggle = page.locator("article.card[data-exercise-index] .platePickerToggle").first
            toggle.evaluate("element => element.scrollIntoView({block:'center',behavior:'instant'})")
            # La carga del ejercicio permanece deshabilitada hasta iniciar la sesión;
            # aquí solo se inspecciona el layout del panel, por eso se abre por DOM.
            toggle.evaluate("element => { element.disabled=false; element.click(); }")
            panel = page.locator(".platePicker").first
            panel.wait_for(state="visible", timeout=10_000)
            panel.evaluate("async element => { await Promise.all(element.getAnimations().map(animation => animation.finished.catch(() => {}))); }")
            if panel.locator(".platePickerUnit").count() != 2:
                context.close()
                raise AssertionError(f"{name}: el selector no muestra ambos grupos de discos")
            metrics = panel.evaluate("""panel => {
              const rect = element => { const r=element.getBoundingClientRect(); return {x:r.x,y:r.y,right:r.right,bottom:r.bottom,width:r.width,height:r.height}; };
              const groups=[...panel.querySelectorAll('.platePickerUnit')].map(group => {
                const grid=group.querySelector('.platePickerGrid');
                const items=[...group.querySelectorAll('.platePickerItem')].map(item => { const face=item.querySelector('.platePickerDiscFace'); const value=face?.querySelector('.platePickerDiscValue'); const unit=face?.querySelector('.platePickerDiscUnit'); const weight=Number(item.dataset.weight); const unitCode=item.dataset.unit; const valueStyle=value&&getComputedStyle(value),unitStyle=unit&&getComputedStyle(unit); const readable=Boolean(value?.textContent&&unit?.textContent&&valueStyle.whiteSpace==='nowrap'&&unitStyle.whiteSpace==='nowrap'&&value.scrollWidth<=value.clientWidth+1); return {box:rect(item),face:rect(face),value:rect(value),unit:rect(unit),valueText:value?.textContent,unitText:unit?.textContent,valueLayout:value&&{whiteSpace:valueStyle.whiteSpace,clientWidth:value.clientWidth,scrollWidth:value.scrollWidth,fontSize:valueStyle.fontSize},unitLayout:unit&&{whiteSpace:unitStyle.whiteSpace,clientWidth:unit.clientWidth,scrollWidth:unit.scrollWidth},kilograms:weight*(unitCode==='lb'?0.45359237:1),faceReadable:readable}; });
                return {title:group.querySelector('.platePickerUnitTitle')?.textContent||'',box:rect(group),grid:rect(grid),items};
              });
              const overlap=(a,b)=>a.x < b.right-1 && a.right > b.x+1 && a.y < b.bottom-1 && a.bottom > b.y+1;
              const itemOverlap=groups.some(group=>group.items.some((item,i)=>group.items.slice(i+1).some(next=>overlap(item.box,next.box))));
              const actions=panel.querySelector('.platePickerActions');
              const bar=document.querySelector('#floatingSessionSummary');
              const units=panel.querySelector('.platePickerUnits');
              const actionButtons=[...actions.querySelectorAll('button')].map(button=>{const box=rect(button),hit=document.elementFromPoint(box.x+box.width/2,box.y+box.height/2);return {...box,hittable:hit===button||button.contains(hit)}});
              return {modal:panel.open&&panel.matches(':modal'),panelWidth:rect(panel).width,panelHeight:rect(panel).height,panelScrollHeight:panel.scrollHeight,scrollWidth:panel.scrollWidth,clientWidth:panel.clientWidth,actions:rect(actions),actionButtons,sessionBar:bar?rect(bar):null,groupsScrollHeight:units.scrollHeight,groupsClientHeight:units.clientHeight,groups,itemOverlap};
            }""")
            if not metrics["modal"] or metrics["scrollWidth"] > metrics["clientWidth"] + 1 or metrics["itemOverlap"]:
                context.close()
                raise AssertionError(f"{name} a {width}px: el selector no abrió como diálogo modal o hay discos superpuestos: {metrics}")
            weighted_discs = sorted((item for group in metrics["groups"] for item in group["items"]), key=lambda item: item["kilograms"])
            if any(next_item["face"]["width"] + .5 < item["face"]["width"] for item, next_item in zip(weighted_discs, weighted_discs[1:])) or weighted_discs[-1]["face"]["width"] <= weighted_discs[0]["face"]["width"]:
                context.close()
                raise AssertionError(f"{name} a {width}px: el tamaño visual no crece con el peso equivalente: {metrics}")
            compact_phone = width >= 390 and height >= 800
            max_panel_height = min(height * (.64 if compact_phone else .88), 600 if compact_phone else 780)
            panel_top = panel.evaluate("element => element.getBoundingClientRect().top")
            panel_bottom = panel.evaluate("element => element.getBoundingClientRect().bottom")
            if metrics["panelHeight"] > max_panel_height + 1 or metrics["actions"]["y"] < panel_top - 1 or metrics["actions"]["bottom"] > panel_bottom + 1 or any(button["height"] < 44 or button["y"] < 0 or button["bottom"] > height + 1 or not button["hittable"] for button in metrics["actionButtons"]):
                context.close()
                raise AssertionError(f"{name} a {width}px: el modal o sus acciones quedan recortados o detrás de otra capa: {metrics}")
            for group in metrics["groups"]:
                if group["box"]["width"] < metrics["panelWidth"] * .85 or group["grid"]["width"] < metrics["panelWidth"] * .8:
                    context.close()
                    raise AssertionError(f"{name} a {width}px: grupo de discos comprimido: {metrics}")
                for item in group["items"]:
                    if item["box"]["width"] < 60 or item["face"]["width"] < 42 or not item["faceReadable"]:
                        context.close()
                        raise AssertionError(f"{name} a {width}px: valor/unidad del disco no es legible o no cabe: {metrics}")
            transfer_result = None
            if name == routines[0][0] and width == 412:
                panel.locator('.platePickerOption[aria-label="Añadir disco de 25 kg"]').click()
                panel.locator('.platePickerOption[aria-label="Añadir disco de 45 lb"]').click()
                total_text = panel.locator('.platePickerTotal').inner_text()
                conversion_text = panel.locator('.platePickerConversion').inner_text()
                if total_text != '45.41 kg' or '45.41 kg' not in conversion_text or '100.12 lb' not in conversion_text:
                    context.close()
                    raise AssertionError(f"La suma mixta no coincide: total={total_text}; conversión={conversion_text}")
                load_unit = page.locator('article.card[data-exercise-index] .performanceLoadUnit').first
                load_unit.evaluate("element => { element.disabled=false; element.value='lb'; element.dispatchEvent(new Event('change',{bubbles:true})); }")
                page.wait_for_timeout(100)
                transfer_text = panel.locator('.platePickerActionPrimary').inner_text()
                selected_unit = load_unit.input_value()
                if selected_unit != 'lb' or '100.12 lb' not in transfer_text:
                    context.close()
                    raise AssertionError(f"El selector no refleja la unidad elegida: unidad={selected_unit}; acción={transfer_text}")
                panel.locator('.platePickerActionPrimary').click()
                load_output = page.locator('article.card[data-exercise-index] .performanceLoadValue').first.inner_text()
                load_value = page.locator('article.card[data-exercise-index] .performanceLoad').first.input_value()
                if load_output != '100.12 lb' or abs(float(load_value) - 100.116) > .02:
                    context.close()
                    raise AssertionError(f"La carga aplicada no conserva la suma mixta: {load_output} / {load_value}")
                applied_plates = page.locator('article.card[data-exercise-index] .platePickerApplied').first
                applied_labels = applied_plates.locator('.platePickerAppliedPiece').all_text_contents()
                if not applied_plates.is_visible() or not any('25 kg' in label for label in applied_labels) or not any('45 lb' in label for label in applied_labels):
                    context.close()
                    raise AssertionError(f"Los discos elegidos no aparecen debajo del selector de peso: {applied_labels}")
                page.wait_for_function("() => { const dialog=document.querySelector('.platePicker'); const toggle=document.querySelector('.platePickerToggle'); return dialog && !dialog.open && getComputedStyle(dialog).display==='none' && toggle?.getAttribute('aria-expanded')==='false' && document.activeElement===toggle; }", timeout=3_000)
                transfer_result = {"mixedPlates": total_text, "loadSelector": load_output, "rangeValue": load_value, "inlinePlatePieces": applied_labels}
            elif width == 320:
                page.keyboard.press("Escape")
                page.wait_for_function("() => { const dialog=document.querySelector('.platePicker'); const toggle=document.querySelector('.platePickerToggle'); return dialog && !dialog.open && getComputedStyle(dialog).display==='none' && toggle?.getAttribute('aria-expanded')==='false' && document.activeElement===toggle; }", timeout=3_000)
            else:
                panel.get_by_role('button', name='Cerrar', exact=True).click()
                page.wait_for_function("() => { const dialog=document.querySelector('.platePicker'); const toggle=document.querySelector('.platePickerToggle'); return dialog && !dialog.open && getComputedStyle(dialog).display==='none' && toggle?.getAttribute('aria-expanded')==='false' && document.activeElement===toggle; }", timeout=3_000)
            if SCREENSHOT_DIR is not None:
                SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
                panel.evaluate("element => { element.scrollTop=0; element.querySelector('.platePickerUnits').scrollTop=0; }")
                panel.screenshot(path=str(SCREENSHOT_DIR / f"plate-picker-day-{name.split('_')[2]}-{width}.png"))
            results.append({"routine": name, "viewport": f"{width}x{height}", "panelHeight": round(metrics["panelHeight"]), "panelMaxHeight": round(max_panel_height), "plateListScroll": f'{metrics["groupsClientHeight"]}/{metrics["groupsScrollHeight"]}', "actionHeights": [round(button["height"]) for button in metrics["actionButtons"]], "groupWidths": [round(group["box"]["width"]) for group in metrics["groups"]], "tileWidths": [round(group["items"][0]["box"]["width"]) for group in metrics["groups"]], "transfer": transfer_result})
            context.close()
    return results


def validate_resource_pages(browser) -> list[dict]:
    """Recorre todos los recursos visuales de cada plantilla en un viewport móvil realista."""
    results = []
    home_context = browser.new_context(viewport={"width": 412, "height": 915}, device_scale_factor=2, is_mobile=True, has_touch=True)
    home_context.add_init_script("sessionStorage.setItem('gymratik-install-confirmed-v1', 'true')")
    home = home_context.new_page()
    home.goto(f"http://127.0.0.1:{PORT}/", wait_until="networkidle")
    results.append({"routine": "Inicio", **assert_image_inventory(home, "Inicio")})
    home_context.close()
    for name, _sex, _variant in ROUTINES:
        context = browser.new_context(viewport={"width": 412, "height": 915}, device_scale_factor=2, is_mobile=True, has_touch=True)
        context.add_init_script("sessionStorage.setItem('gymratik-install-confirmed-v1', 'true')")
        page = context.new_page()
        page.goto(f"http://127.0.0.1:{PORT}/data/rutinas_autocontenidas/canonicas/{quote(name)}", wait_until="networkidle")
        inventory = assert_image_inventory(page, name)
        phase_pairs = assert_exercise_phase_pairs(page, name)
        warmup_viewers = assert_warmup_single_viewers(page, name)
        quality = assert_visual_resource_quality(page, name)
        reduced_motion = validate_exercise_motion_reduced_motion(page, name)
        if SCREENSHOT_DIR is not None:
            SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
            page.add_style_tag(content=".card .meta,.card .visual,.card .coach,.phaseRow,.phaseCol,.phaseLabel,.source,.photo,.photo img.realphoto{opacity:1!important;visibility:visible!important;transform:none!important;animation:none!important}.gifMotion{display:none!important}.gifFallback{display:block!important}")
            day = name.split("_")[2]
            cards = page.locator("article.card[data-exercise-index]")
            for index in range(cards.count()):
                phase_row = cards.nth(index).locator(".phaseRow").first
                if phase_row.count():
                    phase_row.scroll_into_view_if_needed()
                    phase_row.screenshot(path=str(SCREENSHOT_DIR / f"resource-day-{day}-exercise-{index+1:02d}.png"))
            anatomy = page.locator(".muscleDayGrid").first
            anatomy_panel = page.locator(".muscleDayPanel").first
            if anatomy.count() and anatomy_panel.is_visible():
                anatomy_panel.scroll_into_view_if_needed()
                anatomy_panel.screenshot(path=str(SCREENSHOT_DIR / f"resource-day-{day}-anatomy.png"))
            warmup = page.locator(".warmupSteps").first
            if warmup.count():
                warmup.scroll_into_view_if_needed()
                warmup.screenshot(path=str(SCREENSHOT_DIR / f"resource-day-{day}-warmup.png"))
        result = {"routine": name, **inventory, **phase_pairs, "warmupViewers": warmup_viewers, "quality": quality, "reducedMotion": reduced_motion}
        results.append(result)
        context.close()
    return results


def validate_lite_initial_media_requests(browser) -> dict:
    """Lite must keep routine GIF/SVG sources dormant before the user requests motion."""
    results = []
    animated_suffixes = (".gif", ".gif.optimized.webp", ".svg")
    for name, _sex, _variant in ROUTINES:
        context = browser.new_context(service_workers="block")
        context.add_init_script("localStorage.setItem('gymratik-display-mode-v1', 'lite'); sessionStorage.setItem('gymratik-install-confirmed-v1', 'true')")
        page = context.new_page()
        requests = []
        page.on("request", lambda request: requests.append(request.url))
        page.goto(f"http://127.0.0.1:{PORT}/data/rutinas_autocontenidas/canonicas/{quote(name)}", wait_until="networkidle")
        state = page.evaluate("""() => ({
          mode: document.documentElement.dataset.powerMode,
          media: [...document.querySelectorAll('img[data-battery-motion-src]')].map(image => ({src:image.getAttribute('src'), motion:image.dataset.batteryMotionSrc})),
        })""")
        activated = [url for url in requests if "/videos/" in url and url.casefold().split("?", 1)[0].endswith(animated_suffixes)]
        if state["mode"] != "lite" or not state["media"] or any(item["src"] == item["motion"] for item in state["media"]) or activated:
            context.close()
            raise AssertionError(f"{name}: Lite solicitó/activó medios animados en la carga inicial: state={state!r}, requests={activated!r}")
        results.append({"routine": name, "posterFirstImages": len(state["media"]), "animatedRequests": len(activated)})
        context.close()
    return {"routines": results, "animatedRequests": sum(item["animatedRequests"] for item in results)}


def validate_exercise_motion_reduced_motion(page, routine_name: str) -> dict:
    """Comprueba los recursos animados de ejercicio y sus pósteres."""
    media_images = page.locator("article.card img.routineExerciseGif")
    expected = 7
    if media_images.count() != expected:
        raise AssertionError(f"{routine_name}: recursos animados esperados={expected}; observados={media_images.count()}")
    page.emulate_media(reduced_motion="reduce")
    reduced = []
    for index in range(media_images.count()):
        image = media_images.nth(index)
        exercise = int(image.evaluate("element => element.closest('article.card')?.dataset.exerciseIndex || '0'"))
        frame = image.locator("xpath=..")
        frame.scroll_into_view_if_needed()
        page.wait_for_function(
            "image => { const poster=image.parentElement?.querySelector('.gifFallback')?.getAttribute('src') || image.dataset.staticSrc || image.getAttribute('data-static-src'); return Boolean(poster) && image.dataset.batteryPaused === 'true' && image.getAttribute('src') === poster; }",
            arg=image.element_handle(),
        )
        fallback = frame.locator(".gifFallback")
        if fallback.count() and (not fallback.is_visible() or not fallback.evaluate("image => image.complete && image.naturalWidth > 0 && image.naturalHeight > 0")):
            raise AssertionError(f"{routine_name}: póster estático ausente o sin decodificar para ejercicio {exercise}")
        reduced.append({"exercise": exercise, "poster": image.get_attribute("src"), "paused": True})
    page.emulate_media(reduced_motion="no-preference")
    resumed = []
    for index in range(media_images.count()):
        image = media_images.nth(index)
        exercise = int(image.evaluate("element => element.closest('article.card')?.dataset.exerciseIndex || '0'"))
        image.scroll_into_view_if_needed()
        page.wait_for_function(
            "image => image.dataset.batteryPaused !== 'true' && image.getAttribute('src') === image.dataset.batteryMotionSrc",
            arg=image.element_handle(),
        )
        assert_animation_changes(page, image)
        resumed.append(exercise)
    return {"mediaPausedWithPoster": reduced, "mediaResumedAndAdvanced": resumed}


def validate_repetition_selector_stability(browser) -> dict:
    """Verifica que elegir repeticiones no desplace el control ni active Quitar."""
    widths = (320, 340, 360, 375, 390, 412)
    results = []
    for routine_name, _sex, _variant in ROUTINES:
        for width in widths:
            context = browser.new_context(
                viewport={"width": width, "height": 850},
                device_scale_factor=2,
                is_mobile=True,
                has_touch=True,
                service_workers="block",
            )
            context.add_init_script("sessionStorage.setItem('gymratik-install-confirmed-v1','true')")
            page = context.new_page()
            page.goto(
                f"http://127.0.0.1:{PORT}/data/rutinas_autocontenidas/canonicas/{quote(routine_name)}",
                wait_until="domcontentloaded",
            )
            page.wait_for_function("document.querySelectorAll('article.card .performanceReps').length > 0")
            page.wait_for_timeout(250)
            measurements = page.evaluate("""() => [...document.querySelectorAll('article.card[data-exercise-index]')].flatMap(card => {
              const field = card.querySelector('.performanceField:has(.performanceReps)');
              const reps = field?.querySelector('.performanceReps');
              const control = field?.querySelector('.performanceRepsControl');
              const clear = field?.querySelector('.performanceRepsActions .performanceClear');
              if (!field || !reps || !control || !clear) return [];
              const relativeBox = node => {
                const rect = node.getBoundingClientRect();
                const origin = field.getBoundingClientRect();
                return {top: rect.top - origin.top, bottom: rect.bottom - origin.top, left: rect.left - origin.left, right: rect.right - origin.left, height: rect.height};
              };
              const before = {control: relativeBox(control), slider: relativeBox(reps), clear: relativeBox(clear), clearHidden: clear.hidden};
              const minimum = Number(reps.min) || 1;
              const maximum = Number(reps.max) || minimum + 8;
              reps.value = String(Math.floor((minimum + maximum) / 2));
              reps.dispatchEvent(new Event('input', {bubbles: true}));
              const after = {control: relativeBox(control), slider: relativeBox(reps), clear: relativeBox(clear), clearHidden: clear.hidden};
              const overlaps = after.clearHidden === false
                && after.clear.left < after.slider.right && after.clear.right > after.slider.left
                && after.clear.top < after.slider.bottom && after.clear.bottom > after.slider.top;
              const belowSelector = after.clearHidden === false && after.clear.top >= after.slider.bottom - 2;
              return [{exercise: card.dataset.exerciseIndex, before, after, overlaps, belowSelector}];
            })""")
            if not measurements:
                context.close()
                raise AssertionError(f"{routine_name} a {width}px: no se encontraron selectores de repeticiones")
            for measurement in measurements:
                slider_shift = abs(measurement["after"]["slider"]["top"] - measurement["before"]["slider"]["top"])
                control_shift = abs(measurement["after"]["control"]["top"] - measurement["before"]["control"]["top"])
                slider_height_change = abs(measurement["after"]["slider"]["height"] - measurement["before"]["slider"]["height"])
                if slider_shift > 2 or control_shift > 2 or slider_height_change > 2:
                    context.close()
                    raise AssertionError(
                        f"{routine_name} {width}px ejercicio {measurement['exercise']}: "
                        f"el selector cambió de geometría al seleccionar repeticiones: {measurement}"
                    )
                if measurement["before"]["clearHidden"] is not True or measurement["after"]["clearHidden"] is not False:
                    context.close()
                    raise AssertionError(f"{routine_name} {width}px: el botón Quitar no cambió de estado como se esperaba: {measurement}")
                if measurement["overlaps"]:
                    context.close()
                    raise AssertionError(f"{routine_name} {width}px ejercicio {measurement['exercise']}: Quitar invade el selector: {measurement}")
                if not measurement["belowSelector"]:
                    context.close()
                    raise AssertionError(f"{routine_name} {width}px ejercicio {measurement['exercise']}: Quitar debe quedar debajo del selector de repeticiones: {measurement}")
            results.append({"routine": routine_name, "viewportWidth": width, "controls": len(measurements), "resetBelowSelector": all(item["belowSelector"] for item in measurements), "maxSelectorShiftPx": round(max(abs(item["after"]["slider"]["top"] - item["before"]["slider"]["top"]) for item in measurements), 2)})
            context.close()
    return {"viewportsPerRoutine": len(widths), "routineViewportChecks": results, "controlsChecked": sum(item["controls"] for item in results)}


def validate_timer_badge_grid(browser) -> dict:
    """Comprueba dos columnas alineadas y sin recorte para las pills temporales."""
    viewports = ((320, 850), (360, 850), (412, 850), (640, 360), (768, 850))
    results = []
    for routine_name, _sex, _variant in ROUTINES:
        for width, height in viewports:
            context = browser.new_context(
                viewport={"width": width, "height": height},
                device_scale_factor=2,
                is_mobile=width <= 640,
                has_touch=width <= 640,
                service_workers="block",
            )
            context.add_init_script("sessionStorage.setItem('gymratik-install-confirmed-v1','true')")
            page = context.new_page()
            page.goto(
                f"http://127.0.0.1:{PORT}/data/rutinas_autocontenidas/canonicas/{quote(routine_name)}",
                wait_until="domcontentloaded",
            )
            page.wait_for_function("document.querySelectorAll('article.card .exerciseTiming .exerciseTimerChip').length > 0")
            page.wait_for_timeout(250)
            measurements = page.evaluate("""() => [...document.querySelectorAll('article.card .exerciseTiming')].map((display, index) => {
              const chips = [...display.querySelectorAll('.exerciseTimerChip:not([hidden])')];
              const examples = [
                ['S1 · 12R · 270 LB', '05:25', 'active-set'],
                ['DESCANSO LISTO', 'Continuar cuando quieras', 'rest'],
                ['PREPARACIÓN', '00:05', 'preparation'],
                ['EJERCICIO', '02:44:01', 'exercise'],
              ];
              chips.slice(0, examples.length).forEach((chip, chipIndex) => {
                const [labelText, valueText, kind] = examples[chipIndex];
                chip.dataset.kind = kind;
                chip.querySelector('.exerciseTimerLabel').textContent = labelText;
                chip.querySelector('.exerciseTimerValue').textContent = valueText;
              });
              const style = getComputedStyle(display);
              const columns = style.gridTemplateColumns.trim().split(/\\s+/).filter(Boolean);
              const box = element => {
                const rect = element.getBoundingClientRect();
                return {x: rect.x, top: rect.top, width: rect.width, height: rect.height};
              };
              const boxes = chips.map(box);
              const alignedPairs = [];
              for (let chipIndex = 0; chipIndex + 1 < boxes.length; chipIndex += 2) {
                alignedPairs.push({topDelta: Math.abs(boxes[chipIndex].top - boxes[chipIndex + 1].top), widthDelta: Math.abs(boxes[chipIndex].width - boxes[chipIndex + 1].width), heightDelta: Math.abs(boxes[chipIndex].height - boxes[chipIndex + 1].height)});
              }
              const lastChip = chips.at(-1);
              const lastSpansRow = Boolean(lastChip && chips.length % 2 === 1 && boxes.at(-1).width > (boxes[0]?.width || 0) * 1.8);
              const textOverflow = chips.flatMap(chip => ['.exerciseTimerLabel', '.exerciseTimerValue'].map(selector => {
                const text = chip.querySelector(selector);
                return text && text.scrollWidth > text.clientWidth + 1 ? {text: text.textContent, scrollWidth: text.scrollWidth, clientWidth: text.clientWidth} : null;
              })).filter(Boolean);
              return {exercise: index + 1, chipCount: chips.length, columns, boxes, alignedPairs, lastSpansRow, textOverflow, containerOverflow: display.scrollWidth > display.clientWidth + 1};
            })""")
            if not measurements:
                context.close()
                raise AssertionError(f"{routine_name} a {width}px: no se encontraron contenedores de pills")
            for measurement in measurements:
                if len(measurement["columns"]) != 2:
                    context.close()
                    raise AssertionError(f"{routine_name} {width}px ejercicio {measurement['exercise']}: el grid no tiene dos columnas: {measurement}")
                if measurement["chipCount"] == 0 or measurement["containerOverflow"] or measurement["textOverflow"]:
                    context.close()
                    raise AssertionError(f"{routine_name} {width}px ejercicio {measurement['exercise']}: pill vacía o contenido recortado: {measurement}")
                if any(max(pair.values()) > 1 for pair in measurement["alignedPairs"]):
                    context.close()
                    raise AssertionError(f"{routine_name} {width}px ejercicio {measurement['exercise']}: pills desalineadas: {measurement}")
                if measurement["chipCount"] % 2 == 1 and not measurement["lastSpansRow"]:
                    context.close()
                    raise AssertionError(f"{routine_name} {width}px ejercicio {measurement['exercise']}: la última pill no aprovecha la fila: {measurement}")
            results.append({"routine": routine_name, "viewport": f"{width}x{height}", "exerciseDisplays": len(measurements), "chipsChecked": sum(item["chipCount"] for item in measurements)})
            context.close()
    return {"viewportsPerRoutine": len(viewports), "routineViewportChecks": results, "exerciseDisplaysChecked": sum(item["exerciseDisplays"] for item in results), "chipsChecked": sum(item["chipsChecked"] for item in results)}


def validate_gamification_series_counter(browser) -> dict:
    """Comprueba que el progreso visible coincide con las series efectivas de cada día."""
    expected_totals = (23, 23, 22, 22)
    results = []
    for (routine_name, _sex, _variant), expected in zip(ROUTINES, expected_totals):
        context = browser.new_context(
            viewport={"width": 412, "height": 915},
            device_scale_factor=2,
            is_mobile=True,
            has_touch=True,
            service_workers="block",
        )
        context.add_init_script("sessionStorage.setItem('gymratik-install-confirmed-v1','true')")
        page = context.new_page()
        page.goto(
            f"http://127.0.0.1:{PORT}/data/rutinas_autocontenidas/canonicas/{quote(routine_name)}",
            wait_until="domcontentloaded",
        )
        page.wait_for_function(
            "document.querySelector('#gamificationSeries')?.textContent.endsWith('series efectivas') === true"
        )
        planned = page.locator(".exerciseTracker").evaluate_all(
            "trackers => trackers.reduce((sum, tracker) => sum + (tracker.dataset.seriesKeys || '').trim().split(/\\s+/).filter(Boolean).length, 0)"
        )
        visible = page.locator("#gamificationSeries").inner_text().strip()
        expected_visible = f"0/{expected} series efectivas"
        warmup_badge = page.locator("#gamificationBadges [data-badge='warmup']")
        if planned != expected or visible != expected_visible:
            context.close()
            raise AssertionError(
                f"{routine_name}: indicador de series no coincide con plan: planned={planned}, visible={visible!r}, expected={expected_visible!r}"
            )
        if warmup_badge.inner_text().strip() != "Calentamiento":
            context.close()
            raise AssertionError(f"{routine_name}: calentamiento no figura como hito independiente")
        results.append({"routine": routine_name, "plannedEffectiveSeries": planned, "visibleCounter": visible})
        context.close()
    return {"daysChecked": len(results), "results": results}


def validate_guided_start_shortcut(browser) -> dict:
    """The first routine action is visible and takes users to its warm-up control."""
    results = []
    for routine_name, _sex, _variant in ROUTINES:
        context = browser.new_context(
            viewport={"width": 390, "height": 844},
            device_scale_factor=2,
            is_mobile=True,
            has_touch=True,
            service_workers="block",
            reduced_motion="reduce",
        )
        context.add_init_script("sessionStorage.setItem('gymratik-install-confirmed-v1','true')")
        page = context.new_page()
        page.goto(
            f"http://127.0.0.1:{PORT}/data/rutinas_autocontenidas/canonicas/{quote(routine_name)}",
            wait_until="domcontentloaded",
        )
        shortcut = page.locator(".routine-start-link")
        if shortcut.count() != 1 or not shortcut.is_visible():
            context.close()
            raise AssertionError(f"{routine_name}: falta el acceso visible al primer paso de la rutina")
        state = shortcut.evaluate(
            "element => {const box=element.getBoundingClientRect();const style=getComputedStyle(element);"
            "return {href:element.getAttribute('href'),label:element.innerText.trim(),top:box.top,bottom:box.bottom,height:box.height,"
            "viewportHeight:innerHeight,transitionDuration:style.transitionDuration,animationName:style.animationName,color:style.color,background:style.backgroundImage}}"
        )
        if state["href"] != "#warmupTracker" or "Empezar por el calentamiento" not in state["label"]:
            context.close()
            raise AssertionError(f"{routine_name}: etiqueta o destino incorrecto: {state}")
        if state["height"] < 48 or state["top"] < 0 or state["bottom"] > state["viewportHeight"]:
            context.close()
            raise AssertionError(f"{routine_name}: la acción inicial es pequeña o queda fuera del primer viewport: {state}")
        if state["transitionDuration"] not in {"0s", "0s, 0s"} or state["animationName"] != "none":
            context.close()
            raise AssertionError(f"{routine_name}: el acceso mantiene movimiento con movimiento reducido: {state}")
        shortcut.click()
        page.wait_for_function("location.hash === '#warmupTracker'")
        target_visible = page.locator("#warmupTracker").evaluate(
            "element => {const box=element.getBoundingClientRect();return box.bottom>0 && box.top<innerHeight}"
        )
        start_button_visible = page.locator("#warmupAction").is_visible()
        if not target_visible or not start_button_visible:
            context.close()
            raise AssertionError(f"{routine_name}: el acceso no lleva a la acción de calentamiento")
        results.append({"routine": routine_name, "visibleBeforeScroll": True, "warmupActionReached": True, "reducedMotion": True})
        context.close()

    motion_context = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="no-preference")
    motion_context.add_init_script("sessionStorage.setItem('gymratik-install-confirmed-v1','true')")
    motion_page = motion_context.new_page()
    motion_page.goto(
        f"http://127.0.0.1:{PORT}/data/rutinas_autocontenidas/canonicas/{quote(ROUTINES[0][0])}",
        wait_until="domcontentloaded",
    )
    full_motion = motion_page.locator(".routine-start-link").evaluate(
        "element => {const style=getComputedStyle(element);return {animationName:style.animationName,animationDuration:style.animationDuration}}"
    )
    if full_motion != {"animationName": "routine-start-enter", "animationDuration": "0.32s"}:
        motion_context.close()
        raise AssertionError(f"El acceso guiado no tiene su llegada breve en modo completo: {full_motion}")
    motion_page.evaluate("document.documentElement.dataset.powerMode='lite'")
    lite_motion_name = motion_page.locator(".routine-start-link").evaluate("element => getComputedStyle(element).animationName")
    motion_context.close()
    if lite_motion_name != "none":
        raise AssertionError(f"El modo Lite conserva movimiento de llegada: {lite_motion_name}")
    return {"daysChecked": len(results), "results": results, "fullMotion": full_motion, "liteAnimation": lite_motion_name}


def validate_mobile_navigation(browser) -> dict:
    """Verify the mobile dock geometry and its real local destinations."""
    context = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    context.add_init_script("sessionStorage.setItem('gymratik-install-confirmed-v1','true');localStorage.setItem('gymratik-network-preference-v2','ask');sessionStorage.setItem('gymratik-network-permission-v1-answer','denied')")
    page = context.new_page()
    page_errors = []
    page.on("pageerror", lambda error: page_errors.append(str(error)))
    page.on("console", lambda message: page_errors.append(f"console {message.type}: {message.text}") if message.type == "error" else None)
    page.on("response", lambda response: page_errors.append(f"response {response.status} {response.headers.get('content-type')} {response.url}") if response.url.endswith("/reconstruction/src/app.mjs") else None)
    page.goto(f"http://127.0.0.1:{PORT}/", wait_until="domcontentloaded")
    page.wait_for_function("!document.documentElement.classList.contains('gymratik-loading')", timeout=15_000)
    try:
        page.locator(".mobile-primary-nav a.gk-train").wait_for(state="visible", timeout=5_000)
    except Exception as error:
        state = page.evaluate("() => ({url:location.href,installed:document.documentElement.dataset.gymratikInstalled,loading:document.documentElement.className,nav:document.querySelector('.mobile-primary-nav')?.innerText,alert:document.querySelector('[role=alert]')?.innerText})")
        state["errors"] = page_errors
        state["moduleProbe"] = page.evaluate("async()=>{try{await import('./reconstruction/src/app.mjs');return 'ok'}catch(error){return {name:error.name,message:error.message,stack:error.stack}}}")
        state["source"] = page.evaluate("async()=>{const response=await fetch('./reconstruction/src/app.mjs');const source=await response.text();return {status:response.status,length:source.length,first:source.slice(0,120),last:source.slice(-80),codes:[...source.slice(0,10)].map(char=>char.codePointAt(0))}}")
        raise AssertionError(f"La app instalada no terminó de montar la navegación: {state}") from error
    navigation = page.get_by_role("navigation", name="Navegación principal")
    checked = []
    for width in (320, 360, 390, 560):
        page.set_viewport_size({"width": width, "height": 844})
        if not navigation.is_visible():
            context.close()
            raise AssertionError(f"La navegación móvil no aparece a {width}px")
        links = navigation.get_by_role("link")
        if links.count() != 5:
            context.close()
            raise AssertionError(f"Se esperaban cinco destinos móviles a {width}px; se encontraron {links.count()}")
        geometry = navigation.evaluate("nav => { const box=nav.getBoundingClientRect(); return {left:box.left,right:box.right,bottom:box.bottom,height:box.height,paddingBottom:getComputedStyle(document.body).paddingBottom,scrollWidth:document.documentElement.scrollWidth,viewportWidth:innerWidth,links:[...nav.querySelectorAll('a')].map(link=>({label:link.innerText,height:link.getBoundingClientRect().height,width:link.getBoundingClientRect().width}))}; }")
        if abs(geometry["bottom"] - 844) > 1 or geometry["scrollWidth"] > width + 1 or any(item["height"] < 48 for item in geometry["links"]):
            context.close()
            raise AssertionError(f"La barra invade el viewport, se desborda o tiene targets pequeños a {width}px: {geometry}")
        checked.append({"width": width, "targets": len(geometry["links"]), "minTargetHeight": min(item["height"] for item in geometry["links"])})

    page.set_viewport_size({"width": 390, "height": 400})
    if navigation.is_visible() or page.locator("body").evaluate("body => parseFloat(getComputedStyle(body).paddingBottom)") != 0:
        context.close()
        raise AssertionError("La barra debe ocultarse y liberar espacio en horizontal con poca altura")
    page.set_viewport_size({"width": 561, "height": 844})
    if navigation.is_visible():
        context.close()
        raise AssertionError("La barra móvil debe estar oculta fuera de su breakpoint")

    page.set_viewport_size({"width": 390, "height": 844})
    navigation.get_by_role("link", name="Progreso").click()
    page.wait_for_url("**/#progress")
    page.wait_for_function("document.body.dataset.view === 'progress' && document.querySelector('.mobile-primary-nav a[aria-current=page]')?.textContent.includes('Progreso')", timeout=10_000)
    current = navigation.get_by_role("link", name="Progreso")
    if not current.is_visible() or current.get_attribute("aria-current") != "page":
        context.close()
        raise AssertionError("Progreso no identifica el destino activo en la barra móvil")
    page.locator("#gk-history").wait_for(state="visible", timeout=5_000)
    navigation.get_by_role("link", name="Plan").click()
    page.wait_for_url("**/#routines")
    page.wait_for_function("document.body.dataset.view === 'plan' && document.querySelector('.mobile-primary-nav a[aria-current=page]')?.textContent.includes('Plan')", timeout=10_000)
    if not page.get_by_role("navigation", name="Navegación principal").is_visible():
        context.close()
        raise AssertionError("La navegación no aparece al volver del historial a la portada")
    page.evaluate("window.scrollTo({top:document.documentElement.scrollHeight,behavior:'instant'})")
    page.wait_for_timeout(60)
    home_footer = page.locator("footer").last.evaluate("footer => ({bottom:footer.getBoundingClientRect().bottom,navTop:document.querySelector('.mobile-primary-nav').getBoundingClientRect().top})")
    if home_footer["bottom"] > home_footer["navTop"] + 1:
        context.close()
        raise AssertionError(f"La navegación móvil cubre el pie de la portada: {home_footer}")
    context.close()
    return {"viewports": checked, "landscapeLowHeightHidden": True, "routesChecked": ["./records.html", "./#routines"]}


def main() -> None:
    global SCREENSHOT_DIR, PORT
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screenshot-dir", type=Path, default=SCREENSHOT_DIR, help="opcional: guarda capturas de actividad y fallbacks en viewport móvil")
    parser.add_argument("--responsive-only", action="store_true", help="ejecuta solo la matriz de tamaños móviles")
    parser.add_argument("--resources-only", action="store_true", help="valida imágenes, proporciones y legibilidad de las cuatro rutinas")
    parser.add_argument("--functional-only", action="store_true", help="ejecuta los flujos funcionales táctiles de las cuatro rutinas")
    parser.add_argument("--celebration-only", action="store_true", help="valida la mascota persistente de una sesión completada en las cuatro rutinas")
    parser.add_argument("--mascot-motion-only", action="store_true", help="decodifica en Chromium las 27 secuencias WebP y comprueba cambios reales entre cuadros")
    parser.add_argument("--cover-only", action="store_true", help="valida y captura la animación de portada en movimiento y con movimiento reducido")
    parser.add_argument("--navigation-only", action="store_true", help="valida navegación móvil entre portada, historial y secciones principales")
    parser.add_argument("--day", type=int, choices=range(1, 5), help="limita el E2E funcional a un día para diagnóstico reproducible")
    parser.add_argument("--offline-only", action="store_true", help="ejecuta solo la validación offline del precache y rutas profundas")
    parser.add_argument("--quote-only", action="store_true", help="valida rotación de citas atribuidas, fuentes, retratos locales, crédito visible y layout móvil")
    parser.add_argument("--configuration-only", action="store_true", help="valida preferencias de red, perfil y persistencia")
    parser.add_argument("--first-run-only", action="store_true", help="valida la primera visita móvil, el CTA principal y el acceso a ajustes sin abrir el perfil")
    parser.add_argument("--load-warning-only", action="store_true", help="valida solo la confirmación de cargas sospechosas kg/lb")
    parser.add_argument("--plate-picker-only", action="store_true", help="valida el layout móvil del selector de discos en las cuatro rutinas")
    parser.add_argument("--machine-pending-layer-only", action="store_true", help="valida en móvil que el selector de máquina ocupada quede por encima del velo ámbar")
    parser.add_argument("--interaction-feedback-only", action="store_true", help="valida foco por teclado, bloqueo reversible y microanimaciones finitas en las cuatro rutinas")
    parser.add_argument("--repetition-layout-only", action="store_true", help="verifica en los cuatro días que seleccionar repeticiones no mueva el selector hacia Quitar")
    parser.add_argument("--badge-grid-only", action="store_true", help="verifica que las pills del cronómetro ocupen dos columnas alineadas en los cuatro días")
    parser.add_argument("--gamification-only", action="store_true", help="verifica que el progreso gamificado muestre las series efectivas reales de cada rutina")
    parser.add_argument("--guided-start-only", action="store_true", help="verifica el acceso móvil al primer paso de cada rutina y movimiento reducido")
    args = parser.parse_args()
    SCREENSHOT_DIR = args.screenshot_dir
    server = create_isolated_server()
    PORT = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    results = []
    shared_real_time_hold_checks = None
    try:
        with sync_playwright() as playwright:
            browser = launch_browser(playwright)
            if args.repetition_layout_only:
                result = validate_repetition_selector_stability(browser)
                browser.close()
                print(json.dumps({"status": "E2E_REPETITION_LAYOUT_OK", **result}, ensure_ascii=False, indent=2))
                return
            if args.badge_grid_only:
                result = validate_timer_badge_grid(browser)
                browser.close()
                print(json.dumps({"status": "E2E_BADGE_GRID_OK", **result}, ensure_ascii=False, indent=2))
                return
            if args.gamification_only:
                result = validate_gamification_series_counter(browser)
                browser.close()
                print(json.dumps({"status": "E2E_GAMIFICATION_OK", **result}, ensure_ascii=False, indent=2))
                return
            if args.guided_start_only:
                result = validate_guided_start_shortcut(browser)
                browser.close()
                print(json.dumps({"status": "E2E_GUIDED_START_OK", **result}, ensure_ascii=False, indent=2))
                return
            if args.offline_only:
                result = validate_installed_offline_package(browser)
                browser.close()
                print(json.dumps({"status": "E2E_OFFLINE_OK", "result": result}, ensure_ascii=False, indent=2))
                return
            if args.navigation_only:
                result = validate_mobile_navigation(browser)
                browser.close()
                print(json.dumps({"status": "E2E_NAVIGATION_OK", **result}, ensure_ascii=False, indent=2))
                return
            if args.machine_pending_layer_only:
                checked = []
                for name, sex, _variant in ROUTINES:
                    checked.append(validate_machine_pending_layer(browser, name, sex))
                browser.close()
                print(json.dumps({"status": "E2E_MACHINE_PENDING_LAYER_OK", "routines": checked}, ensure_ascii=False, indent=2))
                return
            if args.interaction_feedback_only:
                checked = [validate_keyboard_focus_and_finite_feedback(browser, name, sex) for name, sex, _variant in ROUTINES]
                browser.close()
                print(json.dumps({"status": "E2E_INTERACTION_FEEDBACK_OK", "routines": checked}, ensure_ascii=False, indent=2))
                return
            if args.load_warning_only:
                result = validate_suspicious_load_confirmation(browser, ROUTINES[0][0])
                browser.close()
                print(json.dumps({"status": "E2E_LOAD_WARNING_OK", "result": result}, ensure_ascii=False, indent=2))
                return
            if args.configuration_only:
                result = validate_configuration(browser)
                browser.close()
                print(json.dumps({"status": "E2E_CONFIGURATION_OK", "result": result}, ensure_ascii=False, indent=2))
                return
            if args.first_run_only:
                result = validate_first_run_home(browser)
                browser.close()
                print(json.dumps({"status": "E2E_FIRST_RUN_HOME_OK", "result": result}, ensure_ascii=False, indent=2))
                return
            if args.celebration_only:
                results = [validate_completed_session_celebration(browser, name, sex, variant) for name, sex, variant in ROUTINES]
                browser.close()
                print(json.dumps({"status": "E2E_CELEBRATION_OK", "days": len(results), "results": results}, ensure_ascii=False, indent=2))
                return
            if args.mascot_motion_only:
                result = validate_mascot_motion_assets(browser)
                browser.close()
                print(json.dumps({"status": "E2E_MASCOT_MOTION_OK", **result}, ensure_ascii=False, indent=2))
                return
            focused_run = args.resources_only or args.functional_only or args.responsive_only or args.quote_only or args.configuration_only or args.plate_picker_only or args.machine_pending_layer_only or args.mascot_motion_only
            if focused_run:
                cover_animation = None
            else:
                print("Sintético: portada y animación de bienvenida", flush=True)
                cover_animation = validate_home_cover_animation(browser)
            if args.cover_only:
                browser.close()
                print(json.dumps({"status": "E2E_COVER_OK", "coverAnimation": cover_animation}, ensure_ascii=False, indent=2))
                return
            if args.quote_only:
                quote_card = validate_motivation_card(browser)
                browser.close()
                print(json.dumps({"status": "E2E_QUOTE_OK", "quoteCard": quote_card}, ensure_ascii=False, indent=2))
                return
            if args.plate_picker_only:
                routines = ROUTINES if args.day is None else [ROUTINES[args.day - 1]]
                plate_picker = validate_plate_picker_layout(browser, routines)
                browser.close()
                print(json.dumps({"status": "E2E_PLATE_PICKER_OK", "viewports": plate_picker}, ensure_ascii=False, indent=2))
                return
            suspicious_load = None
            if args.resources_only:
                print("Sintético: recursos visuales de las cuatro rutinas", flush=True)
                results = validate_resource_pages(browser)
                lite_media = validate_lite_initial_media_requests(browser)
                plate_picker = validate_plate_picker_layout(browser)
                quote_card = None
                responsive = None
                offline = None
            else:
                quote_card = None
                responsive = None if args.functional_only else validate_responsive_layout(browser)
            cardio_skip_keyboard = None
            if not args.responsive_only and not args.resources_only:
                routines = ROUTINES if args.day is None else [ROUTINES[args.day - 1]]
                if args.day is None or args.day == 1:
                    print("Sintético: omisión de cardio por teclado y cancelación temprana", flush=True)
                    cardio_skip_keyboard = validate_cardio_skip_keyboard(browser, routines[0][0])
                if routines:
                    # The hold controller and selectors are shared by all canonical
                    # pages; validate real wall-clock fill once, while each day's
                    # functional flow still verifies its actions with the test clock.
                    hold_browser = launch_browser(playwright)
                    try:
                        shared_real_time_hold_checks = {
                            "routine": routines[0][0],
                            "skip": validate_real_skip_hold_animation(hold_browser, routines[0][0]),
                            "rest": validate_real_rest_hold_animation(hold_browser, routines[0][0]),
                        }
                    finally:
                        hold_browser.close()
                for name, sex, variant in routines:
                    print(f"Sintético: E2E funcional {name}", flush=True)
                    day_result = validate_day(browser, name, sex, variant)
                    print(f"Sintético: inventario, recursos, calentamiento, series y persistencia validados para {name}", flush=True)
                    day_result.update(validate_primary_set_buttons(browser, name, sex))
                    print(f"Sintético: botones de serie y cambios de ejercicio validados para {name}", flush=True)
                    day_result.update(validate_every_effective_series(browser, name, sex))
                    print(f"Sintético: series efectivas validadas para {name}", flush=True)
                    day_result.update(validate_completed_session_celebration(browser, name, sex, variant))
                    results.append(day_result)
                    print(f"Sintético: día validado {name}", flush=True)
                print("Sintético: confirmación de carga sospechosa kg/lb", flush=True)
                suspicious_load = validate_suspicious_load_confirmation(browser, ROUTINES[0][0])
                offline = None if args.functional_only else validate_installed_offline_package(browser)
            else:
                offline = None
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)
    print(json.dumps({"status": "E2E_ROUTINES_OK", "days": len(results), "results": results, "sharedRealTimeHoldChecks": shared_real_time_hold_checks, "liteMediaRequests": lite_media if args.resources_only else None, "cardioSkipKeyboard": cardio_skip_keyboard, "suspiciousLoad": suspicious_load, "platePicker": plate_picker if args.resources_only else None, "coverAnimation": cover_animation, "quoteCard": quote_card, "responsive": responsive, "offlinePackage": offline}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
