"""Genera derivados WebP aprobados sin modificar los medios fuente."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from PIL import Image, ImageChops, ImageStat


ROOT = Path(__file__).resolve().parents[1]
OPTIMIZATION_MANIFEST = ROOT / "media-optimization-manifest.json"
GIF_QUALITY = 98
GIF_METHOD = 3
STATIC_WEBP_QUALITY = 100
STATIC_WEBP_METHOD = 3
MINIMUM_PSNR_DB = 42.0
OPTIMIZED_DERIVATIVE_SUFFIX = ".optimized.webp"


@dataclass(frozen=True)
class MediaResult:
    source: str
    derivative: str | None
    source_bytes: int
    derivative_bytes: int
    decision: str
    minimum_psnr_db: float | None = None


def _metadata(image: Image.Image) -> dict[str, bytes]:
    return {
        key: value
        for key in ("icc_profile", "exif", "xmp")
        if isinstance((value := image.info.get(key)), bytes) and value
    }


def _read_frames(path: Path) -> tuple[list[Image.Image], list[int], int, dict[str, bytes], str]:
    with Image.open(path) as source:
        image_format = (source.format or "").upper()
        frame_count = int(getattr(source, "n_frames", 1))
        loop = int(source.info.get("loop", 0))
        metadata = _metadata(source)
        frames: list[Image.Image] = []
        durations: list[int] = []
        for index in range(frame_count):
            source.seek(index)
            source.load()
            rgba = source.convert("RGBA").copy()
            frames.append(rgba)
            durations.append(int(source.info.get("duration", 0)))
        return frames, durations, loop, metadata, image_format


def _encode_png(path: Path, frames: list[Image.Image], metadata: dict[str, bytes]) -> bytes:
    frame = frames[0]
    output = io.BytesIO()
    frame.save(
        output,
        format="WEBP",
        lossless=True,
        quality=100,
        method=6,
        exact=True,
        **metadata,
    )
    return output.getvalue()


def _encode_webp(frames: list[Image.Image], metadata: dict[str, bytes]) -> bytes:
    output = io.BytesIO()
    frames[0].save(
        output,
        format="WEBP",
        quality=STATIC_WEBP_QUALITY,
        method=STATIC_WEBP_METHOD,
        exact=True,
        **metadata,
    )
    return output.getvalue()


def _encode_gif(
    frames: list[Image.Image], durations: list[int], loop: int, metadata: dict[str, bytes]
) -> bytes:
    output = io.BytesIO()
    frames[0].save(
        output,
        format="WEBP",
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        loop=loop,
        quality=GIF_QUALITY,
        method=GIF_METHOD,
        exact=True,
        **metadata,
    )
    return output.getvalue()


def _psnr(source: Image.Image, candidate: Image.Image) -> float:
    original = source.convert("RGBA")
    recoded = candidate.convert("RGBA")
    if original.size != recoded.size:
        return 0.0
    difference = ImageChops.difference(original, recoded)
    rms = ImageStat.Stat(difference).rms
    mse = sum(channel * channel for channel in rms) / len(rms)
    return math.inf if mse == 0 else 10 * math.log10((255 * 255) / mse)


def _same_alpha(source: Image.Image, candidate: Image.Image) -> bool:
    return source.convert("RGBA").getchannel("A").tobytes() == candidate.convert("RGBA").getchannel("A").tobytes()


def _verify_candidate(
    original_frames: list[Image.Image],
    original_durations: list[int],
    original_loop: int,
    candidate_bytes: bytes,
    *,
    require_pixel_exact: bool,
) -> tuple[bool, str, float | None]:
    minimum_psnr = math.inf
    try:
        with Image.open(io.BytesIO(candidate_bytes)) as candidate:
            candidate_count = int(getattr(candidate, "n_frames", 1))
            if candidate.size != original_frames[0].size or candidate_count != len(original_frames):
                return False, "dimensions-or-frames", None
            candidate_loop = int(candidate.info.get("loop", 0) or 0)
            if len(original_frames) > 1 and candidate_loop != original_loop:
                return False, "loop", None
            for index, original in enumerate(original_frames):
                candidate.seek(index)
                candidate.load()
                decoded = candidate.convert("RGBA").copy()
                if candidate.info.get("duration", 0) != original_durations[index]:
                    return False, "duration", None
                if not _same_alpha(original, decoded):
                    return False, "alpha", None
                if require_pixel_exact and original.tobytes() != decoded.tobytes():
                    return False, "pixels", None
                minimum_psnr = min(minimum_psnr, _psnr(original, decoded))
    except (OSError, ValueError):
        return False, "decode", None
    if not require_pixel_exact and minimum_psnr < MINIMUM_PSNR_DB:
        return False, "quality", minimum_psnr
    return True, "approved", None if math.isinf(minimum_psnr) else minimum_psnr


def _atomic_write(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(prefix=f"{path.name}.", dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
        handle.write(content)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


def _manifest_entry(root: Path, result: MediaResult) -> dict[str, object]:
    source = Path(result.source).resolve()
    derivative = Path(result.derivative or "").resolve()
    source_bytes = source.read_bytes()
    derivative_bytes = derivative.read_bytes()
    frames, durations, loop, _, image_format = _read_frames(source)
    return {
        "source": "./" + source.relative_to(root).as_posix(),
        "sourceSha256": hashlib.sha256(source_bytes).hexdigest(),
        "sourceBytes": len(source_bytes),
        "derivative": "./" + derivative.relative_to(root).as_posix(),
        "derivativeSha256": hashlib.sha256(derivative_bytes).hexdigest(),
        "derivativeBytes": len(derivative_bytes),
        "sourceFormat": image_format,
        "dimensions": list(frames[0].size),
        "frameCount": len(frames),
        "durationsMs": durations,
        "loop": loop,
        "hasTransparency": any(frame.getchannel("A").getextrema()[0] < 255 for frame in frames),
        "minimumPsnrDb": result.minimum_psnr_db,
        "pixelExact": result.minimum_psnr_db is None,
        "losslessPixels": Path(result.source).suffix.lower() == ".png",
    }


def _write_manifest(
    root: Path,
    results: list[MediaResult],
    path: Path,
    existing_entries: list[dict[str, object]] | None = None,
) -> None:
    entries_by_source = {
        str(entry["source"]): entry
        for entry in (existing_entries or [])
        if isinstance(entry.get("source"), str)
    }
    for result in results:
        if result.decision != "approved":
            continue
        entry = _manifest_entry(root, result)
        entries_by_source[str(entry["source"])] = entry
    entries = [entries_by_source[source] for source in sorted(entries_by_source)]
    payload = {
        "schemaVersion": 1,
        "policy": {
            "minimumPsnrDb": MINIMUM_PSNR_DB,
            "animatedGifQuality": GIF_QUALITY,
            "animatedGifMethod": GIF_METHOD,
            "staticWebpQuality": STATIC_WEBP_QUALITY,
            "staticWebpMethod": STATIC_WEBP_METHOD,
            "sourcesPreserved": True,
        },
        "resources": entries,
    }
    encoded = (json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")
    _atomic_write(path, encoded)


def optimize_file(path: Path, apply: bool = False) -> MediaResult:
    source_bytes = path.stat().st_size
    if path.name.lower().endswith(OPTIMIZED_DERIVATIVE_SUFFIX):
        return MediaResult(path.as_posix(), None, source_bytes, source_bytes, "already-optimized")
    extension = path.suffix.lower()
    try:
        frames, durations, loop, metadata, image_format = _read_frames(path)
    except (OSError, ValueError):
        return MediaResult(path.as_posix(), None, source_bytes, source_bytes, "decode")

    if extension == ".png" and len(frames) == 1 and image_format == "PNG":
        encoder = _encode_png
        candidate_bytes = encoder(path, frames, metadata)
        require_pixel_exact = True
    elif extension == ".gif" and len(frames) > 1 and image_format == "GIF":
        candidate_bytes = _encode_gif(frames, durations, loop, metadata)
        require_pixel_exact = False
    elif extension == ".webp" and len(frames) == 1 and image_format == "WEBP":
        candidate_bytes = _encode_webp(frames, metadata)
        require_pixel_exact = False
    else:
        return MediaResult(path.as_posix(), None, source_bytes, source_bytes, "unsupported")

    approved, reason, minimum_psnr = _verify_candidate(
        frames,
        durations,
        loop,
        candidate_bytes,
        require_pixel_exact=require_pixel_exact,
    )
    if not approved:
        return MediaResult(path.as_posix(), None, source_bytes, source_bytes, reason, minimum_psnr)
    if len(candidate_bytes) >= source_bytes:
        return MediaResult(path.as_posix(), None, source_bytes, source_bytes, "not-smaller", minimum_psnr)

    derivative = path.with_name(path.name + OPTIMIZED_DERIVATIVE_SUFFIX)
    if apply:
        _atomic_write(derivative, candidate_bytes)
    return MediaResult(
        path.as_posix(),
        derivative.as_posix(),
        source_bytes,
        len(candidate_bytes),
        "approved",
        minimum_psnr,
    )


def _manifest_paths(root: Path, manifest_path: Path) -> tuple[list[Path], set[str]]:
    release = json.loads(manifest_path.read_text(encoding="utf-8"))
    pwa = json.loads((root / "manifest.webmanifest").read_text(encoding="utf-8"))
    icons = {f"./{icon['src'].removeprefix('./')}" for icon in pwa.get("icons", []) if isinstance(icon, dict) and isinstance(icon.get("src"), str)}
    paths: list[Path] = []
    for entry in release.get("resources", []):
        url = entry.get("url", "") if isinstance(entry, dict) else ""
        normalized = PurePosixPath(url.removeprefix("./"))
        if not url or normalized.is_absolute() or ".." in normalized.parts:
            continue
        if url in icons or normalized.suffix.lower() not in {".gif", ".png", ".webp"}:
            continue
        target = root.joinpath(*normalized.parts).resolve()
        if not target.is_relative_to(root.resolve()) or not target.is_file():
            raise SystemExit(f"Recurso publicado no encontrado o fuera de raíz: {url}")
        paths.append(target)
    return sorted(set(paths)), icons


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--manifest", type=Path, default=ROOT / "release-manifest.json")
    parser.add_argument("--apply", action="store_true", help="crea solo derivados aprobados; conserva fuentes")
    parser.add_argument("--summary-only", action="store_true", help="omite el detalle por archivo")
    parser.add_argument("--output-manifest", type=Path, default=OPTIMIZATION_MANIFEST)
    args = parser.parse_args()

    root = args.root.resolve()
    manifest_path = args.manifest.resolve()
    paths, icons = _manifest_paths(root, manifest_path)
    results = [optimize_file(path, apply=args.apply) for path in paths]
    if args.apply:
        output_manifest = args.output_manifest.resolve()
        existing_entries = []
        if output_manifest.is_file():
            from apply_optimized_media_references import load_approved_resources

            existing_entries = load_approved_resources(root, output_manifest)
        _write_manifest(root, results, output_manifest, existing_entries)
    approved = [result for result in results if result.decision == "approved"]
    summary = {
        "mode": "apply" if args.apply else "dry-run",
        "resources": len(paths),
        "icons_excluded": len(icons),
        "approved": len(approved),
        "rejected": len(results) - len(approved),
        "source_bytes": sum(result.source_bytes for result in results),
        "derivative_bytes": sum(result.derivative_bytes for result in approved),
        "saved_bytes": sum(result.source_bytes - result.derivative_bytes for result in approved),
        "reasons": {
            reason: sum(result.decision == reason for result in results)
            for reason in sorted({result.decision for result in results} - {"approved"})
        },
    }
    if not args.summary_only:
        summary["approved_media"] = [
            {
                "source": result.source,
                "derivative": result.derivative,
                "sourceBytes": result.source_bytes,
                "derivativeBytes": result.derivative_bytes,
                "minimumPsnrDb": result.minimum_psnr_db,
            }
            for result in approved
        ]
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
