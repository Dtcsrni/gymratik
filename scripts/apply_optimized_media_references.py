"""Aplica referencias a derivados aprobados y verifica su origen y contenido."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
from pathlib import Path, PurePosixPath


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "media-optimization-manifest.json"
CANONICAL_FILES = (
    "Rutina_Dia_1_Espalda_Biceps_V1.html",
    "Rutina_Dia_2_Pierna_Gluteo_V1.html",
    "Rutina_Dia_3_Pecho_Hombro_Triceps_V1.html",
    "Rutina_Dia_4_Pierna_Equilibrio_V1.html",
)
TARGETS = (
    ("index.html", "root"),
    ("records.html", "root"),
    *((f"data/rutinas_autocontenidas/canonicas/{name}", "routine") for name in CANONICAL_FILES),
    ("data/rutinas_autocontenidas/frases_fitness/fitness_quotes.js", "module"),
    ("scripts/apply_hypertrophy_4day_contract.py", "routine"),
    ("scripts/standardize_muscle_visuals.py", "routine"),
    ("scripts/build_pwa_service_worker.py", "root"),
)
MASCOT_STATES = (
    "idle",
    "ready",
    "preparing",
    "warmup",
    "strength",
    "cardio",
    "mobility",
    "rest",
    "approval",
)
MASCOT_VARIANTS = ("female", "male", "neutral")


def _safe_asset(root: Path, value: str) -> Path:
    normalized = PurePosixPath(value.removeprefix("./"))
    if normalized.is_absolute() or ".." in normalized.parts:
        raise ValueError(f"Ruta de medio fuera del paquete: {value}")
    path = root.joinpath(*normalized.parts).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError(f"Ruta de medio fuera de raíz: {value}")
    return path


def load_approved_resources(root: Path, manifest_path: Path) -> list[dict[str, object]]:
    payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    if payload.get("schemaVersion") != 1 or not isinstance(payload.get("resources"), list):
        raise ValueError("media-optimization-manifest.json no tiene un esquema compatible")
    approved = []
    seen_sources: set[str] = set()
    for entry in payload["resources"]:
        if not isinstance(entry, dict):
            raise ValueError("Entrada de optimización inválida")
        source_url = entry.get("source")
        derivative_url = entry.get("derivative")
        if not isinstance(source_url, str) or not isinstance(derivative_url, str):
            raise ValueError("Cada recurso requiere source y derivative")
        source = _safe_asset(root, source_url)
        derivative = _safe_asset(root, derivative_url)
        if source_url in seen_sources or source == derivative:
            raise ValueError(f"Fuente duplicada o derivado idéntico: {source_url}")
        seen_sources.add(source_url)
        source_bytes = source.read_bytes()
        derivative_bytes = derivative.read_bytes()
        if hashlib.sha256(source_bytes).hexdigest() != entry.get("sourceSha256"):
            raise ValueError(f"La fuente cambió desde la aprobación: {source_url}")
        if hashlib.sha256(derivative_bytes).hexdigest() != entry.get("derivativeSha256"):
            raise ValueError(f"El derivado cambió desde la aprobación: {derivative_url}")
        if entry.get("sourceBytes") != len(source_bytes) or entry.get("derivativeBytes") != len(derivative_bytes):
            raise ValueError(f"Tamaño desactualizado en el manifiesto: {source_url}")
        if len(derivative_bytes) >= len(source_bytes):
            raise ValueError(f"El derivado no es menor que la fuente: {derivative_url}")
        minimum_psnr = entry.get("minimumPsnrDb")
        pixel_exact = entry.get("pixelExact") is True
        if not pixel_exact and (not isinstance(minimum_psnr, (int, float)) or minimum_psnr < 42.0):
            raise ValueError(f"PSNR inferior al mínimo: {source_url}")
        approved.append(entry)
    return approved


def _reference_for(target: Path, root: Path, asset_url: str, role: str) -> str:
    asset = _safe_asset(root, asset_url)
    if role == "root":
        base = root
    elif role == "module":
        base = (root / "data/rutinas_autocontenidas/frases_fitness").resolve()
    else:
        base = (root / "data/rutinas_autocontenidas/canonicas").resolve()
    relative = PurePosixPath(os.path.relpath(asset, base).replace("\\", "/")).as_posix()
    return relative


def rewrite_text(text: str, replacements: dict[str, str], *, optimize_dynamic_states: bool) -> tuple[str, int]:
    updated = text
    replacement_count = 0
    for source, derivative in replacements.items():
        variants = {source, "./" + source} if not source.startswith(("../", "./")) else {source}
        for reference in variants:
            pattern = re.compile(re.escape(reference) + r"(?!\.optimized\.webp)")
            updated, count = pattern.subn(lambda _match: derivative if reference == source else "./" + derivative, updated)
            replacement_count += count
    if optimize_dynamic_states:
        dynamic_replacements = (
            ("${selectedVariant}-pose-atlas.png", "${selectedVariant}-pose-atlas.png.optimized.webp"),
            ("${mascotVariant}-${poseState}.png", "${mascotVariant}-${poseState}.png.optimized.webp"),
            ("${variant}-approval.png", "${variant}-approval.png.optimized.webp"),
            ("{variant}-{state}.png", "{variant}-{state}.png.optimized.webp"),
            ("{variant}-pose-atlas.png", "{variant}-pose-atlas.png.optimized.webp"),
        )
        for source, derivative in dynamic_replacements:
            updated, count = re.subn(re.escape(source) + r"(?!\.optimized\.webp)", derivative, updated)
            replacement_count += count
    return updated, replacement_count


def rewrite_targets(root: Path, entries: list[dict[str, object]]) -> dict[str, str]:
    optimized_states = {
        str(entry["source"]).removeprefix("./")
        for entry in entries
        if "/mascot-motion/states-v1/" in str(entry["source"])
    }
    expected_states = {
        f"data/profile/mascot-motion/states-v1/{variant}-{state}.png"
        for variant in MASCOT_VARIANTS
        for state in MASCOT_STATES
    }
    expected_states.update(
        f"data/profile/mascot-motion/states-v1/{variant}-pose-atlas.png"
        for variant in ("female", "male")
    )
    optimize_dynamic_states = expected_states.issubset(optimized_states)
    changed: dict[str, str] = {}
    for target_name, role in TARGETS:
        target = root / target_name
        if not target.is_file():
            continue
        text = target.read_text(encoding="utf-8")
        replacements = {
            _reference_for(target, root, str(entry["source"]), role): _reference_for(
                target, root, str(entry["derivative"]), role
            )
            for entry in entries
        }
        updated, replacement_count = rewrite_text(
            text,
            replacements,
            optimize_dynamic_states=optimize_dynamic_states,
        )
        if replacement_count:
            changed[target_name] = updated
    return changed


def apply_references(root: Path = ROOT, manifest_path: Path = MANIFEST, *, apply: bool = False) -> dict[str, int]:
    root = root.resolve()
    entries = load_approved_resources(root, manifest_path.resolve())
    changes = rewrite_targets(root, entries)
    summary = {}
    for target_name, updated in changes.items():
        target = root / target_name
        current = target.read_text(encoding="utf-8")
        summary[target_name] = updated.count("optimized.webp") - current.count("optimized.webp")
        if apply and updated != current:
            target.write_text(updated, encoding="utf-8", newline="")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    parser.add_argument("--apply", action="store_true", help="actualiza las referencias tras validar hashes")
    args = parser.parse_args()
    try:
        changes = apply_references(args.root, args.manifest, apply=args.apply)
    except (OSError, ValueError, json.JSONDecodeError) as error:
        raise SystemExit(f"No se aplicaron derivados: {error}") from error
    mode = "APPLY" if args.apply else "DRY-RUN"
    print(f"MODE={mode} archivos={len(changes)} referencias={sum(changes.values())}")
    for path, count in sorted(changes.items()):
        print(f"{path}: {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
