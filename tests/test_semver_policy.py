import unittest

from scripts.validate_semver_policy import (
    expected_changelog_category,
    has_runtime_changes,
    parse_version,
    validate_transition,
)


class SemVerPolicyTests(unittest.TestCase):
    def test_only_stable_semver_versions_are_accepted(self):
        self.assertEqual(parse_version("0.8.0"), (0, 8, 0))
        for value in ("v0.8.0", "0.08.0", "0.8", "0.8.0-rc.1", "latest"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_version(value)

    def test_feature_release_requires_minor_increment_and_added_notes(self):
        notes = "## [0.8.0] - 2026-12-19\n\n### Added\n\n- Función nueva.\n"
        self.assertEqual(
            validate_transition("0.7.34", "0.8.0", True, notes),
            [],
        )
        self.assertEqual(expected_changelog_category((0, 7, 34), (0, 8, 0)), "Added")

    def test_patch_release_requires_fixed_notes(self):
        notes = "## [0.7.35] - 2026-12-19\n\n### Fixed\n\n- Error corregido.\n"
        self.assertEqual(validate_transition("0.7.34", "0.7.35", True, notes), [])

    def test_runtime_changes_cannot_keep_the_same_version(self):
        errors = validate_transition("0.7.34", "0.7.34", True, "")
        self.assertIn("Cambió el paquete de la PWA", errors[0])
        self.assertEqual(validate_transition("0.7.34", "0.7.34", False, ""), [])

    def test_runtime_resource_and_service_worker_changes_are_detected(self):
        manifest = {"resources": [{"url": "./index.html"}, {"url": "./sw.js"}]}
        self.assertTrue(has_runtime_changes({"index.html"}, manifest))
        self.assertTrue(has_runtime_changes({"sw.js"}, manifest))
        self.assertFalse(has_runtime_changes({"docs/guide.md", "tests/test_app.py"}, manifest))

    def test_semver_increments_must_reset_lower_components(self):
        with self.assertRaisesRegex(ValueError, "PATCH debe volver a cero"):
            expected_changelog_category((0, 7, 34), (0, 8, 1))
        with self.assertRaisesRegex(ValueError, "retroceder"):
            expected_changelog_category((0, 8, 0), (0, 7, 35))
        self.assertEqual(expected_changelog_category((0, 8, 0), (1, 0, 0)), "Stable")
        self.assertEqual(expected_changelog_category((1, 0, 0), (2, 0, 0)), "Breaking")

    def test_release_notes_must_match_version_and_bump_type(self):
        wrong_heading = "## [0.8.0] - 2026-12-19\n\n### Fixed\n"
        errors = validate_transition("0.7.34", "0.8.0", True, wrong_heading)
        self.assertIn("requiere la categoría '### Added'", errors[0])
        self.assertIn("no tiene una sección fechada", validate_transition("0.7.34", "0.8.0", True, "")[0])


if __name__ == "__main__":
    unittest.main()
