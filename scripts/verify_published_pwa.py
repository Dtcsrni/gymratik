from __future__ import annotations

import argparse
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urljoin, urlsplit
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
TIMEOUT_SECONDS = 20
RESOURCE_WORKERS = 12


class VerificationError(RuntimeError):
    """La versión publicada aún no coincide con el lanzamiento esperado."""


def read_release(root: Path) -> tuple[dict, dict]:
    try:
        version = json.loads((root / "app-version.json").read_text(encoding="utf-8"))
        manifest = json.loads((root / "release-manifest.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise VerificationError(f"No se pudo leer el lanzamiento local: {exc}") from exc
    if not isinstance(version, dict) or not isinstance(version.get("version"), str):
        raise VerificationError("app-version.json no declara una versión válida")
    if (
        not isinstance(manifest, dict)
        or manifest.get("schemaVersion") != 1
        or manifest.get("version") != version["version"]
        or not isinstance(manifest.get("buildId"), str)
        or not isinstance(manifest.get("resources"), list)
        or not manifest["resources"]
    ):
        raise VerificationError("release-manifest.json no coincide con app-version.json")
    return version, manifest


def _url(base_url: str, path: str, build_id: str | None = None) -> str:
    parts = urlsplit(path)
    if parts.scheme or parts.netloc or parts.query or parts.fragment or path.startswith("/"):
        raise VerificationError(f"Ruta de lanzamiento inválida: {path}")
    if ".." in unquote(path).split("/"):
        raise VerificationError(f"Ruta fuera del paquete de lanzamiento: {path}")
    url = urljoin(base_url.rstrip("/") + "/", path.removeprefix("./"))
    base_path = urlsplit(base_url).path.rstrip("/") + "/"
    if not urlsplit(url).path.startswith(base_path):
        raise VerificationError(f"Ruta fuera del sitio publicado: {path}")
    if build_id:
        url += ("&" if "?" in url else "?") + "pwa_verify=" + build_id
    return url


def _fetch(url: str, method: str = "GET") -> bytes:
    request = Request(
        url,
        method=method,
        headers={"Cache-Control": "no-cache", "User-Agent": "Gymratik-PWA-release-check/1"},
    )
    try:
        with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            final = urlsplit(response.geturl())
            original = urlsplit(url)
            if (final.scheme, final.netloc) != (original.scheme, original.netloc):
                raise VerificationError(f"Redirección fuera del sitio esperado: {url}")
            if response.status != 200:
                raise VerificationError(f"HTTP {response.status}: {url}")
            return response.read() if method == "GET" else b""
    except (HTTPError, URLError, TimeoutError, OSError) as exc:
        raise VerificationError(f"No se pudo consultar {url}: {exc}") from exc


def _json_at(url: str) -> dict:
    try:
        value = json.loads(_fetch(url).decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise VerificationError(f"JSON inválido publicado en {url}: {exc}") from exc
    if not isinstance(value, dict):
        raise VerificationError(f"Se esperaba un objeto JSON en {url}")
    return value


def _check_metadata(base_url: str, version: dict, manifest: dict) -> None:
    build_id = manifest["buildId"]
    published_version = _json_at(_url(base_url, "app-version.json", build_id))
    published_manifest = _json_at(_url(base_url, "release-manifest.json", build_id))
    if published_version != version:
        raise VerificationError(f"app-version.json publicado difiere: {published_version}")
    if published_manifest != manifest:
        raise VerificationError(
            "release-manifest.json publicado no coincide con el commit "
            f"(esperado {manifest['version']}/{build_id}, recibido "
            f"{published_manifest.get('version')}/{published_manifest.get('buildId')})"
        )

    worker = _fetch(_url(base_url, "sw.js", build_id)).decode("utf-8")
    homepage = _fetch(_url(base_url, "index.html", build_id)).decode("utf-8")
    checks = (
        (re.search(r"^const APP_VERSION = ['\"]([^'\"]+)", worker, re.MULTILINE), version["version"], "sw.js APP_VERSION"),
        (re.search(r"^const BUILD_ID = ['\"]([^'\"]+)", worker, re.MULTILINE), build_id, "sw.js BUILD_ID"),
    )
    for match, expected, label in checks:
        if not match or match.group(1) != expected:
            raise VerificationError(f"{label} publicado no coincide con {expected}")
    if f"v{version['version']}" not in homepage:
        raise VerificationError("La portada publicada no muestra la versión esperada")


def _check_resources(base_url: str, manifest: dict) -> int:
    paths = sorted({resource["url"] for resource in manifest["resources"]})
    urls = [_url(base_url, path, manifest["buildId"]) for path in paths]
    errors: list[str] = []
    with ThreadPoolExecutor(max_workers=RESOURCE_WORKERS) as executor:
        pending = {executor.submit(_fetch, url, "HEAD"): url for url in urls}
        for future in as_completed(pending):
            try:
                future.result()
            except VerificationError as exc:
                errors.append(str(exc))
    if errors:
        sample = "; ".join(errors[:5])
        remaining = len(errors) - min(len(errors), 5)
        suffix = f"; y {remaining} más" if remaining else ""
        raise VerificationError(f"{len(errors)} recursos precargados fallaron: {sample}{suffix}")
    return len(urls)


def verify_once(base_url: str, version: dict, manifest: dict) -> int:
    _check_metadata(base_url, version, manifest)
    return _check_resources(base_url, manifest)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Compara los archivos PWA publicados con el lanzamiento local."
    )
    parser.add_argument("--base-url", required=True, help="URL base pública, con ruta del sitio")
    parser.add_argument("--repo-root", type=Path, default=ROOT)
    parser.add_argument("--attempts", type=int, default=12)
    parser.add_argument("--delay-seconds", type=int, default=10)
    args = parser.parse_args()
    parsed_base = urlsplit(args.base_url)
    if parsed_base.scheme != "https" or not parsed_base.netloc:
        parser.error("--base-url debe ser una URL HTTPS absoluta")
    if args.attempts < 1 or args.delay_seconds < 0:
        parser.error("--attempts debe ser positivo y --delay-seconds no negativo")

    try:
        version, manifest = read_release(args.repo_root)
        last_error = None
        for attempt in range(1, args.attempts + 1):
            try:
                count = verify_once(args.base_url, version, manifest)
                print(
                    f"PUBLICACIÓN VERIFICADA: Gymratik {version['version']} "
                    f"({manifest['buildId']}); {count} rutas precargadas responden HTTP 200."
                )
                return 0
            except VerificationError as exc:
                last_error = exc
                print(f"Intento {attempt}/{args.attempts}: {exc}", file=sys.stderr)
                if attempt < args.attempts:
                    time.sleep(args.delay_seconds)
        print(f"La publicación no convergió: {last_error}", file=sys.stderr)
        return 1
    except VerificationError as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
