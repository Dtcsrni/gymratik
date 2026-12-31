"""Contratos del sistema visual compartido y contraste de tokens semánticos."""

import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
UI_SYSTEM = ROOT / "ui-system.css"
DISPLAY_MODE = ROOT / "display-mode.css"
ROUTINE_DIR = ROOT / "data" / "rutinas_autocontenidas" / "canonicas"
PAGES = (
    ROOT / "index.html",
    ROOT / "records.html",
    *sorted(ROUTINE_DIR.glob("Rutina_Dia_*_V1.html")),
)


def relative_luminance(color: str) -> float:
    channels = [int(color[index:index + 2], 16) / 255 for index in (1, 3, 5)]
    linear = [channel / 12.92 if channel <= .04045 else ((channel + .055) / 1.055) ** 2.4 for channel in channels]
    return .2126 * linear[0] + .7152 * linear[1] + .0722 * linear[2]


def contrast_ratio(first: str, second: str) -> float:
    luminances = sorted((relative_luminance(first), relative_luminance(second)), reverse=True)
    return (luminances[0] + .05) / (luminances[1] + .05)


class SharedDesignSystemTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ui_css = UI_SYSTEM.read_text(encoding="utf-8")
        cls.display_css = DISPLAY_MODE.read_text(encoding="utf-8")
        cls.variables = dict(re.findall(r"(--gk-[\w-]+)\s*:\s*([^;]+);", cls.ui_css))

    def resolve_color(self, token: str, trail: tuple[str, ...] = ()) -> str:
        self.assertNotIn(token, trail, f"Ciclo de token visual en {token}")
        value = self.variables[token].strip()
        if re.fullmatch(r"#[0-9a-fA-F]{6}", value):
            return value.lower()
        reference = re.search(r"var\((--gk-[\w-]+)", value)
        if reference:
            return self.resolve_color(reference.group(1), (*trail, token))
        self.fail(f"El token {token} no resuelve a un color hex verificable: {value}")

    def test_every_surface_loads_shared_tokens_after_oled_styles(self):
        self.assertEqual(len(PAGES), 6)
        for path in PAGES:
            with self.subTest(page=path.name):
                html = path.read_text(encoding="utf-8")
                links = list(re.finditer(r'<link\b[^>]*href="([^"]+)"[^>]*>', html))
                display_links = [link for link in links if link.group(1).endswith("display-mode.css")]
                ui_links = [link for link in links if link.group(1).endswith("ui-system.css")]
                self.assertEqual(len(ui_links), 1)
                self.assertEqual(len(display_links), 1)
                self.assertLess(display_links[0].start(), ui_links[0].start())
                inline_style_ends = [match.end() for match in re.finditer(r"</style\s*>", html, re.IGNORECASE)]
                if inline_style_ends:
                    self.assertLess(max(inline_style_ends), ui_links[0].start())

    def test_page_zoom_is_disabled_in_all_six_pwa_views(self):
        self.assertEqual(len(PAGES), 6)
        for path in PAGES:
            with self.subTest(page=path.name):
                html = path.read_text(encoding="utf-8")
                viewport_tags = re.findall(r'<meta\b(?=[^>]*\bname="viewport")[^>]*>', html, re.IGNORECASE)
                self.assertEqual(len(viewport_tags), 1, "Cada vista debe declarar un único viewport")
                viewport = re.search(r'\bcontent="([^"]+)"', viewport_tags[0], re.IGNORECASE)
                self.assertIsNotNone(viewport, "El viewport debe tener contenido explícito")
                directives = {item.strip().lower() for item in viewport.group(1).split(",")}
                self.assertIn("width=device-width", directives)
                self.assertIn("maximum-scale=1", directives)
                self.assertIn("user-scalable=no", directives)

    def test_existing_surface_aliases_resolve_to_canonical_tokens(self):
        aliases = {
            "--bg": "--gk-canvas",
            "--panel": "--gk-surface",
            "--text": "--gk-color-text",
            "--muted": "--gk-color-muted",
            "--accent": "--gk-color-accent",
            "--warm": "--gk-color-warning",
            "--focus": "--gk-color-focus",
            "--liquid-teal": "--gk-color-accent",
            "--liquid-cyan": "--gk-color-accent-secondary",
        }
        normalized = re.sub(r"\s+", "", self.ui_css)
        for alias, token in aliases.items():
            with self.subTest(alias=alias):
                self.assertIn(f"{alias}:var({token})", normalized)

        consumers = {
            "portada": (ROOT / "index.html", {
                "--bg": "--gk-canvas", "--panel": "--gk-surface",
                "--text": "--gk-color-text", "--accent": "--gk-color-accent",
            }),
            "historial": (ROOT / "records.css", {
                "--bg": "--gk-canvas", "--panel": "--gk-surface",
                "--cyan": "--gk-color-accent-secondary", "--mint": "--gk-color-accent",
            }),
            "rutinas": (ROOT / "routine-liquid-glass-v13.css", {
                "--liquid-bg": "--gk-canvas", "--liquid-surface": "--gk-surface-glass",
                "--liquid-text": "--gk-color-text", "--liquid-teal": "--gk-color-accent",
            }),
        }
        for surface, (path, surface_aliases) in consumers.items():
            source = re.sub(r"\s+", "", path.read_text(encoding="utf-8"))
            for alias, token in surface_aliases.items():
                with self.subTest(surface=surface, alias=alias):
                    self.assertIn(f"{alias}:var({token})", source)
        self.assertIn("--gk-surface:var(--gk-oled-surface,#080d12)", normalized)
        self.assertIn("--gk-surface-raised:var(--gk-oled-raised,#0d141a)", normalized)
        self.assertIn("--gk-oled-surface:#05080b", re.sub(r"\s+", "", self.display_css))
        self.assertIn("--gk-oled-raised:#090d11", re.sub(r"\s+", "", self.display_css))

    def test_semantic_tokens_meet_wcag_aa_on_full_and_lite_oled_surfaces(self):
        tokens = (
            "--gk-color-text", "--gk-color-muted", "--gk-color-soft",
            "--gk-color-accent", "--gk-color-accent-strong", "--gk-color-accent-hover",
            "--gk-color-accent-secondary", "--gk-color-warning", "--gk-color-danger",
            "--gk-color-focus", "--gk-state-pending", "--gk-state-active",
            "--gk-state-complete", "--gk-state-error", "--gk-group-pull",
            "--gk-group-lower", "--gk-group-push", "--gk-group-core",
        )
        surfaces = ("#080d12", "#0d141a", "#05080b", "#090d11")
        for token in tokens:
            color = self.resolve_color(token)
            for surface in surfaces:
                ratio = contrast_ratio(color, surface)
                with self.subTest(token=token, surface=surface):
                    self.assertGreaterEqual(ratio, 4.5, f"Contraste {ratio:.2f}:1 para {token}")

        foreground = self.resolve_color("--gk-color-on-accent")
        for accent in ("--gk-color-accent", "--gk-color-accent-strong"):
            self.assertGreaterEqual(contrast_ratio(foreground, self.resolve_color(accent)), 4.5)


if __name__ == "__main__":
    unittest.main()
