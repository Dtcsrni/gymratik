#!/usr/bin/env python3
"""Gate UX/UI de release: módulos obligatorios en Chromium Playwright fijado."""

from __future__ import annotations

import argparse
import importlib.metadata
import json
import os
import subprocess
import sys
import threading
import time
from dataclasses import dataclass
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
REPORT_SCHEMA = 1
DEFAULT_BUDGET_SECONDS = 1800
EXPECTED_PLAYWRIGHT_VERSION = "1.61.0"


@dataclass(frozen=True)
class Module:
    name: str
    command: tuple[str, ...]
    expected_marker: str | None = None
    screenshot_route: str = "/"


MODULES = (
    Module("contracts-home-history-contrast-zoom-lock", ("-m", "unittest", "tests.test_homepage", "tests.test_records", "tests.test_ui_design_system")),
    Module("six-view-design-system", ("scripts/e2e_ui_design_system.py",), "E2E_UI_DESIGN_SYSTEM_OK"),
    Module("history-states-actions-keyboard-touch", ("-m", "unittest", "tests.test_records_e2e"), screenshot_route="/records.html"),
    Module("service-worker-update-progress", ("scripts/e2e_update_notice.py",), "E2E_UPDATE_NOTICE_OK"),
    Module("first-run-profile-dialogs", ("scripts/e2e_routine_activity_check.py", "--first-run-only"), "E2E_FIRST_RUN_HOME_OK"),
    Module("profile-settings-persistence", ("scripts/e2e_routine_activity_check.py", "--configuration-only"), "E2E_CONFIGURATION_OK"),
    Module("mobile-navigation-landscape", ("scripts/e2e_routine_activity_check.py", "--navigation-only"), "E2E_NAVIGATION_OK"),
    Module("routine-responsive-layout", ("scripts/e2e_routine_activity_check.py", "--responsive-only"), "E2E_ROUTINES_OK", "/data/rutinas_autocontenidas/canonicas/Rutina_Dia_1_Espalda_Biceps_V1.html"),
    Module("keyboard-focus-touch-motion", ("scripts/e2e_routine_activity_check.py", "--interaction-feedback-only"), "E2E_INTERACTION_FEEDBACK_OK", "/data/rutinas_autocontenidas/canonicas/Rutina_Dia_1_Espalda_Biceps_V1.html"),
    Module("lite-media-resources", ("scripts/e2e_routine_activity_check.py", "--resources-only"), "E2E_ROUTINES_OK", "/data/rutinas_autocontenidas/canonicas/Rutina_Dia_1_Espalda_Biceps_V1.html"),
    Module("routine-functional-all-days", ("scripts/e2e_routine_activity_check.py", "--functional-only"), "E2E_ROUTINES_OK", "/data/rutinas_autocontenidas/canonicas/Rutina_Dia_1_Espalda_Biceps_V1.html"),
    Module("indexeddb-session-projection-atomicity", ("-m", "unittest", "tests.test_progress_store_runtime")),
    Module("indexeddb-upgrades-import-rollback", ("scripts/e2e_progress_store_browser.py",), "E2E_IDB_UPGRADE_OK"),
    Module("offline-package-and-deep-routes", ("scripts/e2e_routine_activity_check.py", "--offline-only"), "E2E_OFFLINE_OK"),
)
SUITE_INPUTS = (
    "requirements-dev.txt",
    "scripts/ux_ui_release_suite.py",
    "scripts/e2e_routine_activity_check.py",
    "scripts/e2e_ui_design_system.py",
    "scripts/e2e_progress_store_browser.py",
    "scripts/e2e_update_notice.py",
    "progress-store.js",
    "reconstruction/src/app.mjs",
    "reconstruction/src/application/progress.mjs",
    "reconstruction/src/adapters/progress-store.mjs",
    "reconstruction/src/domain/progress.mjs",
    "reconstruction/src/domain/catalog.mjs",
    "reconstruction/src/ui/app.css",
    "reconstruction/src/ui/guide.mjs",
    "reconstruction/src/ui/history.mjs",
    "reconstruction/src/ui/rewards.mjs",
    "reconstruction/tests/smoke.py",
    "reconstruction/tests/integrated.py",
    "reconstruction/tests/progress.test.mjs",
    "tests/test_progress_store_runtime.py",
    "tests/test_homepage.py",
    "tests/test_records.py",
    "tests/test_records_e2e.py",
    "tests/test_ui_design_system.py",
    "tests/test_ux_ui_release_suite.py",
    ".github/workflows/ux-ui-release-gate.yml",
)


class QuietHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, _format, *_args):
        pass


def git_value(*args: str) -> str:
    result = subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True)
    return result.stdout.strip()


def candidate_state() -> dict[str, object]:
    tracked_clean = not bool(git_value("status", "--porcelain", "--untracked-files=no"))
    tracked = set(git_value("ls-files").splitlines())
    missing_inputs = [path for path in SUITE_INPUTS if path not in tracked]
    manifest = json.loads((ROOT / "release-manifest.json").read_text(encoding="utf-8"))
    resource_paths = {
        entry["url"].removeprefix("./")
        for entry in manifest.get("resources", [])
        if isinstance(entry, dict) and isinstance(entry.get("url"), str) and entry["url"] not in {"./", "."}
    }
    missing_resources = sorted(resource_paths - tracked)
    return {
        "trackedWorkingTreeClean": tracked_clean,
        "suiteInputsTracked": not missing_inputs,
        "missingSuiteInputs": missing_inputs,
        "manifestResourcesTracked": not missing_resources,
        "missingManifestResources": missing_resources,
        "isCommittedCandidate": tracked_clean and not missing_inputs and not missing_resources,
    }


def tail(text: str, limit: int = 50) -> str:
    lines = text.splitlines()
    return "\n".join(lines[-limit:])


def output_text(value: str | bytes | None) -> str:
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return value or ""


def capture_failure_context(module: Module, output_dir: Path) -> str | None:
    """Save a deterministic viewport of the affected route for triage."""
    server = ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    destination = output_dir / f"{module.name}-failure-context.png"
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            try:
                page = browser.new_page(viewport={"width": 412, "height": 915}, device_scale_factor=1)
                page.goto(f"http://127.0.0.1:{server.server_port}{module.screenshot_route}", wait_until="domcontentloaded", timeout=15_000)
                page.screenshot(path=str(destination), full_page=False, animations="disabled", timeout=10_000)
            finally:
                browser.close()
        return str(destination.relative_to(ROOT)) if destination.is_relative_to(ROOT) else str(destination)
    except Exception as error:  # diagnostics must not hide the actual module failure
        return f"No se pudo capturar vista de diagnóstico: {type(error).__name__}: {error}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


def run_suite(output_dir: Path, budget_seconds: int) -> dict[str, object]:
    output_dir.mkdir(parents=True, exist_ok=True)
    version_data = json.loads((ROOT / "app-version.json").read_text(encoding="utf-8"))
    started = time.monotonic()
    environment = os.environ.copy()
    environment["GYMRATIK_E2E_BROWSER"] = "chromium"
    modules: list[dict[str, object]] = []
    playwright_version = importlib.metadata.version("playwright")
    dependency_matches = playwright_version == EXPECTED_PLAYWRIGHT_VERSION
    source_state = candidate_state()
    candidate_ready = bool(source_state["isCommittedCandidate"])
    failure_seen = not dependency_matches or not candidate_ready

    browser_version = "not-run-unpinned-playwright"
    if dependency_matches:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            browser_version = browser.version
            browser.close()

    for module in MODULES:
        remaining = budget_seconds - (time.monotonic() - started)
        log_path = output_dir / f"{module.name}.log"
        item: dict[str, object] = {
            "name": module.name,
            "command": [sys.executable, *module.command],
            "required": True,
        }
        if not candidate_ready:
            item.update({"status": "not-run-candidate-not-committed", "durationSeconds": 0})
            modules.append(item)
            continue
        if not dependency_matches:
            item.update({"status": "not-run-unpinned-playwright", "durationSeconds": 0})
            modules.append(item)
            continue
        if remaining <= 0:
            item.update({"status": "not-run-budget-exhausted", "durationSeconds": 0})
            modules.append(item)
            failure_seen = True
            continue
        print(f"UX_UI_MODULE_START {module.name} budget_remaining={int(remaining)}s", flush=True)
        module_started = time.monotonic()
        try:
            result = subprocess.run(
                [sys.executable, *module.command], cwd=ROOT, env=environment,
                capture_output=True, text=True, encoding="utf-8", errors="replace",
                timeout=max(1, remaining), check=False,
            )
            combined = result.stdout + ("\n" + result.stderr if result.stderr else "")
            log_path.write_text(combined, encoding="utf-8", newline="\n")
            marker_ok = module.expected_marker is None or module.expected_marker in combined
            passed = result.returncode == 0 and marker_ok
            item.update({
                "status": "passed" if passed else "failed",
                "exitCode": result.returncode,
                "expectedMarker": module.expected_marker,
                "markerFound": marker_ok,
                "durationSeconds": round(time.monotonic() - module_started, 2),
                "log": str(log_path.relative_to(ROOT)) if log_path.is_relative_to(ROOT) else str(log_path),
                "outputTail": tail(combined),
            })
        except subprocess.TimeoutExpired as error:
            combined = output_text(error.stdout) + "\nTIMEOUT: se agotó el presupuesto global de la suite.\n" + output_text(error.stderr)
            log_path.write_text(combined, encoding="utf-8", newline="\n")
            item.update({"status": "timed-out", "durationSeconds": round(time.monotonic() - module_started, 2), "log": str(log_path), "outputTail": tail(combined)})
        if item["status"] not in {"passed", "not-run-budget-exhausted"}:
            item["failureScreenshot"] = capture_failure_context(module, output_dir)
            failure_seen = True
        modules.append(item)
        print(f"UX_UI_MODULE_{str(item['status']).upper().replace('-', '_')} {module.name} duration={item['durationSeconds']}s", flush=True)

    report = {
        "schemaVersion": REPORT_SCHEMA,
        "status": "UX_UI_RELEASE_SUITE_FAILED" if failure_seen else "UX_UI_RELEASE_SUITE_OK",
        "pwaVersion": version_data["version"],
        "gitSha": git_value("rev-parse", "HEAD"),
        **source_state,
        "browser": {
            "engine": "Chromium",
            "version": browser_version,
            "playwright": playwright_version,
            "pinnedPlaywright": EXPECTED_PLAYWRIGHT_VERSION,
            "dependencyMatchesPin": dependency_matches,
        },
        "budgetSeconds": budget_seconds,
        "durationSeconds": round(time.monotonic() - started, 2),
        "requiredModules": len(MODULES),
        "passedModules": sum(item["status"] == "passed" for item in modules),
        "modules": modules,
    }
    report_path = output_dir / "report.json"
    report["report"] = str(report_path.relative_to(ROOT)) if report_path.is_relative_to(ROOT) else str(report_path)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    # Keep the console report portable to legacy Windows code pages. The file
    # above remains UTF-8 with readable Spanish; JSON escapes only console output.
    print(json.dumps(report, ensure_ascii=True, indent=2))
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "tmp" / "ux-ui-release-suite")
    parser.add_argument("--budget-seconds", type=int, default=DEFAULT_BUDGET_SECONDS)
    args = parser.parse_args()
    if args.budget_seconds < 1:
        parser.error("--budget-seconds debe ser positivo")
    report = run_suite(args.output_dir.resolve(), args.budget_seconds)
    return 0 if report["status"] == "UX_UI_RELEASE_SUITE_OK" else 1


if __name__ == "__main__":
    raise SystemExit(main())
