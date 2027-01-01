"""Contracts for the mandatory stable-candidate UX/UI release gate."""

import ast
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.ux_ui_release_suite import (
    DEFAULT_BUDGET_SECONDS,
    EXPECTED_PLAYWRIGHT_VERSION,
    MODULES,
    SUITE_INPUTS,
    Module,
    capture_failure_context,
    run_suite,
)


class UxUiReleaseSuiteContractTests(unittest.TestCase):
    def test_gate_covers_every_critical_surface_and_never_has_optional_modules(self):
        names = {module.name for module in MODULES}
        self.assertEqual(len(names), len(MODULES), "module names must be unique")
        self.assertEqual(names, {
            "contracts-home-history-contrast-zoom-lock",
            "six-view-design-system",
            "history-states-actions-keyboard-touch",
            "service-worker-update-progress",
            "first-run-profile-dialogs",
            "profile-settings-persistence",
            "mobile-navigation-landscape",
            "routine-responsive-layout",
            "keyboard-focus-touch-motion",
            "lite-media-resources",
            "routine-functional-all-days",
            "indexeddb-session-projection-atomicity",
            "indexeddb-upgrades-import-rollback",
            "offline-package-and-deep-routes",
        })
        self.assertTrue(all(module.command for module in MODULES))
        self.assertIn("scripts/e2e_update_notice.py", SUITE_INPUTS)
        self.assertIn("tests/test_progress_store_runtime.py", SUITE_INPUTS)
        module = next(module for module in MODULES if module.name == "indexeddb-session-projection-atomicity")
        self.assertEqual(module.command, ("-m", "unittest", "tests.test_progress_store_runtime"))

    def test_browser_modules_require_success_markers_and_runtime_budget_is_bounded(self):
        browser_modules = [module for module in MODULES if any("scripts/e2e_" in part for part in module.command)]
        self.assertGreaterEqual(len(browser_modules), 9)
        self.assertTrue(all(module.expected_marker for module in browser_modules))
        self.assertEqual(DEFAULT_BUDGET_SECONDS, 1800)
        self.assertEqual(EXPECTED_PLAYWRIGHT_VERSION, "1.61.0")

    def test_lite_media_release_module_runs_plate_picker_mobile_validation(self):
        module = next(module for module in MODULES if module.name == "lite-media-resources")
        self.assertIn("--resources-only", module.command)
        source_path = Path(__file__).resolve().parents[1] / "scripts" / "e2e_routine_activity_check.py"
        tree = ast.parse(source_path.read_text(encoding="utf-8"))
        main = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "main")
        branches = [
            node for node in ast.walk(main)
            if isinstance(node, ast.If)
            and isinstance(node.test, ast.Attribute)
            and node.test.attr == "resources_only"
            and isinstance(node.test.value, ast.Name)
            and node.test.value.id == "args"
        ]
        self.assertEqual(len(branches), 1)
        called_names = {
            node.func.id for statement in branches[0].body for node in ast.walk(statement)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
        }
        self.assertIn("validate_plate_picker_layout", called_names)

    def test_shared_real_time_hold_checks_run_once_outside_the_per_day_loop(self):
        source_path = Path(__file__).resolve().parents[1] / "scripts" / "e2e_routine_activity_check.py"
        tree = ast.parse(source_path.read_text(encoding="utf-8"))
        main = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "main")
        parents = {}
        for parent in ast.walk(main):
            for child in ast.iter_child_nodes(parent):
                parents[child] = parent

        for validator in ("validate_real_skip_hold_animation", "validate_real_rest_hold_animation"):
            calls = [
                node for node in ast.walk(main)
                if isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == validator
            ]
            self.assertEqual(len(calls), 1, f"{validator} should run once per functional E2E invocation")
            ancestor = parents[calls[0]]
            while ancestor is not main:
                self.assertNotIsInstance(ancestor, (ast.For, ast.AsyncFor, ast.While))
                ancestor = parents[ancestor]

    def test_docs_only_pushes_skip_browser_gate_but_pull_requests_keep_it(self):
        workflow_path = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "ux-ui-release-gate.yml"
        workflow = workflow_path.read_text(encoding="utf-8")
        self.assertIn("  pull_request:\n", workflow)
        self.assertRegex(
            workflow,
            r"(?m)^  push:\n    branches: \[main\]\n    paths-ignore:\n      - 'docs/\*\*'$",
        )

    def test_failure_context_screenshot_is_created_for_the_affected_route(self):
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary)
            captured = capture_failure_context(Module("history", ("-m", "unittest"), screenshot_route="/records.html"), destination)
            self.assertIsNotNone(captured)
            self.assertTrue((destination / "history-failure-context.png").is_file())

    def test_budget_exhaustion_fails_closed_and_marks_required_module_not_run(self):
        with tempfile.TemporaryDirectory() as temporary:
            with patch("scripts.ux_ui_release_suite.MODULES", (Module("required", ("-c", "pass")),)), patch(
                "scripts.ux_ui_release_suite.candidate_state",
                return_value={
                    "trackedWorkingTreeClean": True,
                    "suiteInputsTracked": True,
                    "missingSuiteInputs": [],
                    "manifestResourcesTracked": True,
                    "missingManifestResources": [],
                    "isCommittedCandidate": True,
                },
            ):
                report = run_suite(Path(temporary), 0)
            self.assertEqual(report["status"], "UX_UI_RELEASE_SUITE_FAILED")
            self.assertEqual(report["passedModules"], 0)
            self.assertEqual(report["modules"][0]["status"], "not-run-budget-exhausted")

    def test_dirty_candidate_does_not_run_or_report_green(self):
        with tempfile.TemporaryDirectory() as temporary:
            with patch("scripts.ux_ui_release_suite.MODULES", (Module("required", ("-c", "raise SystemExit(0)")),)), patch(
                "scripts.ux_ui_release_suite.candidate_state",
                return_value={
                    "trackedWorkingTreeClean": False,
                    "suiteInputsTracked": True,
                    "missingSuiteInputs": [],
                    "manifestResourcesTracked": True,
                    "missingManifestResources": [],
                    "isCommittedCandidate": False,
                },
            ):
                report = run_suite(Path(temporary), 1800)
            self.assertEqual(report["status"], "UX_UI_RELEASE_SUITE_FAILED")
            self.assertEqual(report["modules"][0]["status"], "not-run-candidate-not-committed")


if __name__ == "__main__":
    unittest.main()
