from __future__ import annotations

import json
import hashlib
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ANDROID_BASELINE = ROOT / "docs" / "05-quality" / "android-pwa-baseline.json"
CANONICAL_ROUTINES_DIR = ROOT / "data" / "rutinas_autocontenidas" / "canonicas"
IGNORED_VALIDATION_DIRS = frozenset({".git", "tmp"})
ID_PATTERN = re.compile(
    r"\b(?:NEED|SYS|FUN-[A-Z]+|NFR-[A-Z]+|TST-[A-Z]+|ADR|RISK|SPIKE)-\d{3}\b"
)
MARKDOWN_LINK = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
DEFINITION_PATTERN = re.compile(
    r"^\s*(?:[-*]\s+)?(?:\*\*)?"
    r"((?:NEED|SYS|FUN-[A-Z]+|NFR-[A-Z]+|TST-[A-Z]+|ADR|RISK|SPIKE)-\d{3})"
)
HEADING_DEFINITION_PATTERN = re.compile(
    r"^\s*#+\s+((?:ADR)-\d{3})\b"
)
TABLE_DEFINITION_PATTERN = re.compile(
    r"^\s*\|\s*((?:RISK|SPIKE)-\d{3})\s*\|"
)
SRS_REQUIREMENT_PATTERN = re.compile(
    r"^\s*- \*\*((?:FUN|NFR)-[A-Z]+-\d{3}) · P[012]:\*\*",
    re.MULTILINE,
)
TRACEABILITY_ROW_PATTERN = re.compile(
    r"^\| ((?:FUN|NFR)-[A-Z]+-\d{3}) \|",
    re.MULTILINE,
)


def markdown_files() -> list[Path]:
    return sorted(
        path
        for path in ROOT.rglob("*.md")
        if not (set(path.relative_to(ROOT).parts[:-1]) & IGNORED_VALIDATION_DIRS)
    )


def validate_json(errors: list[str]) -> None:
    for path in sorted(ROOT.rglob("*.json")):
        if set(path.relative_to(ROOT).parts[:-1]) & IGNORED_VALIDATION_DIRS:
            continue
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            errors.append(f"JSON inválido: {path.relative_to(ROOT)}: {exc}")


def validate_markdown_links(errors: list[str]) -> None:
    for path in markdown_files():
        text = path.read_text(encoding="utf-8")
        for target in MARKDOWN_LINK.findall(text):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            clean_target = target.split("#", 1)[0]
            if not clean_target:
                continue
            resolved = (path.parent / clean_target).resolve()
            try:
                resolved.relative_to(ROOT)
            except ValueError:
                errors.append(
                    f"Enlace fuera del repositorio: {path.relative_to(ROOT)} -> {target}"
                )
                continue
            if not resolved.exists():
                errors.append(
                    f"Enlace local roto: {path.relative_to(ROOT)} -> {target}"
                )


def validate_requirement_traceability(
    errors: list[str], srs: str | None = None, traceability: str | None = None
) -> None:
    if srs is None:
        srs = (ROOT / "docs" / "01-requirements" / "SRS.md").read_text(encoding="utf-8")
    if traceability is None:
        traceability = (ROOT / "docs" / "00-governance" / "TRACEABILITY.md").read_text(
            encoding="utf-8"
        )
    # Only the first matrix is normative here; later tables trace SDDs and evidence.
    traceability = traceability.split("## Serie TDD/SDD", 1)[0]
    requirements = SRS_REQUIREMENT_PATTERN.findall(srs)
    matrix_rows = TRACEABILITY_ROW_PATTERN.findall(traceability)
    requirement_counts: dict[str, int] = defaultdict(int)
    row_counts: dict[str, int] = defaultdict(int)
    for requirement in requirements:
        requirement_counts[requirement] += 1
    for requirement in matrix_rows:
        row_counts[requirement] += 1

    for requirement, count in sorted(requirement_counts.items()):
        if count != 1:
            errors.append(f"Requisito SRS definido {count} veces: {requirement}")
        if row_counts[requirement] == 0:
            errors.append(f"Requisito SRS sin fila en TRACEABILITY.md: {requirement}")
        elif row_counts[requirement] > 1:
            errors.append(
                f"Requisito duplicado en TRACEABILITY.md: {requirement} "
                f"({row_counts[requirement]} filas)"
            )
    for requirement in sorted(set(row_counts) - set(requirement_counts)):
        errors.append(f"Requisito en TRACEABILITY.md sin definición SRS: {requirement}")


def validate_identifiers(errors: list[str]) -> None:
    definitions: dict[str, list[str]] = defaultdict(list)
    references: dict[str, list[str]] = defaultdict(list)

    for path in markdown_files():
        relative = path.relative_to(ROOT)
        for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for identifier in ID_PATTERN.findall(line):
                references[identifier].append(f"{relative}:{line_number}")
            definition = DEFINITION_PATTERN.match(line)
            if definition:
                definitions[definition.group(1)].append(f"{relative}:{line_number}")
            heading_definition = HEADING_DEFINITION_PATTERN.match(line)
            if heading_definition and path.name.startswith(heading_definition.group(1)):
                definitions[heading_definition.group(1)].append(
                    f"{relative}:{line_number}"
                )
            table_definition = TABLE_DEFINITION_PATTERN.match(line)
            if table_definition and path.name in {"RISK_REGISTER.md", "DEVELOPMENT_PLAN.md"}:
                definitions[table_definition.group(1)].append(
                    f"{relative}:{line_number}"
                )

    for identifier, locations in sorted(definitions.items()):
        if len(locations) > 1:
            errors.append(f"ID definido varias veces: {identifier}: {', '.join(locations)}")

    allowed_reference_only = {"NEED", "SYS"}
    for identifier, locations in sorted(references.items()):
        prefix = identifier.split("-", 1)[0]
        if identifier not in definitions and prefix not in allowed_reference_only:
            errors.append(
                f"ID referenciado sin definición: {identifier}: {', '.join(locations)}"
            )


def validate_sensitive_names(errors: list[str]) -> None:
    forbidden_parts = {"personal-data", "captures", "photos", "private", "backups", "models"}
    for path in ROOT.rglob("*"):
        if not path.is_file() or set(path.relative_to(ROOT).parts[:-1]) & IGNORED_VALIDATION_DIRS:
            continue
        relative_parts = set(path.relative_to(ROOT).parts)
        if relative_parts & forbidden_parts:
            errors.append(f"Archivo sensible o pesado versionable: {path.relative_to(ROOT)}")


def validate_routine_media(errors: list[str]) -> None:
    """Incluye la integridad de medios en la puerta general del repositorio."""
    try:
        from validate_routine_media import validate_path
    except ImportError as exc:
        errors.append(f"No se pudo cargar el validador de medios de rutinas: {exc}")
        return

    for path in sorted(CANONICAL_ROUTINES_DIR.glob("*.html")):
        errors.extend(validate_path(path))


def validate_routine_script_contract(errors: list[str]) -> None:
    """Reject the duplicate top-level declarations that disabled routine scripts."""
    declarations = {
        "renderSessionRecap": re.compile(r"\bconst\s+renderSessionRecap\s*="),
        "updateSessionCompletion": re.compile(r"\bconst\s+updateSessionCompletion\s*="),
    }
    for path in sorted(CANONICAL_ROUTINES_DIR.glob("Rutina_Dia_*_V1.html")):
        source = path.read_text(encoding="utf-8")
        for name, pattern in declarations.items():
            count = len(pattern.findall(source))
            if count != 1:
                errors.append(
                    f"{path.name} declara {name} {count} veces; se requiere exactamente una para que el script de rutina sea válido"
                )


def android_baseline_errors(
    baseline: dict[str, object], actual_hashes: dict[str, str], actual_version: str
) -> list[str]:
    """Pure baseline contract check, also exercised with a negative fixture."""
    errors: list[str] = []
    if baseline.get("schemaVersion") != 1:
        errors.append("Baseline Android PWA: schemaVersion debe ser 1")
    commit = baseline.get("referenceCommit")
    if not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{40}", commit):
        errors.append("Baseline Android PWA: referenceCommit debe ser SHA-1 Git completo")
    version = baseline.get("pwaVersion")
    if not isinstance(version, str) or version != actual_version:
        errors.append(
            f"Baseline Android PWA: versión esperada {version!r}, actual {actual_version!r}"
        )
    expected_hashes = baseline.get("sourceSha256")
    if not isinstance(expected_hashes, dict) or not expected_hashes:
        errors.append("Baseline Android PWA: sourceSha256 falta o está vacío")
    else:
        for relative, expected in expected_hashes.items():
            actual = actual_hashes.get(relative)
            if not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected):
                errors.append(f"Baseline Android PWA: SHA-256 inválido para {relative}")
            elif actual != expected:
                errors.append(f"Deriva de referencia PWA en {relative}: revisar baseline antes de migrar")
    return errors


def canonical_text_sha256(path: Path) -> str:
    """Hash text content with LF endings so Git checkout settings do not affect the baseline."""
    content = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(content).hexdigest()


def validate_android_preflight(errors: list[str]) -> str | None:
    """Report root/commit/artifact counts and block unreviewed PWA-source drift."""
    try:
        baseline = json.loads(ANDROID_BASELINE.read_text(encoding="utf-8"))
        version_data = json.loads((ROOT / "app-version.json").read_text(encoding="utf-8"))
        hashes = {
            relative: canonical_text_sha256(ROOT / relative)
            for relative in baseline.get("sourceSha256", {})
            if isinstance(relative, str)
        }
    except (OSError, json.JSONDecodeError, AttributeError, TypeError) as exc:
        errors.append(f"Preflight Android: no se pudo leer baseline/producto: {exc}")
        return None

    errors.extend(android_baseline_errors(baseline, hashes, version_data.get("version", "")))
    reference_commit = baseline.get("referenceCommit", "")
    root_result = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"], cwd=ROOT, capture_output=True, text=True
    )
    head_result = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True
    )
    object_result = subprocess.run(
        ["git", "cat-file", "-e", f"{reference_commit}^{{commit}}"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if root_result.returncode or Path(root_result.stdout.strip()).resolve() != ROOT.resolve():
        errors.append("Preflight Android: la raíz Git no coincide con el repositorio inspeccionado")
    if head_result.returncode:
        errors.append("Preflight Android: no se pudo resolver el commit actual")
    if object_result.returncode:
        errors.append("Preflight Android: el commit de referencia no existe en este clon")
    status = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=all"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if status.returncode:
        errors.append("Preflight Android: no se pudo inventariar el estado Git")
        dirty_count = untracked_count = -1
    else:
        dirty_count = sum(1 for line in status.stdout.splitlines() if line[:2].strip() and not line.startswith("??"))
        untracked_count = sum(1 for line in status.stdout.splitlines() if line.startswith("??"))
    if errors:
        return None
    return (
        f"PREFLIGHT_OK root={ROOT} head={head_result.stdout.strip()} "
        f"reference={reference_commit} pwa={version_data['version']} "
        f"tracked_dirty={dirty_count} untracked={untracked_count}"
    )


def main() -> int:
    errors: list[str] = []
    preflight = validate_android_preflight(errors)
    validate_json(errors)
    validate_markdown_links(errors)
    validate_requirement_traceability(errors)
    validate_identifiers(errors)
    validate_sensitive_names(errors)
    validate_routine_script_contract(errors)
    validate_routine_media(errors)

    if errors:
        print("VALIDATION_FAILED")
        for error in errors:
            print(f"- {error}")
        return 1

    if preflight:
        print(preflight)
    print(f"VALIDATION_OK markdown={len(markdown_files())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
