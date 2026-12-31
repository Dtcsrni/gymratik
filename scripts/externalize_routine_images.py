"""Externaliza imágenes raster embebidas en HTML canónico sin recodificarlas."""

from __future__ import annotations

import base64
import hashlib
import os
import re
import tempfile
from pathlib import Path


IMAGE_TAG_RE = re.compile(r"<img\b[^>]*>", re.IGNORECASE | re.DOTALL)
DATA_SOURCE_RE = re.compile(
    r"(?P<prefix>\bsrc\s*=\s*)(?P<quote>[\"'])"
    r"data:image/(?P<mime>jpeg|png);base64,(?P<payload>[^\"']+)"
    r"(?P=quote)",
    re.IGNORECASE,
)
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def image_format(content: bytes) -> tuple[str, str]:
    """Return the encoded image format and canonical file extension."""
    if content.startswith(PNG_SIGNATURE):
        return "png", ".png"
    if content.startswith(b"\xff\xd8\xff"):
        return "jpeg", ".jpg"
    if len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return "webp", ".webp"
    raise ValueError("La imagen embebida no tiene una firma PNG, JPEG o WebP reconocida")


def _existing_assets(asset_directory: Path) -> dict[tuple[str, str], Path]:
    assets: dict[tuple[str, str], Path] = {}
    if not asset_directory.is_dir():
        return assets
    for candidate in sorted(asset_directory.iterdir()):
        if not candidate.is_file():
            continue
        try:
            content = candidate.read_bytes()
            kind, extension = image_format(content)
        except (OSError, ValueError):
            continue
        if candidate.suffix.lower() != extension:
            continue
        assets.setdefault((hashlib.sha256(content).hexdigest(), kind), candidate)
    return assets


def _write_asset(asset_path: Path, content: bytes) -> None:
    asset_path.parent.mkdir(parents=True, exist_ok=True)
    if asset_path.exists():
        if asset_path.read_bytes() != content:
            raise ValueError(f"Conflicto de contenido en recurso derivado: {asset_path.name}")
        return
    with tempfile.NamedTemporaryFile(
        prefix=f"{asset_path.stem}.",
        suffix=asset_path.suffix,
        dir=asset_path.parent,
        delete=False,
    ) as handle:
        temporary_path = Path(handle.name)
        handle.write(content)
        handle.flush()
        os.fsync(handle.fileno())
    try:
        os.replace(temporary_path, asset_path)
    finally:
        temporary_path.unlink(missing_ok=True)


def externalize_routine_images(html_path: Path, routine_root: Path) -> int:
    """Replace raster ``data:`` image sources with deduplicated local assets.

    The source bytes are preserved exactly. New names use their SHA-256 and
    their real encoded format, even when the legacy data URI declared the
    wrong MIME type. Extracted images become lazy and asynchronously decoded
    unless the source tag already specifies those attributes.
    """
    html_path = html_path.resolve()
    routine_root = routine_root.resolve()
    if not html_path.is_relative_to(routine_root):
        raise ValueError("La página canónica debe permanecer dentro de la raíz de rutinas")
    asset_directory = routine_root / "recursos_embebidos"
    existing = _existing_assets(asset_directory)
    externalized = 0

    def replace_tag(tag_match: re.Match[str]) -> str:
        nonlocal externalized
        tag = tag_match.group(0)
        source_match = DATA_SOURCE_RE.search(tag)
        if source_match is None:
            return tag
        try:
            content = base64.b64decode(source_match.group("payload"), validate=True)
        except (ValueError, base64.binascii.Error) as error:
            raise ValueError(f"Base64 de imagen inválido en {html_path.name}") from error
        kind, extension = image_format(content)
        digest = hashlib.sha256(content).hexdigest()
        asset_path = existing.get((digest, kind))
        if asset_path is None:
            asset_path = asset_directory / f"inline-{digest}{extension}"
            _write_asset(asset_path, content)
            existing[(digest, kind)] = asset_path
        relative_path = Path(os.path.relpath(asset_path, html_path.parent)).as_posix()
        new_source = (
            f'{source_match.group("prefix")}{source_match.group("quote")}'
            f'{relative_path}{source_match.group("quote")}'
        )
        tag = tag[:source_match.start()] + new_source + tag[source_match.end():]
        if not re.search(r"\bloading\s*=", tag, re.IGNORECASE):
            tag = re.sub(r"/?>$", lambda match: ' loading="lazy"' + match.group(0), tag)
        if not re.search(r"\bdecoding\s*=", tag, re.IGNORECASE):
            tag = re.sub(r"/?>$", lambda match: ' decoding="async"' + match.group(0), tag)
        externalized += 1
        return tag

    original = html_path.read_text(encoding="utf-8")
    updated = IMAGE_TAG_RE.sub(replace_tag, original)
    if updated != original:
        with tempfile.NamedTemporaryFile(
            prefix=f"{html_path.stem}.",
            suffix=html_path.suffix,
            dir=html_path.parent,
            delete=False,
            mode="w",
            encoding="utf-8",
            newline="\n",
        ) as handle:
            temporary_path = Path(handle.name)
            handle.write(updated)
        try:
            os.replace(temporary_path, html_path)
        finally:
            temporary_path.unlink(missing_ok=True)
    return externalized
