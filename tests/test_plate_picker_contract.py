from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from plate_picker_contract import apply_plate_picker_contract  # noqa: E402


class PlatePickerContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.source = (
            "<head></head><script>"
            "loadLabel.append(loadHead, loadOutputRow, loadInput);\n"
            "    const savedReps = Number(savedDraft?.reps);"
            "</script>"
        )

    def test_injects_visual_modal_mixed_units_and_exact_load_transfer(self) -> None:
        result = apply_plate_picker_contract(self.source)

        for marker in (
            'data-enhancement="plate-picker-v1"',
            "document.createElement('dialog')",
            "document.body.append(platePickerPanel)",
            "platePickerPanel.showModal()",
            "aria-labelledby",
            "platePickerPanel.addEventListener('cancel'",
            "platePickerPanel.addEventListener('close'",
            "platePickerToggle.focus({preventScroll:true})",
            "grid-template-areas:\"header\" \"catalog\" \"selection\" \"actions\"",
            ".platePicker:not([open]){display:none!important}",
            ".platePicker .platePickerUnits{grid-area:catalog;display:grid!important;grid-template-columns:repeat(2,minmax(0,1fr))",
            "grid-template-columns:repeat(3,minmax(0,1fr))!important",
            "@keyframes platePickerSheetEnter",
            "@keyframes platePickerSheetExit",
            "prefers-reduced-motion:reduce",
            "platePickerDiscAsset",
            "../../../assets/branding/gymratik-plate-dark.webp",
            "platePickerChip",
            "platePickerGroups.className = 'platePickerUnits'",
            "const plateKg = loadMath.toKg(weight, unit)",
            "[45,35,25,20,15,10,5,2.5]",
            "[25,20,15,10,5,2.5,1.25,0.5,0.25]",
            "loadMath.toKg(weight * count, unit)",
            "totalKg >= item.performanceLoadProfile.minKg",
            "item.platePickerExactLoadKg = totalKg",
            "item.performanceLoadExact = loadMath.toDisplay(totalKg, item.performanceLoadUnit)",
            "platePickerPanel.close(returnValue)",
            "platePickerPanel.animate(",
            "savePerformanceDraft()",
            "barra ni máquina",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, result)

    def test_injection_is_idempotent(self) -> None:
        once = apply_plate_picker_contract(self.source)
        twice = apply_plate_picker_contract(once)
        self.assertEqual(once, twice)

    def test_picker_backdrop_dims_without_blurring_the_routine(self) -> None:
        result = apply_plate_picker_contract(self.source)
        backdrop = result.split(".platePicker::backdrop{", 1)[1].split("}", 1)[0]
        self.assertIn("background:rgba(1,10,17,.68)", backdrop)
        self.assertNotIn("backdrop-filter", backdrop)

    def test_existing_picker_styles_and_markup_are_upgraded_in_place(self) -> None:
        source = self.source.replace(
            "<head></head>",
            '<head><style data-enhancement="plate-picker-v1">.platePickerGrid{columns:2}</style></head>',
        ).replace(
            "loadLabel.append(loadHead, loadOutputRow, loadInput);",
            "loadLabel.append(loadHead, loadOutputRow, loadInput);"
            "\n    const platePickerToggle = document.createElement('button');"
            " const platePickerPanel = document.createElement('section');"
            " loadLabel.append(platePickerToggle, platePickerPanel);",
        )

        updated = apply_plate_picker_contract(source)

        self.assertIn(".platePicker .platePickerUnits{grid-area:catalog;display:grid!important", updated)
        self.assertNotIn("columns:2", updated)
        self.assertIn("document.createElement('dialog')", updated)
        self.assertEqual(updated.count('data-enhancement="plate-picker-v1"'), 1)
        self.assertEqual(updated.count("const platePickerToggle"), 1)

    def test_missing_insertion_point_fails_explicitly(self) -> None:
        with self.assertRaisesRegex(ValueError, "selector base de carga"):
            apply_plate_picker_contract("<head></head><script></script>")

    def test_all_canonical_routines_ship_the_same_picker_and_plate_art(self) -> None:
        routines = sorted((ROOT / "data/rutinas_autocontenidas/canonicas").glob("Rutina_Dia_*_V1.html"))
        manifest = json.loads((ROOT / "release-manifest.json").read_text(encoding="utf-8"))
        resource_paths = {resource["url"] for resource in manifest["resources"]}
        self.assertEqual(len(routines), 4)
        self.assertIn("./assets/branding/gymratik-plate-dark.webp", resource_paths)

        for routine in routines:
            with self.subTest(routine=routine.name):
                source = routine.read_text(encoding="utf-8")
                self.assertEqual(source, apply_plate_picker_contract(source))
                self.assertIn('data-enhancement="plate-picker-v1"', source)
                self.assertIn("className = 'platePickerToggle'", source)
                self.assertIn("document.createElement('dialog')", source)
                self.assertIn("document.body.append(platePickerPanel)", source)
                self.assertIn("platePickerPanel.showModal()", source)
                self.assertIn("@keyframes platePickerSheetEnter", source)
                self.assertIn("@keyframes platePickerSheetExit", source)
                self.assertIn("prefers-reduced-motion:reduce", source)
                self.assertIn("platePickerDiscAsset", source)
                self.assertIn("../../../assets/branding/gymratik-plate-dark.webp", source)
                self.assertTrue((routine.parent / "../../../assets/branding/gymratik-plate-dark.webp").resolve().is_file())
                self.assertIn("platePickerChip", source)
                self.assertIn("platePickerExactLoadKg = totalKg", source)
                self.assertIn("loadInput.step = 'any'", source)
                self.assertIn("const displayValue = String(Number(value.toFixed(2)))", source)
                self.assertIn("item.performanceLoadExact = entered; item.performanceLoadSelected = true", source)
                self.assertIn("platePickerExactLoadKg: item.platePickerExactLoadKg", source)
                self.assertIn("const rounded = loadMath.toDisplay(kilograms, nextUnit)", source)
                self.assertIn("const exactPlateKg = Number(item.platePickerExactLoadKg)", source)
                self.assertIn("loadMath.clampKg(exactPlateKg, item.performanceLoadProfile)", source)


if __name__ == "__main__":
    unittest.main()
