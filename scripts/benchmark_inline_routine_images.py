"""Mide carga inicial de rutinas antes/después de externalizar fotos raster.

Uso: python scripts/benchmark_inline_routine_images.py --base-ref <sha>
Playwright y Chromium deben coincidir con las dependencias fijadas del repo.
"""

from __future__ import annotations

import argparse
import importlib.metadata
import json
import statistics
import subprocess
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
ROUTES = {
    1: "/data/rutinas_autocontenidas/canonicas/Rutina_Dia_1_Espalda_Biceps_V1.html",
    2: "/data/rutinas_autocontenidas/canonicas/Rutina_Dia_2_Pierna_Gluteo_V1.html",
}


def source_at(reference: str, relative_path: str) -> bytes:
    result = subprocess.run(
        ["git", "show", f"{reference}:{relative_path}"],
        cwd=ROOT,
        check=True,
        capture_output=True,
    )
    return result.stdout


def create_server(overrides: dict[str, bytes]) -> ThreadingHTTPServer:
    class BenchmarkHandler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(ROOT), **kwargs)

        def end_headers(self) -> None:
            self.send_header("Cache-Control", "no-store")
            super().end_headers()

        def do_GET(self) -> None:
            path = self.path.split("?", 1)[0]
            content = overrides.get(path)
            if content is None:
                super().do_GET()
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

        def log_message(self, _format, *_args) -> None:
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), BenchmarkHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def measure(browser, base_url: str, day: int, samples: int, width: int, height: int) -> list[dict[str, float | int]]:
    results: list[dict[str, float | int]] = []
    for sample in range(1, samples + 1):
        context = browser.new_context(
            viewport={"width": width, "height": height},
            service_workers="block",
        )
        try:
            page = context.new_page()
            response = page.goto(f"{base_url}{ROUTES[day]}", wait_until="load", timeout=30_000)
            if response is None or response.status != 200:
                raise RuntimeError(f"Día {day}: la página respondió {response.status if response else 'sin respuesta'}")
            document_bytes = len(response.body())
            values = page.evaluate("""() => {
              const navigation = performance.getEntriesByType('navigation')[0];
              const images = [...document.images];
              const inline = images.filter(image => (image.getAttribute('src') || '').startsWith('data:image/'));
              const externalized = images.filter(image => (image.getAttribute('src') || '').includes('/recursos_embebidos/'));
              const requests = performance.getEntriesByType('resource')
                .filter(resource => resource.name.includes('/recursos_embebidos/'));
              return {
                domContentLoadedMs: navigation.domContentLoadedEventEnd - navigation.startTime,
                loadEventMs: navigation.loadEventEnd - navigation.startTime,
                imagesInDocument: images.length,
                loadedImages: images.filter(image => image.complete && image.naturalWidth > 0).length,
                inlineDataUriImages: inline.length,
                externalizedImages: externalized.length,
                externalizedRequests: requests.length,
                externalizedLoaded: externalized.filter(image => image.complete && image.naturalWidth > 0).length,
              };
            }""")
            results.append({"sample": sample, "documentBytes": document_bytes, **values})
        finally:
            context.close()
    return results


def medians(results: list[dict[str, float | int]]) -> dict[str, float]:
    keys = (
        "domContentLoadedMs", "loadEventMs", "documentBytes", "imagesInDocument",
        "loadedImages", "inlineDataUriImages", "externalizedImages",
        "externalizedRequests", "externalizedLoaded",
    )
    return {key: round(statistics.median(float(item[key]) for item in results), 2) for key in keys}


def run(args: argparse.Namespace) -> dict[str, object]:
    baseline_overrides = {route: source_at(args.base_ref, route.lstrip("/")) for route in ROUTES.values()}
    baseline_server = create_server(baseline_overrides)
    candidate_server = create_server({})
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            try:
                report: dict[str, object] = {
                    "baseRef": args.base_ref,
                    "candidateSha": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                    "candidateTrackedWorktreeDirty": bool(subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=no"], cwd=ROOT, text=True).strip()),
                    "browser": browser.version,
                    "playwright": importlib.metadata.version("playwright"),
                    "viewport": {"width": args.width, "height": args.height},
                    "samplesPerDayAndRevision": args.samples,
                    "days": {},
                }
                days: dict[str, object] = report["days"]  # type: ignore[assignment]
                for day in ROUTES:
                    baseline = measure(browser, f"http://127.0.0.1:{baseline_server.server_port}", day, args.samples, args.width, args.height)
                    candidate = measure(browser, f"http://127.0.0.1:{candidate_server.server_port}", day, args.samples, args.width, args.height)
                    days[str(day)] = {
                        "baseline": medians(baseline),
                        "candidate": medians(candidate),
                        "runs": {"baseline": baseline, "candidate": candidate},
                    }
                return report
            finally:
                browser.close()
    finally:
        baseline_server.shutdown()
        baseline_server.server_close()
        candidate_server.shutdown()
        candidate_server.server_close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-ref", required=True)
    parser.add_argument("--samples", type=int, default=5)
    parser.add_argument("--width", type=int, default=390)
    parser.add_argument("--height", type=int, default=844)
    args = parser.parse_args()
    if args.samples < 1 or args.width < 320 or args.height < 320:
        parser.error("se requiere samples >= 1 y viewport >= 320×320")
    print(json.dumps(run(args), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
