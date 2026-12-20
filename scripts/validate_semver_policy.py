from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VERSION_PATTERN = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\Z")
RELEASE_HEADING = re.compile(r"(?m)^## \[([^\]]+)\] - ([0-9]{4}-[0-9]{2}-[0-9]{2})\s*$")


def parse_version(value: object) -> tuple[int, int, int]:
    if not isinstance(value, str) or not VERSION_PATTERN.fullmatch(value):
        raise ValueError(f"Versión SemVer estable inválida: {value!r}; se requiere MAJOR.MINOR.PATCH")
    major, minor, patch = (int(part) for part in value.split("."))
    return major, minor, patch


def resource_paths(manifest: object) -> set[str]:
    if not isinstance(manifest, dict) or not isinstance(manifest.get("resources"), list):
        return set()
    paths: set[str] = set()
    for resource in manifest["resources"]:
        if isinstance(resource, dict) and isinstance(resource.get("url"), str):
            paths.add(resource["url"].removeprefix("./").replace("\\", "/"))
    return paths


def has_runtime_changes(changed_files: set[str], *manifests: object) -> bool:
    runtime_paths = {"sw.js"}
    for manifest in manifests:
        runtime_paths.update(resource_paths(manifest))
    return bool(changed_files & runtime_paths)


def changelog_release_body(changelog: str, version: str) -> str | None:
    headings = list(RELEASE_HEADING.finditer(changelog))
    for index, heading in enumerate(headings):
        if heading.group(1) == version:
            end = headings[index + 1].start() if index + 1 < len(headings) else len(changelog)
            return changelog[heading.end():end]
    return None


def expected_changelog_category(
    previous: tuple[int, int, int], current: tuple[int, int, int]
) -> str | None:
    if current < previous:
        raise ValueError("La versión no puede retroceder")
    if current == previous:
        return None
    if current[0] > previous[0]:
        if current[1:] != (0, 0):
            raise ValueError("Al incrementar MAJOR, MINOR y PATCH deben volver a cero")
        if previous[0] == 0 and current == (1, 0, 0):
            return "Stable"
        return "Breaking"
    if current[0] != previous[0] or current[1] < previous[1]:
        raise ValueError("El componente MINOR no puede retroceder")
    if current[1] > previous[1]:
        if current[2] != 0:
            raise ValueError("Al incrementar MINOR, PATCH debe volver a cero")
        return "Added"
    if current[2] > previous[2]:
        return "Fixed"
    raise ValueError("La versión debe aumentar exactamente PATCH, MINOR o MAJOR")


def validate_transition(
    previous_version: str,
    current_version: str,
    runtime_changed: bool,
    changelog: str,
) -> list[str]:
    errors: list[str] = []
    try:
        previous = parse_version(previous_version)
        current = parse_version(current_version)
        category = expected_changelog_category(previous, current)
    except ValueError as error:
        return [str(error)]

    if runtime_changed and category is None:
        errors.append(
            f"Cambió el paquete de la PWA, pero la versión sigue en {current_version}; increméntala según SemVer"
        )
    if category is not None:
        body = changelog_release_body(changelog, current_version)
        if body is None:
            errors.append(f"CHANGELOG.md no tiene una sección fechada para {current_version}")
        elif not re.search(rf"(?m)^### {re.escape(category)}\s*$", body):
            errors.append(
                f"La sección {current_version} requiere la categoría '### {category}' según el incremento SemVer"
            )
    return errors


def _json_from_git(ref: str, path: str) -> object:
    result = subprocess.run(
        ["git", "show", f"{ref}:{path}"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return json.loads(result.stdout)


def _json_from_worktree(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def _changed_files(base_ref: str) -> set[str]:
    result = subprocess.run(
        ["git", "diff", "--name-only", "--no-renames", base_ref, "--"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return {line.replace("\\", "/") for line in result.stdout.splitlines() if line}


def validate_repository(base_ref: str | None) -> list[str]:
    errors: list[str] = []
    try:
        current_data = _json_from_worktree(ROOT / "app-version.json")
        current_manifest = _json_from_worktree(ROOT / "release-manifest.json")
    except (OSError, json.JSONDecodeError) as error:
        return [f"No se pudieron leer los metadatos PWA: {error}"]

    if not isinstance(current_data, dict) or not isinstance(current_data.get("version"), str):
        return ["app-version.json debe declarar una versión SemVer estable"]
    current_version = current_data["version"]
    try:
        parse_version(current_version)
    except ValueError as error:
        errors.append(str(error))
    if not isinstance(current_manifest, dict) or current_manifest.get("version") != current_version:
        errors.append("release-manifest.json debe coincidir con app-version.json")

    if not base_ref:
        return errors

    try:
        base_data = _json_from_git(base_ref, "app-version.json")
        base_manifest = _json_from_git(base_ref, "release-manifest.json")
        changed_files = _changed_files(base_ref)
    except (subprocess.CalledProcessError, json.JSONDecodeError, OSError) as error:
        errors.append(f"No se pudo comparar con la versión base {base_ref!r}: {error}")
        return errors

    if not isinstance(base_data, dict) or not isinstance(base_data.get("version"), str):
        errors.append(f"app-version.json en {base_ref} no declara una versión válida")
        return errors
    if not isinstance(base_manifest, dict) or base_manifest.get("version") != base_data["version"]:
        errors.append(f"release-manifest.json en {base_ref} no coincide con app-version.json")
        return errors

    runtime_changed = has_runtime_changes(changed_files, base_manifest, current_manifest)
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    errors.extend(
        validate_transition(base_data["version"], current_version, runtime_changed, changelog)
    )
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Valida la política SemVer y el manifiesto de Gymratik PWA.")
    parser.add_argument("--base-ref", help="Commit/tag contra el que validar el incremento del lanzamiento")
    args = parser.parse_args()
    errors = validate_repository(args.base_ref)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    version = json.loads((ROOT / "app-version.json").read_text(encoding="utf-8"))["version"]
    print(f"SEMVER_POLICY_OK version={version} base={args.base_ref or 'not-compared'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
