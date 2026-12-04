#!/usr/bin/env python3
"""Comprime recursos raster estáticos publicados sin alterar sus dimensiones.

La operación es conservadora: no reescribe medios animados; solo reemplaza un
recurso estático más pequeño que mantiene PSNR mínimo para formatos con pérdida.
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import math
import re
import tempfile
from pathlib import Path
from pathlib import PurePosixPath

from PIL import Image, ImageChops, ImageSequence, ImageStat


RASTER_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".webp"}
DATA_URI_RE = re.compile(
    r"data:(image/(?:png|jpe?g|gif|webp));base64,([A-Za-z0-9+/=]+)",
    re.IGNORECASE,
)


def _save_gif(image: Image.Image, output: io.BytesIO) -> None:
    frames = [frame.copy() for frame in ImageSequence.Iterator(image)]
    durations = [
        frame.info.get("duration", image.info.get("duration", 100)) for frame in ImageSequence.Iterator(image)
    ]
    if not frames:
        frames = [image.copy()]
        durations = [image.info.get("duration", 100)]
    first, *rest = frames
    kwargs = {
        "format": "GIF",
        "save_all": True,
        "append_images": rest,
        "duration": durations,
        "loop": image.info.get("loop", 0),
        "optimize": True,
    }
    if "transparency" in image.info:
        kwargs["transparency"] = image.info["transparency"]
    first.save(output, **kwargs)


def _encode(image: Image.Image, mime: str, extension: str, quality: int = 95) -> bytes:
    output = io.BytesIO()
    mime = mime.lower()
    metadata = {
        key: image.info[key]
        for key in ("icc_profile", "exif")
        if image.info.get(key)
    }
    if mime == "image/gif" or extension.lower() == ".gif":
        _save_gif(image, output)
    elif mime in {"image/jpeg", "image/jpg"} or extension.lower() in {".jpg", ".jpeg"}:
        rgb = image.convert("RGB") if image.mode not in {"RGB", "L"} else image
        rgb.save(output, format="JPEG", quality=quality, optimize=True, progressive=True, **metadata)
    elif mime == "image/webp" or extension.lower() == ".webp":
        frames = [frame.copy() for frame in ImageSequence.Iterator(image)]
        if not frames:
            frames = [image.copy()]
        frames = [frame.convert("RGBA" if "A" in frame.getbands() else "RGB") for frame in frames]
        durations = [
            frame.info.get("duration", image.info.get("duration", 100))
            for frame in ImageSequence.Iterator(image)
        ]
        kwargs = {"format": "WEBP", "quality": quality, "method": 6, **metadata}
        if len(frames) > 1:
            kwargs.update(
                save_all=True,
                append_images=frames[1:],
                duration=durations,
                loop=image.info.get("loop", 0),
            )
        frames[0].save(output, **kwargs)
    else:
        image.save(output, format="PNG", optimize=True, compress_level=9, **metadata)
    return output.getvalue()


def _compressed_bytes(raw: bytes, mime: str, extension: str, quality: int = 95) -> bytes:
    with Image.open(io.BytesIO(raw)) as image:
        return _encode(image, mime, extension, quality)


def _frame_count(raw: bytes) -> int:
    with Image.open(io.BytesIO(raw)) as image:
        return getattr(image, "n_frames", 1)


def _dimensions(raw: bytes) -> tuple[int, int]:
    with Image.open(io.BytesIO(raw)) as image:
        return image.size


def _psnr(original: bytes, candidate: bytes) -> float:
    """Compara una imagen estática decodificada sin cambiar sus dimensiones."""
    with Image.open(io.BytesIO(original)) as source, Image.open(io.BytesIO(candidate)) as output:
        if source.size != output.size or getattr(source, "n_frames", 1) != 1 or getattr(output, "n_frames", 1) != 1:
            return 0.0
        mode = "RGBA" if "A" in source.getbands() or "A" in output.getbands() else "RGB"
        difference = ImageChops.difference(source.convert(mode), output.convert(mode))
        rms = ImageStat.Stat(difference).rms
        mse = sum(value * value for value in rms) / len(rms)
    return math.inf if mse == 0 else 10 * math.log10((255 * 255) / mse)


def _format_bytes(value: int) -> str:
    units = ("B", "KB", "MB", "GB")
    number = float(value)
    for unit in units:
        if number < 1024 or unit == units[-1]:
            return f"{number:.2f} {unit}"
        number /= 1024
    return f"{value} B"


def _replace_external(
    path: Path, apply: bool, quality: int = 95, minimum_psnr: float = 42.0
) -> tuple[int, int, bool, str]:
    original = path.read_bytes()
    try:
        with Image.open(io.BytesIO(original)) as image:
            mime = Image.MIME.get(image.format, "")
            if getattr(image, "n_frames", 1) > 1:
                return len(original), len(original), False, "animated"
        compressed = _compressed_bytes(original, mime, path.suffix, quality)
    except Exception as exc:  # pragma: no cover - reports malformed optional assets
        print(f"SKIP {path}: {exc}")
        return len(original), len(original), False, "error"
    if _dimensions(original) != _dimensions(compressed):
        return len(original), len(original), False, "dimensions"
    if path.suffix.lower() in {".jpg", ".jpeg", ".webp"} and _psnr(original, compressed) < minimum_psnr:
        return len(original), len(original), False, "quality"
    if len(compressed) >= len(original):
        return len(original), len(original), False, "not-smaller"
    if apply:
        with tempfile.NamedTemporaryFile(prefix=f"{path.stem}.", suffix=path.suffix, dir=path.parent, delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(compressed)
        temporary.replace(path)
    return len(original), len(compressed), True, ""


def _replace_embedded(
    html_path: Path, apply: bool, quality: int = 95, minimum_psnr: float = 42.0
) -> tuple[int, int, int, str]:
    text = html_path.read_text(encoding="utf-8")
    changed = 0
    before = 0
    after = 0

    def replace(match: re.Match[str]) -> str:
        nonlocal changed, before, after
        mime = match.group(1).lower()
        raw = base64.b64decode(match.group(2))
        before += len(raw)
        try:
            if _frame_count(raw) > 1:
                after += len(raw)
                return match.group(0)
            compressed = _compressed_bytes(raw, mime, "." + mime.split("/")[-1], quality)
            if mime in {"image/jpeg", "image/jpg", "image/webp"} and _psnr(raw, compressed) < minimum_psnr:
                after += len(raw)
                return match.group(0)
        except Exception as exc:  # pragma: no cover - reports malformed optional assets
            print(f"SKIP embedded image in {html_path}: {exc}")
            after += len(raw)
            return match.group(0)
        if len(compressed) >= len(raw):
            after += len(raw)
            return match.group(0)
        changed += 1
        after += len(compressed)
        return f"data:{mime};base64,{base64.b64encode(compressed).decode('ascii')}"

    new_text = DATA_URI_RE.sub(replace, text)
    if apply and new_text != text:
        with tempfile.NamedTemporaryFile(prefix=f"{html_path.stem}.", suffix=html_path.suffix, dir=html_path.parent, delete=False, mode="w", encoding="utf-8", newline="") as handle:
            temporary = Path(handle.name)
            handle.write(new_text)
        temporary.replace(html_path)
    return before, after, changed, new_text


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path("data/rutinas_autocontenidas"))
    parser.add_argument("--html", type=Path, default=Path("data/rutinas_autocontenidas/canonicas/Rutina_Dia_1_Espalda_Biceps_V1.html"))
    parser.add_argument("--no-html", action="store_true", help="no comprime imágenes base64 del HTML")
    parser.add_argument("--manifest", type=Path, help="limita el análisis a recursos raster referenciados por este manifiesto")
    parser.add_argument("--quality", type=int, default=95, help="calidad JPEG/WebP, de 1 a 100 (por defecto 95)")
    parser.add_argument("--min-psnr", type=float, default=42.0, help="umbral de fidelidad PSNR para JPEG/WebP estáticos")
    parser.add_argument("--apply", action="store_true", help="reemplaza solo recursos con una versión menor")
    args = parser.parse_args()
    if not 1 <= args.quality <= 100:
        parser.error("--quality debe estar entre 1 y 100")
    if args.min_psnr < 0:
        parser.error("--min-psnr no puede ser negativo")

    external_before = external_after = external_changed = 0
    skipped = {"animated": 0, "quality": 0, "dimensions": 0, "not-smaller": 0, "error": 0}
    if args.manifest:
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
        root = args.root.resolve()
        external_files = []
        for entry in manifest.get("resources", []):
            url = entry.get("url", "") if isinstance(entry, dict) else ""
            relative = PurePosixPath(url.removeprefix("./"))
            if not url or relative.is_absolute() or ".." in relative.parts:
                continue
            path = (root / Path(*relative.parts)).resolve()
            if path.is_relative_to(root) and path.is_file() and path.suffix.lower() in RASTER_EXTENSIONS:
                external_files.append(path)
        external_files = sorted(set(external_files))
    else:
        external_files = [p for p in args.root.rglob("*") if p.is_file() and p.suffix.lower() in RASTER_EXTENSIONS]
    for path in external_files:
        before, after, changed, reason = _replace_external(path, args.apply, args.quality, args.min_psnr)
        external_before += before
        external_after += after
        external_changed += int(changed)
        if reason:
            skipped[reason] = skipped.get(reason, 0) + 1

    if args.no_html:
        embedded_before = embedded_after = embedded_changed = 0
    else:
        embedded_before, embedded_after, embedded_changed, _ = _replace_embedded(
            args.html, args.apply, args.quality, args.min_psnr
        )
    before = external_before + embedded_before
    after = external_after + embedded_after
    print(
        f"MODE={'APPLY' if args.apply else 'DRY-RUN'} quality={args.quality} min_psnr={args.min_psnr:.1f} "
        f"external_files={len(external_files)} external_changed={external_changed} "
        f"skipped_animated={skipped['animated']} skipped_quality={skipped['quality']} "
        f"embedded_changed={embedded_changed} "
        f"before={_format_bytes(before)} after={_format_bytes(after)} "
        f"saved={_format_bytes(max(0, before - after))}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
