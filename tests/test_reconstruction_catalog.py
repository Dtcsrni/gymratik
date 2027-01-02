from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "gymratik_catalog_compiler", ROOT / "reconstruction/tools/catalog.py"
)
assert SPEC and SPEC.loader
catalog_compiler = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(catalog_compiler)


class ReconstructionCatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.source = (ROOT / "docs/05-quality/reconstruction/catalogo.md").read_text(encoding="utf-8")
        cls.items = catalog_compiler.compile_catalog(cls.source)

    def test_catalog_has_all_unique_categories_direct_rewards_and_timed_missions(self) -> None:
        self.assertEqual(len(self.items), 400)
        self.assertEqual(
            {prefix: sum(key.startswith(prefix) for key in self.items) for prefix in "IMATE"},
            {"I": 200, "M": 100, "A": 60, "T": 20, "E": 20},
        )
        missions = [item for key, item in self.items.items() if key.startswith("M")]
        self.assertEqual(len({item["reward"] for item in missions}), 100)
        self.assertEqual(sum(bool(item.get("period")) for item in missions), 9)
        self.assertEqual(self.items["M091"]["reward"], "I181")

    def test_catalog_rejects_invalid_periods_duplicate_rewards_and_evolution_gaps(self) -> None:
        invalid_period = self.source.replace("1 día por semana", "1 día por año", 1)
        duplicate_reward = self.source.replace("M091 ≥ 1 → I181", "M091 ≥ 1 → I199", 1)
        evolution_gap = self.source.replace("E002 · Impulso · niveles 6–10", "E002 · Impulso · niveles 7–10", 1)
        for source in (invalid_period, duplicate_reward, evolution_gap):
            with self.subTest(source=source[:120]):
                with self.assertRaises(ValueError):
                    catalog_compiler.compile_catalog(source)

    def test_generated_module_matches_the_approved_catalog(self) -> None:
        expected = catalog_compiler.render_catalog(self.items)
        actual = (ROOT / "reconstruction/src/domain/catalog.mjs").read_text(encoding="utf-8")
        self.assertEqual(actual, expected)

    def test_all_theme_colors_keep_the_dark_button_label_legible(self) -> None:
        def luminance(color: str) -> float:
            channels = [int(color[index : index + 2], 16) / 255 for index in (1, 3, 5)]
            linear = [channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4
                      for channel in channels]
            return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]

        ink = luminance("#031811")
        for item in self.items.values():
            if not item["id"].startswith("T"):
                continue
            theme = luminance(item["color"])
            contrast = (max(theme, ink) + 0.05) / (min(theme, ink) + 0.05)
            with self.subTest(theme=item["id"]):
                self.assertGreaterEqual(contrast, 4.5)


if __name__ == "__main__":
    unittest.main()
