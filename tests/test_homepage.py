import json
import re
import subprocess
import unittest
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageStat
from scripts.build_pwa_service_worker import IMAGE_SUFFIXES, build_precache, resource_size
from scripts.webp_metadata import read_webp_frame_durations


ROOT = Path(__file__).parents[1]
INDEX = ROOT / "index.html"
CANONICAL = ROOT / "data" / "rutinas_autocontenidas" / "canonicas"


class HomepageContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = INDEX.read_text(encoding="utf-8")
        cls.manifest = json.loads((ROOT / "manifest.webmanifest").read_text(encoding="utf-8"))

    def test_public_brand_does_not_include_local(self):
        self.assertNotIn("Entrenamiento Local", self.html)
        self.assertEqual(self.manifest["id"], "./")
        self.assertEqual(self.manifest["name"], "Gymratik: Rutinas y progreso")
        self.assertEqual(self.manifest["short_name"], "Gymratik")
        self.assertIn("Gymratik: Rutinas y progreso", self.html)
        version = json.loads((ROOT / "app-version.json").read_text(encoding="utf-8"))["version"]
        self.assertIn(f'aria-label="Gymratik v{version}, inicio"', self.html)
        self.assertIn(f'class="brand-version" aria-label="Versión {version}">v{version}', self.html)
        self.assertIn('<span class="brand-mark" aria-hidden="true"><img src="./assets/branding/gymratik-mascots-mark-v2.png.optimized.webp" alt=""></span>', self.html)
        self.assertIn("background:rgba(11,16,23,.72)", self.html)
        self.assertIn(".hero-strength-stage", self.html)
        self.assertNotIn("levantamientos de halterofilia", self.html)
        self.assertNotIn("Gymratic", self.html)
        self.assertNotIn("<title>Entrenamiento", self.html)

    def test_homepage_disables_mobile_page_zoom(self):
        viewport = re.search(r'<meta name="viewport" content="([^"]+)"', self.html)
        self.assertIsNotNone(viewport)
        self.assertIn("width=device-width", viewport.group(1))
        self.assertIn("maximum-scale=1", viewport.group(1))
        self.assertIn("user-scalable=no", viewport.group(1))

    def test_homepage_labels_expired_sessions_explicitly(self):
        self.assertIn("expired: 'Expirada'", self.html)

    def test_homepage_exposes_all_canonical_routines(self):
        routine_paths = (
            "Rutina_Dia_1_Espalda_Biceps_V1.html",
            "Rutina_Dia_2_Pierna_Gluteo_V1.html",
            "Rutina_Dia_3_Pecho_Hombro_Triceps_V1.html",
            "Rutina_Dia_4_Pierna_Equilibrio_V1.html",
        )
        for path in routine_paths:
            self.assertIn(path, self.html)

    def test_all_routines_expose_final_countdown_feedback(self):
        for page in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = page.read_text(encoding="utf-8")
            with self.subTest(page=page.name):
                self.assertIn("countdown: [[880, .075, 0, .018], [1047, .12, .12, .022]]", source)
                self.assertIn("countdown: [12]", source)
                self.assertIn("playFeedback('countdown')", source)
                self.assertIn("chip.classList.toggle('is-countdown-final', entry.countdownFinal === true)", source)
                self.assertIn("currentActivity.remainingMs > 0 && currentActivity.remainingMs <= 3000", source)
                self.assertIn("activityPageStartedAt = Date.now()", source)
                self.assertIn("currentActivity?.startedAt >= activityPageStartedAt", source)
                self.assertIn("prefers-reduced-motion:reduce", source)
                self.assertIn("soundEnabled = localStorage.getItem(soundKey) !== 'off'", source)

    def test_homepage_profile_and_records_interactions_have_reduced_motion_aware_transitions(self):
        self.assertIn("#profileEditor[open] #profileForm { animation:profileFormReveal", self.html)
        self.assertIn("#profileEditor[open]", self.html)
        self.assertIn("animation:recommendationReveal", self.html)
        self.assertIn("document.documentElement.dataset.pageHidden = String(document.hidden)", self.html)
        self.assertIn('html[data-page-hidden="true"] .week-training-summary', self.html)
        records_css = (ROOT / "records.css").read_text(encoding="utf-8")
        records_js = (ROOT / "records.js").read_text(encoding="utf-8")
        self.assertIn(".session-list details[open] .session-performance { animation:session-detail-reveal", records_css)
        self.assertIn("select:focus-visible { outline:2px solid var(--cyan)", records_css)
        self.assertIn("@media(prefers-reduced-motion:reduce)", records_css)
        self.assertIn("document.documentElement.dataset.pageHidden = String(document.hidden)", records_js)

    def test_visual_refresh_has_shared_tokens_and_accessible_touch_controls(self):
        self.assertIn("--accent:var(--gk-color-accent);", self.html)
        self.assertIn(".button { min-height:50px;", self.html)
        self.assertIn(".profile-field input,.profile-field select { min-height:48px;", self.html)
        self.assertIn(":where(a,button,input,select,textarea,summary,[tabindex]):focus-visible", self.html)
        self.assertIn("@media (prefers-reduced-motion:reduce)", self.html)

    def test_oled_palette_and_optional_lite_mode_are_separate_from_training_data(self):
        styles = (ROOT / "display-mode.css").read_text(encoding="utf-8")
        preferences = (ROOT / "display-preferences.js").read_text(encoding="utf-8")
        progress_store = (ROOT / "progress-store.js").read_text(encoding="utf-8")
        self.assertIn('<meta name="theme-color" content="#000000">', self.html)
        self.assertIn('<script src="./display-preferences.js"></script>', self.html)
        self.assertIn('<link rel="stylesheet" href="./display-mode.css">', self.html)
        self.assertLess(self.html.index('<meta charset="utf-8">'), self.html.index('<meta name="theme-color" content="#000000">'))
        self.assertLess(self.html.index('<meta name="theme-color" content="#000000">'), self.html.index('<script src="./display-preferences.js"></script>'))
        self.assertLess(self.html.index('<script src="./display-preferences.js"></script>'), self.html.index('<style data-home-redesign="v2">'))
        self.assertIn('id="displayModeLiteToggle" type="checkbox"', self.html)
        self.assertNotIn('id="displayModeLiteToggle" type="checkbox" checked', self.html)
        self.assertIn("--gk-oled-black: #000", styles)
        self.assertIn('data-power-mode="lite"', styles)
        self.assertIn("animation: none !important", styles)
        self.assertIn("backdrop-filter: none !important", styles)
        self.assertIn("const DEFAULT_MODE = 'full'", preferences)
        self.assertIn("document.documentElement.dataset.powerMode !== 'lite'", self.html)
        self.assertIn("gymratik:display-mode-change', syncCoverArtMotion", self.html)
        self.assertIn("gymratik-display-mode-v1", preferences)
        self.assertNotIn("gymratik-display-mode-v1", progress_store)
        self.assertEqual(self.manifest["theme_color"], "#000000")
        self.assertEqual(self.manifest["background_color"], "#000000")

    def test_lite_toggle_updates_cover_art_and_mode_status(self):
        motion_start = self.html.index("    const splashPoseArt = document.querySelector('#splashPoseArt');")
        motion_end = self.html.index("    const updateState = document.querySelector('#updateState');", motion_start)
        settings_start = self.html.index("    const displayModeToggle = document.querySelector('#displayModeLiteToggle');")
        settings_end = self.html.index("    const pageTitle = document.querySelector('#pageTitle');", settings_start)
        script = r"""
const assert = require('node:assert/strict');
const values = new Map([['gymratik-display-mode-v1', 'lite']]);
const listeners = new Map();
class MutationObserver { observe() {} }
class Image {
  constructor(src, motionSrc = '') { this.attributes = new Map([['src', src]]); this.dataset = { motionSrc }; }
  getAttribute(name) { return this.attributes.get(name) ?? null; }
  setAttribute(name, value) { this.attributes.set(name, String(value)); }
}
const elements = new Map([
  ['#splashPoseArt', new Image('/assets/cover-motion.gif', '/assets/cover-motion.gif')],
  ['#updateNotice', { hidden: true, dataset: { detected: 'false' } }],
  ['#updateNoticeArt', new Image('/assets/update-motion.gif', '/assets/update-motion.gif')],
  ['#updateNoticeProgress', {}],
  ['#manualUpdateButton', {}],
  ['#displayModeLiteToggle', { checked: false, addEventListener(type, listener) { listeners.set(`toggle:${type}`, listener); } }],
  ['#displayModeStatus', { textContent: '' }],
]);
global.MutationObserver = MutationObserver;
global.CustomEvent = class CustomEvent { constructor(type, options = {}) { this.type = type; this.detail = options.detail; } };
const root = { dataset: {}, classList: { contains: name => name === 'gymratik-loading' } };
global.document = {
  documentElement: root,
  hidden: false,
  visibilityState: 'visible',
  querySelector(selector) { return elements.get(selector) ?? null; },
  addEventListener(type, listener) { listeners.set(`document:${type}`, listener); },
};
global.window = {
  localStorage: {
    getItem(key) { return values.get(key) ?? null; },
    setItem(key, value) { values.set(key, String(value)); },
  },
  matchMedia() { return { matches: false, addEventListener() {} }; },
  addEventListener(type, listener) { listeners.set(type, [...(listeners.get(type) ?? []), listener]); },
  dispatchEvent(event) { for (const listener of listeners.get(event.type) ?? []) listener(event); return true; },
};
require(__PREFERENCES_PATH__);
new Function(__MOTION_BLOCK__)();
new Function(__SETTINGS_BLOCK__)();
const toggle = elements.get('#displayModeLiteToggle');
const status = elements.get('#displayModeStatus');
const cover = elements.get('#splashPoseArt');
assert.equal(toggle.checked, true);
assert.equal(status.textContent, 'Modo Lite activo en esta instalación.');
assert.equal(cover.getAttribute('src'), '/assets/gymratik-cover-seated-v1-poster.webp');
toggle.checked = false;
listeners.get('toggle:change')();
assert.equal(window.GymratikDisplayPreferences.getMode(), 'full');
assert.equal(status.textContent, 'Modo completo activo; la paleta OLED oscura se aplica siempre.');
assert.equal(cover.getAttribute('src'), '/assets/cover-motion.gif');
toggle.checked = true;
listeners.get('toggle:change')();
assert.equal(window.GymratikDisplayPreferences.getMode(), 'lite');
assert.equal(cover.getAttribute('src'), '/assets/gymratik-cover-seated-v1-poster.webp');
"""
        script = script.replace("__PREFERENCES_PATH__", json.dumps(str(ROOT / "display-preferences.js")))
        script = script.replace("__MOTION_BLOCK__", json.dumps(self.html[motion_start:motion_end]))
        script = script.replace("__SETTINGS_BLOCK__", json.dumps(self.html[settings_start:settings_end]))
        result = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_muscle_volume_profiles_match_all_canonical_exercises_and_series(self):
        raw = re.search(r'<script type="application/json" id="routineMuscleProfileData">([\s\S]*?)</script>', self.html)
        self.assertIsNotNone(raw)
        profiles = json.loads(raw.group(1))["routines"]
        canonical_files = sorted(CANONICAL.glob("Rutina_Dia_*_V1.html"))
        self.assertEqual(len(canonical_files), 4)
        allowed = set(json.loads(raw.group(1))["labels"])
        catalog = re.search(r"const routineCatalog = \[([\s\S]*?)\n    \];", self.html).group(1)
        for index, page in enumerate(canonical_files, start=1):
            routine_id = f"day{index}"
            trackers = re.findall(r'<div class="exerciseTracker"[^>]*data-exercise="(\d+)"[^>]*data-series-keys="([^"]+)"', page.read_text(encoding="utf-8"))
            expected = {exercise: len(keys.split()) for exercise, keys in trackers}
            actual = {item["exerciseId"]: item["series"] for item in profiles[routine_id]}
            self.assertEqual(actual, expected, routine_id)
            self.assertTrue(all(item["primary"] for item in profiles[routine_id]))
            for item in profiles[routine_id]:
                self.assertTrue(set(item["primary"] + item["secondary"]).issubset(allowed))
                self.assertFalse(set(item["primary"]) & set(item["secondary"]))
        for day, total in ((1, 23), (2, 23), (3, 22), (4, 22)):
            self.assertIn(f"routineId: 'day{day}'", catalog)
            self.assertEqual(sum(item["series"] for item in profiles[f"day{day}"]), total)

    def test_routine_names_describe_the_programmed_focus(self):
        for title in (
            "Espalda, bíceps y deltoides posteriores",
            "Cuádriceps, glúteos e isquiosurales",
            "Pecho, hombros y tríceps",
            "Pierna, cadera y abdomen",
        ):
            self.assertIn(title, self.html)
        self.assertIn("routineId: 'day1'", self.html)
        self.assertIn("routineId: 'day4'", self.html)
        expected_titles = (
            ("Rutina_Dia_1_Espalda_Biceps_V1.html", "Día 1 · Espalda, bíceps y deltoides posteriores · rutina v4", "DÍA 1 · ESPALDA, BÍCEPS Y DELTOIDES POSTERIORES"),
            ("Rutina_Dia_2_Pierna_Gluteo_V1.html", "Día 2 · Cuádriceps, glúteos e isquiosurales · rutina v4", "DÍA 2 · CUÁDRICEPS, GLÚTEOS E ISQUIOSURALES"),
            ("Rutina_Dia_3_Pecho_Hombro_Triceps_V1.html", "Día 3 · Pecho, hombros y tríceps · rutina v4", "DÍA 3 · PECHO, HOMBROS Y TRÍCEPS"),
            ("Rutina_Dia_4_Pierna_Equilibrio_V1.html", "Día 4 · Pierna, cadera y abdomen · rutina v4", "DÍA 4 · PIERNA, CADERA Y ABDOMEN"),
        )
        for day, (filename, title, heading) in enumerate(expected_titles, start=1):
            with self.subTest(day=day):
                routine = (CANONICAL / filename).read_text(encoding="utf-8")
                self.assertIn(f"<title>{title}</title>", routine)
                self.assertIn(f"<h1>{heading}</h1>", routine)

    def test_homepage_summary_marks_four_days_in_the_rotation(self):
        self.assertIn("Calienta, entrena con técnica y registra cada serie.", self.html)
        self.assertIn('<span class="plan-pill">4 días en rotación · 90 series</span>', self.html)
        self.assertIn('<div class="quick-stat"><strong>4</strong><span>días en la rotación</span></div>', self.html)
        self.assertIn('<div class="quick-stat"><strong>90</strong><span>series efectivas por ciclo</span></div>', self.html)
        self.assertIn('Día 4</span>', self.html)
        self.assertIn("title: 'Pierna, cadera y abdomen'", self.html)
        self.assertNotIn('Día 4 · opcional', self.html)
        self.assertNotIn('Día 4 opcional', self.html)
        self.assertNotIn('optional: true', self.html)
        day4 = (CANONICAL / 'Rutina_Dia_4_Pierna_Equilibrio_V1.html').read_text(encoding='utf-8')
        self.assertIn('DÍA 4 · PIERNA, CADERA Y ABDOMEN', day4)
        self.assertNotIn('DÍA 4 · OPCIONAL', day4)
        self.assertIn('id="nextSessionTitle"', self.html)
        self.assertIn('href="#routines">Ver plan completo</a>', self.html)

    def test_homepage_fallback_counts_match_catalog_and_canonical_routines(self):
        catalog = re.search(r"const routineCatalog = \[([\s\S]*?)\n    \];", self.html).group(1)
        entries = {
            int(day): (int(exercises), int(series))
            for day, exercises, series in re.findall(
                r"routineId: 'day(\d)'.*?totalExercises: (\d+), totalSeries: (\d+)", catalog
            )
        }
        self.assertEqual(set(entries), {1, 2, 3, 4})
        initial_meta = re.search(r'id="nextSessionMeta">(\d+) ejercicios · (\d+) series', self.html)
        self.assertIsNotNone(initial_meta)
        self.assertEqual(tuple(map(int, initial_meta.groups())), entries[1])
        card_meta = [tuple(map(int, value)) for value in re.findall(r'class="routine-status">(\d+) ejercicios · (\d+) series', self.html)]
        self.assertEqual(card_meta, [entries[day] for day in range(1, 5)])
        for day in range(1, 5):
            page = next(CANONICAL.glob(f"Rutina_Dia_{day}_*_V1.html")).read_text(encoding="utf-8")
            trackers = re.findall(r'<div class="exerciseTracker"[^>]*data-series-keys="([^"]+)"', page)
            self.assertEqual(entries[day], (len(trackers), sum(len(keys.split()) for keys in trackers)))

    def test_mobile_navigation_keeps_core_home_destinations_reachable(self):
        nav = re.search(r'<nav class="mobile-primary-nav" aria-label="Navegación principal">([\s\S]*?)</nav>', self.html)
        self.assertIsNotNone(nav)
        body = nav.group(1)
        for destination in ('href="./"', 'href="#routines"', 'href="#progress"', 'href="./records.html"', 'href="#profile"'):
            self.assertIn(destination, body)
        self.assertIn('aria-current="page"', body)
        self.assertIn('href="./app-navigation.css"', self.html)
        navigation_css = (ROOT / "app-navigation.css").read_text(encoding="utf-8")
        self.assertIn("@media (max-width: 560px)", navigation_css)
        self.assertIn("env(safe-area-inset-bottom", navigation_css)
        self.assertIn("min-height: 50px", navigation_css)

    def test_homepage_uses_four_local_visual_references(self):
        image_paths = tuple(f"./assets/branding/routine-covers/day{day}.webp" for day in range(1, 5))
        for day, path in enumerate(image_paths, start=1):
            with self.subTest(path=path):
                self.assertEqual(self.html.count(path), 3 if day == 1 else 2)
                self.assertTrue((ROOT / path.removeprefix("./")).is_file())
        self.assertEqual(self.html.count('class="routine-card"'), 4)
        self.assertIn(".routine-visual img.routine-cover-art { box-sizing:border-box; object-fit:contain", self.html)
        self.assertIn(".routine-card:hover .routine-visual img:not(.routine-cover-art)", self.html)
        self.assertNotIn(".routine-card:hover .routine-visual img { transform:scale", self.html)
        self.assertIn("rgba(10,15,21,.24)", self.html)
        self.assertNotIn("Gymrats en pose", self.html)
        self.assertEqual(self.html.count("alt=\"Lámina anatómica:"), 5)
        self.assertIn(".next-session-image { display:block; width:100%; height:100%; min-height:264px; object-fit:contain", self.html)
        self.assertIn(".next-session-image { width:100%; height:clamp(142px,42vw,176px); min-height:0", self.html)
        self.assertIn("músculos trabajados en ${catalog.title}, destacados en rojo", self.html)

    def test_routine_cover_assets_keep_full_transparent_art_within_budget(self):
        for day in range(1, 5):
            path = ROOT / "assets" / "branding" / "routine-covers" / f"day{day}.webp"
            with self.subTest(day=day):
                self.assertLessEqual(path.stat().st_size, 450_000)
                with Image.open(path) as cover:
                    self.assertEqual(cover.size, (1536, 1024))
                    self.assertEqual(cover.mode, "RGBA")
                    self.assertLessEqual(cover.getchannel("A").getextrema()[0], 1)
                    red, green, blue = cover.convert("RGB").split()
                    red_emphasis = ImageChops.darker(
                        ImageChops.subtract(red, green),
                        ImageChops.subtract(red, blue),
                    ).point(lambda value: 255 if value > 32 else 0)
                    cyan_emphasis = ImageChops.darker(
                        ImageChops.subtract(green, red),
                        ImageChops.subtract(blue, red),
                    ).point(lambda value: 255 if value > 32 else 0)
                    self.assertGreater(sum(red_emphasis.histogram()[1:]), 20_000)
                    self.assertLess(sum(cyan_emphasis.histogram()[1:]), 500)

    def test_pwa_icon_is_dedicated_transparent_mark_with_maskable_variants(self):
        declared_sizes = {"any": set(), "maskable": set()}
        for icon in self.manifest["icons"]:
            with self.subTest(icon=icon):
                icon_path = ROOT / icon["src"].removeprefix("./")
                data = icon_path.read_bytes()
                self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
                self.assertEqual(icon["type"], "image/png")
                self.assertIn(icon["purpose"], declared_sizes)
                self.assertTrue(icon_path.name.startswith("gymratik-pwa-icon-v8-"))
                self.assertLess(icon_path.stat().st_size, 500_000)
                with Image.open(icon_path) as mark:
                    self.assertEqual(icon["sizes"], f"{mark.width}x{mark.height}")
                    self.assertEqual(mark.width, mark.height)
                    self.assertLessEqual(mark.getchannel("A").getextrema()[0], 1)
                    self.assertEqual(mark.getchannel("A").getpixel((0, 0)), 0)
                    if icon["purpose"] == "maskable":
                        safe_zone = Image.new("L", mark.size, 0)
                        ImageDraw.Draw(safe_zone).ellipse(
                            (
                                mark.width * 0.1,
                                mark.height * 0.1,
                                mark.width * 0.9,
                                mark.height * 0.9,
                            ),
                            fill=255,
                        )
                        outside_safe_zone = ImageChops.multiply(
                            mark.getchannel("A"), ImageChops.invert(safe_zone)
                        )
                        self.assertLessEqual(outside_safe_zone.getextrema()[1], 8)
                    declared_sizes[icon["purpose"]].add(mark.size)
        self.assertEqual(declared_sizes["any"], {(192, 192), (512, 512)})
        self.assertEqual(declared_sizes["maskable"], {(192, 192), (512, 512)})
        self.assertIn('href="./assets/branding/gymratik-pwa-icon-v8-192.png"', self.html)
        self.assertIn('href="./assets/branding/gymratik-mascots-mark-v2.png.optimized.webp"', self.html)

    def test_pwa_precache_derives_installed_icons_from_manifest(self):
        from scripts.build_pwa_service_worker import build_precache

        resources = set(build_precache())
        worker = (ROOT / "sw.js").read_text(encoding="utf-8")
        for icon in self.manifest["icons"]:
            with self.subTest(icon=icon["src"]):
                self.assertIn(icon["src"], resources)
                self.assertIn(icon["src"].removeprefix("./"), worker)

    def test_pwa_precache_includes_shared_display_stylesheets(self):
        resources = set(build_precache())
        self.assertIn("./display-mode.css", resources)
        self.assertIn("./routine-liquid-glass-v13.css", resources)

    def test_homepage_checks_for_service_worker_updates_on_open(self):
        self.assertIn("updateViaCache: 'none'", self.html)
        self.assertIn("registration.update()", self.html)
        self.assertNotIn("updateInstallVisibility", self.html)
        self.assertNotIn("SYNC_APP", self.html)
        self.assertIn("event.data?.type === 'APP_UPDATED'", self.html)
        self.assertIn("navigator.serviceWorker?.addEventListener('message'", self.html)
        self.assertIn("registration.waiting.postMessage({ type: 'ACTIVATE_UPDATE' })", self.html)
        self.assertIn("SYNC_TIMEOUT_MS = 20000", self.html)
        self.assertIn('name="gymratik-resource-estimate"', self.html)
        self.assertIn("applicationBytes", self.html)
        self.assertIn("imageBytes", self.html)

    def test_network_defer_reason_distinguishes_cellular_from_data_saver(self):
        self.assertIn("const isCellular = connectionType === 'cellular';", self.html)
        self.assertIn("const isDataSaver = navigator.connection?.saveData === true;", self.html)
        self.assertIn(": isDataSaver\n              ? 'está activado el ahorro de datos'", self.html)

    def test_install_size_estimate_matches_the_generated_offline_package(self):
        match = re.search(r'<meta name="gymratik-resource-estimate" content=\'([^\']+)\'>', self.html)
        self.assertIsNotNone(match)
        estimate = json.loads(match.group(1))
        package = {
            resource: resource_size(ROOT / Path(resource.removeprefix("./")))
            for resource in build_precache()
        }
        package["./sw.js"] = resource_size(ROOT / "sw.js")
        actual_images = sum(size for resource, size in package.items() if Path(resource).suffix.lower() in IMAGE_SUFFIXES)
        actual_total = sum(package.values())
        self.assertEqual(int(estimate["totalBytes"]), actual_total)
        self.assertEqual(int(estimate["imageBytes"]), actual_images)
        self.assertEqual(int(estimate["applicationBytes"]), actual_total - actual_images)

    def test_cellular_updates_require_explicit_check_and_use_the_mascot_animation(self):
        self.assertIn('id="updateNotice" class="update-notice"', self.html)
        self.assertIn('id="updateNoticeArt"', self.html)
        self.assertIn('id="manualUpdateButton"', self.html)
        self.assertIn('data-motion-src="./assets/branding/gymratik-cover-seated-breath-50fps.webp"', self.html)
        self.assertIn("connectionType === 'cellular'", self.html)
        self.assertIn("preference === 'always' || isWifi", self.html)
        self.assertIn("localStorage.getItem(NETWORK_PREFERENCE_KEY) || 'ask'", self.html)
        self.assertIn("gymratik-network-preference-v2", self.html)
        self.assertNotIn("networkPreference.disabled = true", self.html)
        self.assertIn("Comprobar y descargar", self.html)
        self.assertIn("(!firstInstall && isManualReload)", self.html)
        self.assertIn("consumeManualUpdateRequest()", self.html)
        self.assertIn("MANUAL_UPDATE_REQUEST_TTL_MS", self.html)
        self.assertIn("showDeferredUpdateNotice(waitingAtOpen || installInProgress, waitingAtOpen, deferredNetworkReason)", self.html)
        self.assertIn("showUpdateDetectedAnimation()", self.html)
        self.assertIn("if (!document.documentElement.classList.contains('gymratik-loading'))", self.html)
        self.assertIn("updateNotice.dataset.detected = 'true'", self.html)
        self.assertIn("la aplicación esperará a que pulses el botón de comprobación", self.html)
        self.assertIn("['2g', '3g', '4g', 'slow-2g'].includes(effectiveType)", self.html)
        self.assertIn("Preferencia predeterminada: automática en Wi‑Fi", self.html)
        self.assertIn(".app-splash.update-detected .splash-mascot-poses", self.html)
        self.assertIn("prefers-reduced-motion:reduce", self.html)

    def test_update_notice_reports_precache_progress_and_completion(self):
        self.assertIn('id="updateNoticeProgress" class="update-notice-progress" role="progressbar"', self.html)
        self.assertIn('aria-label="Progreso de actualización"', self.html)
        self.assertIn("updateNoticeTitle.textContent = 'Actualizando Gymratik';", self.html)
        self.assertIn("updateNoticeProgress.setAttribute('aria-valuenow', String(percent));", self.html)
        self.assertIn("updateNoticeProgressText.textContent = `${completed} de ${total} recursos (${percent}%).`;", self.html)
        self.assertIn("updateNoticeTitle.textContent = 'Actualización lista';", self.html)
        self.assertIn("updateNoticeProgressText.textContent = 'Actualización completada.';", self.html)

    def test_share_invitation_personalizes_name_and_offers_native_and_copy_paths(self):
        self.assertIn('id="shareAppButton"', self.html)
        self.assertIn('class="share-invite-promo"', self.html)
        self.assertIn(".share-invite-promo:hover,.share-invite-promo:focus-within", self.html)
        self.assertIn("share-invite-promo .button::after", self.html)
        self.assertIn("share-invite-promo,.share-invite-promo .button::after { animation:none!important; }", self.html)
        self.assertIn('id="shareInviteDialog"', self.html)
        self.assertIn('id="shareInviteName"', self.html)
        self.assertIn('id="shareInviteMessage"', self.html)
        self.assertIn("¡Hola, ${recipientName}! Te comparto Gymratik", self.html)
        self.assertIn("new URL('./', window.location.href).href", self.html)
        self.assertIn("navigator.share({ title: 'Gymratik · Entrenamiento', text: payload.text, url: payload.url })", self.html)
        self.assertIn("if (!navigator.clipboard?.writeText)", self.html)
        self.assertIn("await navigator.clipboard.writeText(payload.message)", self.html)
        self.assertIn("shareInviteName.value = '';", self.html)

    def test_browser_context_invites_installation_and_hides_profile_and_history(self):
        self.assertTrue((ROOT / "install-gate.js").is_file())
        self.assertIn('src="./install-gate.js"', self.html)
        self.assertIn("data-gymratik-installed=\"false\"", self.html)
        gate = (ROOT / "install-gate.js").read_text(encoding="utf-8")
        self.assertIn("Lleva Gymratik contigo", gate)
        self.assertIn("mascot-install-phone.webp", gate)
        self.assertIn("invite.showModal()", gate)
        self.assertIn("#gymratikInstallInvite:not([open]){display:none!important}", gate)
        self.assertIn("font-size:clamp(31px,8vw,40px)", gate)
        self.assertIn("display-mode: standalone", gate)
        self.assertIn("window.navigator.standalone === true", gate)
        self.assertIn("tracker.inert = !installed", gate)
        for selector in ('#progress', '#progress-detail', '#profile', '.profile-chip', '.footer-actions'):
            with self.subTest(selector=selector):
                self.assertIn(f'html[data-gymratik-installed="false"] {selector}', self.html)
        self.assertIn('aria-label="Cerrar invitación y continuar"', (ROOT / "install-gate.js").read_text(encoding="utf-8"))
        self.assertIn("window.addEventListener('appinstalled'", (ROOT / "install-gate.js").read_text(encoding="utf-8"))

    def test_homepage_shows_last_successful_update(self):
        self.assertIn('id="updateState"', self.html)
        self.assertIn('Aplicación y recursos offline actualizados:', self.html)
        self.assertIn('Aplicación y recursos offline: comprobando actualización…', self.html)
        self.assertIn("gymratik-last-update-v1", self.html)
        self.assertNotIn('id="connectionState"', self.html)
        self.assertNotIn('Conectado', self.html)

    def test_homepage_keeps_mobile_hero_content_inside_the_viewport(self):
        self.assertIn('.hero > * { min-width:0; }', self.html)
        self.assertIn('overflow-wrap:anywhere', self.html)
        self.assertIn('.next-session-card { grid-template-columns:minmax(0,1fr); gap:10px; }', self.html)
        self.assertIn('h1 { max-width:100%; font-size:clamp(2.8rem,14vw,5.2rem); }', self.html)

    def test_homepage_shows_a_brief_splash_until_local_data_initialization_settles(self):
        self.assertIn("document.documentElement.classList.add('gymratik-loading')", self.html)
        self.assertIn('id="appSplash" class="app-splash" role="status"', self.html)
        self.assertIn('class="splash-mascot-poses" aria-hidden="true"', self.html)
        self.assertIn('id="splashPoseArt" class="splash-pose"', self.html)
        self.assertIn('data-motion-src="./assets/branding/gymratik-cover-seated-breath-50fps.webp"', self.html)
        self.assertIn('src="./assets/branding/gymratik-cover-seated-v1-poster.webp"', self.html)
        self.assertIn("Leyendo el avance guardado", self.html)
        self.assertIn('html.gymratik-loading .app-splash', self.html)
        self.assertIn('.app-splash[aria-hidden="true"] { opacity:0!important; visibility:hidden!important; pointer-events:none!important; transition:none!important; }', self.html)
        self.assertIn("document.documentElement.classList.remove('gymratik-loading')", self.html)
        self.assertIn("await networkDecisionPhase", self.html)
        self.assertIn("if (!navigator.serviceWorker?.controller) await syncTask", self.html)
        self.assertNotIn("await Promise.all([localInitialization, syncTask])", self.html)
        self.assertIn("1000 - (performance.now() - start)", self.html)
        self.assertIn('id="splashRetry"', self.html)
        self.assertIn("Tus datos permanecen en este dispositivo", self.html)
        self.assertIn("setAttribute('aria-hidden', 'true')", self.html)
        self.assertIn("@media (prefers-reduced-motion:reduce)", self.html)

    def test_loading_states_have_motion_and_do_not_stick_when_history_is_unavailable(self):
        self.assertIn('class="session-history-empty" data-loading="true" aria-busy="true">Cargando historial…', self.html)
        self.assertIn(".session-history-empty[data-loading=\"true\"]::after", self.html)
        self.assertIn("animation:historyLoadingRhythm 1.15s ease-in-out infinite", self.html)
        self.assertIn("@keyframes historyLoadingRhythm", self.html)
        refresh = self.html.split("async function refreshProfile()", 1)[1].split("async function refreshProgress()", 1)[0]
        self.assertIn("Instala Gymratik para guardar y consultar tus sesiones.", refresh)
        self.assertNotIn("Cargando historial…", refresh)

    def test_network_permission_is_explained_and_chosen_inside_the_splash(self):
        self.assertIn('id="splashNetworkActions"', self.html)
        self.assertIn('id="splashAllowNetwork"', self.html)
        self.assertIn('id="splashSkipNetwork"', self.html)
        self.assertIn("function requestNetworkPermission(message, sizeNote)", self.html)
        self.assertIn("No se descargará nada hasta que elijas una opción.", self.html)
        self.assertIn("allowed = await requestNetworkPermission(", self.html)
        self.assertIn("if (!allowed) {", self.html)
        self.assertIn("primera vez.", self.html)

    def test_detected_pwa_updates_activate_automatically_on_allowed_networks(self):
        self.assertIn("preference === 'always' || isWifi", self.html)
        self.assertIn("localStorage.getItem(NETWORK_PREFERENCE_KEY) || 'ask'", self.html)
        self.assertIn("(!firstInstall && isManualReload)", self.html)
        self.assertIn("networkUpdateDeferred", self.html)
        self.assertIn("no se pudo confirmar Wi‑Fi", self.html)
        self.assertIn("preference === 'always'", self.html)
        self.assertIn("registration.waiting.postMessage({ type: 'ACTIVATE_UPDATE' })", self.html)
        self.assertIn("Actualización completa detectada; se está aplicando automáticamente.", self.html)
        self.assertLess(self.html.index("if (!allowed) {"), self.html.index("if (registration.waiting) {", self.html.index("const updateResult")))
        self.assertIn("la aplicación esperará a que pulses el botón de comprobación", self.html)
        self.assertIn("Comprobar y descargar", self.html)

    def test_homepage_prioritizes_next_session_and_gym_flow(self):
        self.assertIn('id="pageTitle">Empieza a tu ritmo.', self.html)
        self.assertIn('id="nextSessionCta"', self.html)
        self.assertIn('id="weekTrainingCount"', self.html)
        self.assertIn('id="weekTrainingPills"', self.html)
        self.assertIn('id="todayProgressCard"', self.html)
        self.assertIn('id="todayProgressValue"', self.html)
        self.assertIn('id="todayProgressTrack"', self.html)
        self.assertIn("function renderTodayProgress(dashboard", self.html)
        self.assertIn("Sesión activa; el avance se guarda automáticamente.", self.html)
        self.assertIn('id="nextSessionReason"', self.html)
        self.assertIn('id="recommendationQuality"', self.html)
        self.assertIn('.recommendation-quality[data-quality="fallback"]', self.html)
        self.assertIn('data-quality="loading">Revisando sesiones locales…', self.html)
        self.assertIn("label: 'Instala Gymratik para analizar tus registros'", self.html)
        self.assertIn("label: 'No se pudo leer tu historial local'", self.html)
        self.assertIn("No se pudo leer el historial; se muestra el inicio de la rotación.", self.html)
        self.assertIn('class="recommendation-reason" role="status" aria-live="polite"', self.html)
        self.assertIn('Motivo y datos', self.html)
        self.assertIn('id="nextSessionDetail"', self.html)
        self.assertIn('<summary>Ver explicación completa</summary>', self.html)
        self.assertLess(self.html.index('id="nextSessionCta"'), self.html.index('id="nextSessionReason"'))
        self.assertLess(self.html.index('id="nextSessionReason"'), self.html.index('class="hero-trust"'))
        self.assertIn('@keyframes weekTrainingPillIn', self.html)
        self.assertIn('.week-training-pill,.week-training-pill-art,.week-training-pill-art-wrap::before,.week-training-pill-state { animation:none!important; will-change:auto!important; }', self.html)
        self.assertIn("art.src = routine.image", self.html)
        self.assertIn("week-training-pill-art-wrap", self.html)
        self.assertIn("weekTrainingMusclePulse", self.html)
        self.assertIn('id="nextSessionLink"', self.html)
        self.assertIn('id="nextSessionMuscles"', self.html)
        self.assertIn('id="nextSessionMuscleAnterior"', self.html)
        self.assertIn('id="nextSessionMusclePosterior"', self.html)
        self.assertIn('id="nextSessionMuscleTags"', self.html)
        self.assertIn("const anatomyPrefix = catalog.trainingGroup === 'lower' ? 'lower' : 'upper';", self.html)
        self.assertIn("routineMuscleProfiles[catalog.routineId]", self.html)
        self.assertIn('function renderNextSession', self.html)
        self.assertIn("pageTitle.textContent = continuing", self.html)
        self.assertIn("? 'Retoma tu sesión.'", self.html)
        self.assertIn("? 'Hoy ya avanzaste.'", self.html)
        self.assertIn("`Tu siguiente sesión es ${catalog.day}.`", self.html)
        self.assertIn('Continúa donde te quedaste', self.html)
        self.assertIn('Calentamiento incluido', self.html)
        self.assertIn('Tres pasos y a entrenar.', self.html)
        self.assertIn('Mi avance', self.html)
        self.assertIn('Proteger avance', self.html)

    def test_homepage_has_subtle_poster_drift_and_splash_uses_a_slow_closed_50fps_loop(self):
        self.assertIn('class="hero-strength-stage" aria-hidden="true"', self.html)
        self.assertIn('id="heroStrengthArt" class="hero-strength-art"', self.html)
        self.assertIn('id="splashPoseArt"', self.html)
        self.assertIn('src="./assets/branding/gymratik-cover-seated-v1-poster.webp" alt="" width="372" height="332" fetchpriority="high"', self.html)
        self.assertEqual(self.html.count('data-motion-src="./assets/branding/gymratik-cover-seated-breath-50fps.webp"'), 2)
        self.assertIn("setCoverArtPlayback(splashPoseArt, pageVisible && splashVisible)", self.html)
        self.assertNotIn("setCoverArtPlayback(heroStrengthArt", self.html)
        self.assertNotIn("new IntersectionObserver", self.html)
        self.assertIn("animation:coverArtDrift 24s ease-in-out infinite alternate", self.html)
        self.assertIn("@keyframes coverArtDrift", self.html)
        self.assertIn("setCoverArtPlayback", self.html)
        self.assertIn("reducedMotionQuery.matches", self.html)
        self.assertIn("document.visibilityState === 'visible'", self.html)
        self.assertIn("new MutationObserver(syncCoverArtMotion)", self.html)
        self.assertIn("@media (prefers-reduced-motion:reduce)", self.html)
        self.assertIn(".hero-strength-stage { position:absolute; z-index:0; inset:0 0 auto; height:min(100%,430px);", self.html)
        self.assertIn("opacity:.88;", self.html)
        self.assertIn("height:clamp(220px,44vw,300px); opacity:.78", self.html)
        self.assertIn("height:clamp(215px,64vw,290px); opacity:.72", self.html)
        self.assertIn("height:clamp(215px,64vw,290px)", self.html)
        self.assertIn("margin:auto; aspect-ratio:3/2; object-fit:contain; object-position:center", self.html)
        source = ROOT / "assets/branding/gymratik-cover-seated-v1-source.png"
        self.assertTrue(source.is_file(), "La fuente original debe seguir disponible para edición en Krita")
        animation = ROOT / "assets/branding/gymratik-cover-seated-breath-50fps.webp"
        poster = ROOT / "assets/branding/gymratik-cover-seated-v1-poster.webp"
        self.assertTrue(animation.is_file())
        self.assertTrue(poster.is_file())
        self.assertLess(animation.stat().st_size, 3_000_000, "La animación de carga debe seguir comprimida para red móvil")
        with Image.open(poster) as cover:
            self.assertEqual(cover.n_frames, 1, "La portada debe ser una imagen estática")
            self.assertEqual(cover.size, (372, 332))
            self.assertEqual(cover.mode, "RGBA")
            self.assertEqual(cover.getchannel("A").getextrema()[0], 0)
        with Image.open(animation) as image:
            self.assertEqual(image.format, "WEBP")
            self.assertGreaterEqual(image.n_frames, 300, "El ciclo lento debe mantener suficientes fotogramas")
            self.assertEqual(image.info.get("loop"), 0, "El loop debe repetirse sin límite")
            frame_durations = read_webp_frame_durations(animation)
            self.assertEqual(len(frame_durations), image.n_frames)
            self.assertTrue(all(duration in {20, 40} for duration in frame_durations))
            cycle_ms = sum(frame_durations)
            self.assertAlmostEqual(cycle_ms, 6_200, delta=20, msg="El ciclo debe mantener una cadencia efectiva de 50 fps")
            image.seek(0)
            start = image.convert("RGBA")
            self.assertEqual(start.size, (288, 258))
            self.assertEqual(start.getpixel((0, 0))[3], 0)
            self.assertGreaterEqual(cycle_ms, 6_000, "La bienvenida animada debe moverse despacio")
            self.assertLessEqual(cycle_ms / image.n_frames, 21, "El movimiento debe conservar una cadencia cercana a 50 fps")
            image.seek(image.n_frames - 1)
            end = image.convert("RGBA")
            loop_error = ImageStat.Stat(ImageChops.difference(start.convert("RGB"), end.convert("RGB"))).mean
            self.assertLess(sum(loop_error) / len(loop_error), 2.0, "El cierre del bucle no debe producir un salto visible")
            for index in range(image.n_frames):
                image.seek(index)
                alpha = image.convert("RGBA").getchannel("A")
                bounds = alpha.getbbox()
                self.assertIsNotNone(bounds)
                safe_x = round(image.width * 0.05)
                safe_y = round(image.height * 0.05)
                self.assertGreaterEqual(bounds[0], safe_x)
                self.assertGreaterEqual(bounds[1], safe_y)
                self.assertLessEqual(bounds[2], image.width - safe_x)
                self.assertLessEqual(bounds[3], image.height - safe_y)
            image.seek(image.n_frames // 2)
            middle = image.convert("RGBA")
            breathing_change = ImageChops.difference(start, middle)
            self.assertIsNotNone(breathing_change.crop((65, 65, 282, 236)).getbbox(), "La deformación local debe mover el torso al respirar")
        self.assertNotIn("gymratik-machine-sprite.webp", self.html)
        self.assertNotIn("@keyframes coverPoseOne", self.html)
        self.assertNotIn("@keyframes coverPoseTwo", self.html)
        self.assertNotIn("weightlifting-v2.webp", self.html)
        self.assertIn("elapsedDays === 2 ? 'antier'", self.html)
        self.assertIn('`el ${weekday} pasado`', self.html)
        self.assertIn('activityWeekStart < currentWeekStart', self.html)
        self.assertIn('width:62px; height:62px; flex:0 0 62px', self.html)
        self.assertIn('font-size:1.25rem', self.html)
        self.assertIn('font-size:1.15rem', self.html)
        self.assertNotIn('class="hero-mascot-bg" src="./data/profile/mascot-install-phone.webp"', self.html)

    def test_homepage_exposes_persistent_progress_dashboard(self):
        self.assertIn('src="./progress-store.js"', self.html)
        self.assertIn('progressRecordedSeries', self.html)
        self.assertIn('progressTodaySeries', self.html)
        self.assertIn('TrainingProgressStore', self.html)
        self.assertIn('persistButton', self.html)
        self.assertIn('id="storageProtectionStatus" class="progress-note" role="status" aria-live="polite"', self.html)
        self.assertIn('async function refreshStorageProtectionStatus(requestResult = null)', self.html)
        self.assertIn('status?.persistenceSupported', self.html)
        self.assertIn('status.persistent', self.html)
        self.assertIn('refreshStorageProtectionStatus();', self.html)
        self.assertIn('id="resetAllButton"', self.html)
        self.assertIn('clearAll()', self.html)

    def test_routine_progress_rows_explain_state_group_and_percentage_accessibly(self):
        shared_stylesheet = '<link rel="stylesheet" href="./ui-system.css">'
        self.assertEqual(self.html.count(shared_stylesheet), 1)
        self.assertGreater(self.html.index(shared_stylesheet), self.html.rfind('</style>'))
        self.assertIn('<body data-ui-surface="home">', self.html)
        for group in ('pull', 'lower', 'push', 'core'):
            self.assertIn(f'data-routine-group="{group}"', self.html)
        start = self.html.index('    function createRoutineProgressRow(')
        end = self.html.index('\n    function renderProgress(', start)
        helper = self.html[start:end]
        script = r"""
const assert = require('node:assert/strict');
class Element {
  constructor() { this.dataset = {}; this.attributes = {}; this.children = []; this.textContent = ''; this.style = { setProperty(name, value) { this[name] = value; } }; }
  setAttribute(name, value) { this.attributes[name] = value; }
  append(...nodes) { this.children.push(...nodes); }
}
global.document = { createElement() { return new Element(); }, createTextNode(text) { return { textContent: text }; } };
const boundedNumber = value => { const number = Number(value); return Number.isFinite(number) ? Math.max(0, number) : 0; };
const routineCatalog = [{ routineId: 'day2', visualGroup: 'lower' }];
__HELPER__
const active = createRoutineProgressRow({ routineId: 'day2', label: '<Rutina>', doneSeries: 4, totalSeries: 23 }, 2);
assert.equal(active.dataset.state, 'active');
assert.equal(active.dataset.routineGroup, 'lower');
assert.equal(active.children[0].children[0].textContent, '<Rutina>');
assert.equal(active.children[2].attributes['aria-valuenow'], '17');
assert.equal(active.children[2].attributes['aria-valuetext'], '4 de 23 series · En curso');
assert.equal(active.children[2].children[0].style.width, '17%');
assert.equal(createRoutineProgressRow({ routineId: 'day2', doneSeries: 0, totalSeries: 23 }).dataset.state, 'pending');
assert.equal(createRoutineProgressRow({ routineId: 'day2', doneSeries: 23, totalSeries: 23 }).dataset.state, 'complete');
assert.equal(createRoutineProgressRow({ routineId: 'day2', doneSeries: 2, totalSeries: 0 }).children[0].children[1].textContent, '2 series registradas');
console.log(JSON.stringify({ ok: true }));
""".replace('__HELPER__', helper)
        result = subprocess.run(['node', '-e', script], capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})
        styles = (ROOT / 'ui-system.css').read_text(encoding='utf-8')
        self.assertIn('body[data-ui-surface="home"] .hero', styles)
        self.assertIn('@media (prefers-reduced-motion: no-preference)', styles)
        self.assertIn('@media (prefers-reduced-motion: reduce)', styles)
        self.assertNotIn('infinite', styles)
        self.assertIn('.routine-progress-state', styles)
        self.assertIn('#profileEditor[data-profile-state="ready"] > summary::after', styles)

    def test_homepage_selects_active_session_or_next_routine_from_latest_activity(self):
        next_session = self.html.split('function renderNextSession', 1)[1].split('function renderProgress', 1)[0]
        self.assertIn('activeSession', next_session)
        self.assertIn('activeProgress', next_session)
        self.assertIn('sameLocalDay(Number(session.startedAt))', next_session)
        self.assertIn('recommendedRoutineForWeek(history, now, dashboard.routines)', next_session)
        self.assertIn('const snapshot = await window.TrainingProgressStore.getHomeSnapshot();', self.html)
        self.assertIn('recentSessions = snapshot.history;', self.html)
        self.assertIn('renderProgress(snapshot.dashboard, recommendationSessions);', self.html)

    def test_homepage_weekly_pill_animations_are_finite(self):
        self.assertIn('animation:weekTrainingMuscleGlow 2.8s ease-in-out 2', self.html)
        self.assertIn('animation:weekTrainingMusclePulse 2.8s ease-in-out 2', self.html)
        self.assertIn('animation:weekTrainingActiveDot 1.35s ease-in-out 2', self.html)
        self.assertNotIn('animation:weekTrainingMuscleGlow 2.8s ease-in-out infinite', self.html)
        self.assertNotIn('animation:weekTrainingMusclePulse 2.8s ease-in-out infinite', self.html)
        self.assertNotIn('animation:weekTrainingActiveDot 1.35s ease-in-out infinite', self.html)

    def test_homepage_weekly_recommendation_uses_rolling_muscle_volume_without_changing_weekly_pills(self):
        marker = "function localWeekBounds"
        self.assertIn(marker, self.html, "La rotación debe tener una regla de semana local que se pueda probar")
        start = self.html.index(marker)
        end = self.html.index("\n    function renderNextSession", start + len(marker))
        helper = self.html[start:end]
        script = fr"""
const assert = require('assert');
const profileData = JSON.parse(require('fs').readFileSync('index.html','utf8').match(/<script type="application\/json" id="routineMuscleProfileData">([\s\S]*?)<\/script>/)[1]);
const routineMuscleProfiles = profileData.routines, routineMuscleLabels = profileData.labels;
const MILLISECONDS_PER_DAY = 86400000, MUSCLE_VOLUME_LOOKBACK_MS = 7*MILLISECONDS_PER_DAY;
const MUSCLE_RECOVERY_CAUTION_MS = 48*60*60*1000, INDIRECT_SET_WEIGHT = 0.5;
{helper}
const routineCatalog = [
  {{routineId:'day1',trainingGroup:'upper',totalSeries:23}},
  {{routineId:'day2',trainingGroup:'lower',totalSeries:23}},
  {{routineId:'day3',trainingGroup:'upper',totalSeries:22}},
  {{routineId:'day4',trainingGroup:'lower',totalSeries:22}}
];
const tuesday = new Date(2026, 9, 13, 9, 0, 0);
const previousSaturday = new Date(2026, 9, 10, 18, 0, 0).getTime();
const oldHistory = [{{ sessionId:'old',routineId:'day1',startedAt:previousSaturday,completedSeries:20 }}];
assert.strictEqual(currentWeekTrainingSessions(oldHistory, tuesday).length, 0,
  'Tuesday with only a previous-week workout must have no weekly sessions');
assert.strictEqual(recommendedRoutineForWeek(oldHistory, tuesday).routine.routineId, 'day2',
  'a prior-week upper-body session still informs the rolling-volume recommendation');
const thisMonday = new Date(2026, 9, 12, 8, 0, 0).getTime();
const currentWeekHistory = [
  {{ sessionId:'old',routineId:'day1',startedAt:previousSaturday,completedSeries:20 }},
  {{ sessionId:'current',routineId:'day3',startedAt:thisMonday,completedSeries:1 }}
];
assert.deepStrictEqual(currentWeekTrainingSessions(currentWeekHistory, tuesday).map(session=>session.sessionId), ['current'],
  'only sessions within the current local week count');
assert.strictEqual(recommendedRoutineForWeek(currentWeekHistory, tuesday).routine.routineId, 'day4',
  'the four-day recommendation should alternate from the latest upper-body session');
console.log(JSON.stringify({{ok:true}}));
"""
        result = subprocess.run(["node", "-e", script], cwd=ROOT, check=False, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_recommendation_explains_its_estimates_and_non_clinical_limits(self):
        self.assertIn('<details class="recommendation-method">', self.html)
        self.assertIn('<summary>Ver explicación completa</summary>', self.html)
        self.assertIn('id="nextSessionReason" class="next-session-reason">Empieza la rotación con Día 1.', self.html)
        self.assertIn('id="nextSessionDetail" class="recommendation-method-detail"', self.html)
        self.assertIn('Cuenta 1 serie para el músculo principal y 0.5 para el secundario como estimación.', self.html)
        self.assertIn('En empate, usa el solapamiento de las últimas 48 horas solo como cautela suave.', self.html)
        self.assertIn('no diagnostica recuperación', self.html)
        self.assertIn('.recommendation-method summary:focus-visible', self.html)

    def test_muscle_volume_recommendation_counts_confirmed_direct_and_indirect_sets(self):
        helper = self.html[self.html.index("function localWeekBounds"):self.html.index("\n    function renderNextSession")]
        script = f"""
const assert=require('assert'), fs=require('fs');
const data=JSON.parse(fs.readFileSync('index.html','utf8').match(/<script type="application\\/json" id="routineMuscleProfileData">([\\s\\S]*?)<\\/script>/)[1]);
const routineMuscleProfiles=data.routines, routineMuscleLabels=data.labels;
const MILLISECONDS_PER_DAY=86400000, MUSCLE_VOLUME_LOOKBACK_MS=7*MILLISECONDS_PER_DAY, MUSCLE_RECOVERY_CAUTION_MS=48*60*60*1000, INDIRECT_SET_WEIGHT=0.5;
{helper}
const routineCatalog=[
  {{routineId:'day1',day:'Día 1',trainingGroup:'upper',totalSeries:23}},
  {{routineId:'day2',day:'Día 2',trainingGroup:'lower',totalSeries:23}},
  {{routineId:'day3',day:'Día 3',trainingGroup:'upper',totalSeries:22}},
  {{routineId:'day4',day:'Día 4',trainingGroup:'lower',totalSeries:22}}
];
function recordsFor(routineId) {{ return routineMuscleProfiles[routineId].flatMap(ex => Array.from({{length:ex.series}}, (_,n)=>({{exerciseId:ex.exerciseId,setKey:`e${{ex.exerciseId}}s${{n+1}}`}}))); }}
const now=new Date(2026,10,13,12);
const fullDay1={{sessionId:'full1',routineId:'day1',startedAt:new Date(2026,10,9,9).getTime(),completedSeries:23,totalSeries:23,status:'completed',completionKind:'complete',performance:recordsFor('day1')}};
const partialDay2={{sessionId:'partial2',routineId:'day2',startedAt:new Date(2026,10,10,9).getTime(),completedSeries:1,totalSeries:23,status:'completed',completionKind:'partial',performance:[{{exerciseId:'1',setKey:'e1s1'}}]}};
const measured=measuredMuscleVolumes([fullDay1,partialDay2],now).sevenDay;
assert.strictEqual(measured.reliable,true);
assert.strictEqual(measured.volume.lats,9.5);
assert.strictEqual(measured.volume.biceps,11.5);
assert.strictEqual(measured.volume.quads,1);
assert.strictEqual(measured.volume.glutes,0.5);
assert.strictEqual(measuredMuscleVolumes([fullDay1,partialDay2],now).recent.recordedSets,0,'exposure older than 48h is not treated as recent overlap');
const recommendation=recommendedRoutineForWeek([fullDay1,partialDay2],now);
assert.strictEqual(recommendation.routine.routineId,'day3','after a full upper-body day and one partial lower-body set, the complete upper-body B session best covers the remaining plan deficits');
assert.strictEqual(recommendation.summary,'Día 3 cubre mejor los grupos con menos series registradas.');
assert.match(recommendation.reason,/también recomendamos descansar/);
assert.strictEqual(recommendation.dataQuality,'measured');
assert.strictEqual(recommendation.recordedSets,24,'quality indicator reports only detailed, validated sets in the rolling window');
const incomplete=recommendedRoutineForWeek([{{...fullDay1,performance:undefined}}],now);
assert.strictEqual(incomplete.dataQuality,'fallback');
assert.strictEqual(incomplete.dataState,'legacy');
const empty=recommendedRoutineForWeek([],now);
assert.strictEqual(empty.dataQuality,'fallback');
assert.strictEqual(empty.dataState,'empty');
assert.strictEqual(empty.summary,'Inicia la rotación pendiente con Día 1.');
console.log(JSON.stringify({{measured:measured.volume,recommended:recommendation.routine.routineId}}));
"""
        result = subprocess.run(["node", "-e", script], cwd=ROOT, check=False, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["measured"]["biceps"], 11.5)
        self.assertEqual(data["recommended"], "day3")

    def test_muscle_volume_recommender_orders_history_once_for_both_windows(self):
        helper = re.search(r"function measuredMuscleVolumes\([\s\S]*?\n    }", self.html)
        self.assertIsNotNone(helper)
        self.assertEqual(helper.group(0).count(".sort("), 1)
        recommendation = re.search(r"function recommendedRoutineForWeek\([\s\S]*?\n    }", self.html)
        self.assertIsNotNone(recommendation)
        self.assertEqual(recommendation.group(0).count("measuredMuscleVolumes(detailedHistory, now)"), 1)

    def test_muscle_volume_reuses_exercise_profile_indexes_across_sessions(self):
        helper = re.search(r"function measuredMuscleVolumes\([\s\S]*?\n    }", self.html)
        self.assertIsNotNone(helper)
        rows_loop = helper.group(0).split("rows.forEach(session => {", maxsplit=1)[1]
        self.assertIn("exerciseProfilesByRoutine", helper.group(0))
        self.assertNotIn("const profileByExercise = new Map(", rows_loop)

    def test_recommendation_quality_indicator_explains_measured_fallback_and_session_states(self):
        helper = self.html[self.html.index("function recommendationQualityState"):self.html.index("\n    function renderNextSession")]
        script = f"""
const assert=require('assert');
{helper}
const measured=recommendationQualityState({{dataQuality:'measured',recordedSets:23}});
assert.strictEqual(measured.quality,'measured');
assert.match(measured.label,/23 series detalladas · últimos 7 días/);
assert.deepStrictEqual(recommendationQualityState({{dataQuality:'fallback',dataState:'empty'}}),{{quality:'empty',label:'Sin series recientes para comparar'}});
assert.deepStrictEqual(recommendationQualityState({{dataQuality:'fallback',dataState:'legacy'}}),{{quality:'legacy',label:'Sesiones recientes sin detalle por ejercicio'}});
assert.strictEqual(recommendationQualityState({{dataQuality:'fallback',dataState:'incomplete'}}).label,'Datos por ejercicio incompletos');
assert.strictEqual(recommendationQualityState({{planComplete:true}}).label,'Rotación completada');
assert.strictEqual(recommendationQualityState({{dataQuality:'measured',recordedSets:23}},true).label,'Sesión activa · avance guardado');
const recommendationQuality={{dataset:{{}},textContent:''}}, nextSessionReason={{textContent:''}}, nextSessionDetail={{textContent:''}};
updateRecommendationNotice({{quality:'error',label:'No se pudo leer tu historial local'}},'No se pudo leer el historial; se muestra el inicio de la rotación.','Tus datos permanecen; puedes reintentar.');
assert.strictEqual(recommendationQuality.dataset.quality,'error');
assert.strictEqual(nextSessionReason.textContent,'No se pudo leer el historial; se muestra el inicio de la rotación.');
assert.match(nextSessionDetail.textContent,/puedes reintentar/);
console.log(JSON.stringify({{ok:true}}));
"""
        result = subprocess.run(["node", "-e", script], cwd=ROOT, check=False, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_homepage_exposes_local_profile_and_backup_controls(self):
        for marker in (
            'id="profile"',
            'id="profileBirthDate"',
            'id="profileSex"',
            'id="profileHeightCm"',
            'id="profileGoal"',
            'id="profileUnits"',
            'name="reminderDay"',
            'id="remindersEnabled"',
            'id="routineDaySuggestion"',
            'id="routineReminder"',
            'El aviso solo aparece al abrir o volver a la portada',
            'commonTrainingDays(history)',
            'session.warmupCompleted === true && Number(session.completedSeries) > 0',
            '56 * MILLISECONDS_PER_DAY',
            'updateHomeMotivation(activeProfile?.displayName',
            'id="exportDataButton"',
            'id="importDataInput"',
            'id="sessionHistory"',
            'saveProfile',
            'getHomeSnapshot',
            'Descargar respaldo',
            'Importar respaldo',
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, self.html)

    def test_initial_profile_form_is_progressive_and_optional(self):
        quick_fields = self.html[
            self.html.index('<div class="profile-grid">', self.html.index('id="profileForm"')):
            self.html.index('<details class="profile-extra">', self.html.index('id="profileForm"'))
        ]
        self.assertIn('¿Cómo te llamamos?', quick_fields)
        self.assertIn('Sexo, solo para elegir la mascota', quick_fields)
        self.assertIn('id="profileSex"', quick_fields)
        self.assertNotIn('id="profileBirthDate"', quick_fields)
        self.assertNotIn('id="profileHeightCm"', quick_fields)
        self.assertIn('<summary>Personalizar más (opcional)</summary>', self.html)
        self.assertIn('id="profileEditorSummary"', self.html)
        self.assertIn('data-profile-state="optional"', self.html)
        self.assertIn("profileEditor.dataset.profileState = profileConfigured ? 'ready' : 'optional'", self.html)
        self.assertIn('profileConfigured ? \'Editar datos del perfil\' : \'Completar perfil\'', self.html)
        self.assertIn('Aún no hay datos que guardar.', self.html)
        self.assertIn('profileConfigured ? \'Guardar cambios\' : \'Guardar perfil\'', self.html)

    def test_first_run_keeps_home_primary_action_ahead_of_optional_profile(self):
        self.assertIn('id="nextSessionCta"', self.html)
        self.assertIn('<details id="profileEditor" class="profile-editor" data-profile-state="optional">', self.html)
        self.assertIn('Un par de datos opcionales para personalizar tu experiencia.', self.html)
        self.assertNotIn('routeToProfileWhenMissingData', self.html)
        self.assertNotIn("window.location.hash = 'profile'", self.html)

    def test_app_settings_are_outside_the_optional_profile_editor(self):
        profile_area = self.html.split('<section id="profile"', 1)[1].split('<section id="routines"', 1)[0]
        self.assertIn('</form>\n          </details>\n          <p id="profileStatus" class="profile-status" role="status" aria-live="polite"></p>\n          <div class="app-settings" aria-labelledby="appSettingsTitle">', profile_area)
        self.assertIn('<h2 id="profileTitle">Mi perfil y ajustes</h2>', profile_area)
        self.assertIn('<h3 id="appSettingsTitle">Ajustes de la app</h3>', profile_area)
        settings_area = profile_area.split('<div class="app-settings"', 1)[1].split('</div>\n          </div>', 1)[0]
        self.assertIn('id="displayModeLiteToggle" type="checkbox"', settings_area)
        self.assertIn('id="networkPreference"', settings_area)

    def test_local_backup_controls_have_a_separate_accessible_settings_panel(self):
        profile_area = self.html.split('<section id="profile"', 1)[1].split('<section id="routines"', 1)[0]
        editor_end = profile_area.index('</details>', profile_area.index('<details id="profileEditor"'))
        settings_start = profile_area.index('<div class="app-settings"')
        self.assertLess(editor_end, settings_start)
        settings_area = profile_area[settings_start:]
        self.assertIn('<fieldset class="routine-days backup-settings"><legend>Datos locales y respaldo</legend>', settings_area)
        self.assertIn('id="exportDataButton" class="button secondary" type="button">Descargar respaldo</button>', settings_area)
        self.assertIn('id="importDataButton" class="button secondary" type="button">Importar respaldo</button>', settings_area)
        self.assertIn('id="dataBackupStatus" class="profile-status data-backup-status" role="status" aria-live="polite"', settings_area)
        self.assertIn('<dialog id="dataActionDialog" class="data-action-dialog" aria-labelledby="dataActionTitle" aria-describedby="dataActionMessage">', self.html)
        self.assertIn('id="dataActionPreview" class="data-action-preview" role="group" aria-label="Contenido del respaldo" hidden', self.html)
        self.assertIn("window.TrainingProgressStore.previewImport(payload)", self.html)
        self.assertIn("dataActionDialog.setAttribute('aria-describedby', counts ? 'dataActionMessage dataActionPreview' : 'dataActionMessage')", self.html)
        self.assertIn('@media (prefers-reduced-motion:reduce) { .data-action-dialog[open] { animation:none; } }', self.html)
        self.assertIn("if (event.key !== 'Tab') return", self.html)
        self.assertIn('if (event.shiftKey && activeIndex <= 0)', self.html)
        self.assertIn('activeIndex === focusable.length - 1', self.html)
        self.assertIn("setDataBackupStatus('Instala Gymratik para descargar un respaldo local.', 'blocked')", self.html)
        self.assertIn("setDataBackupStatus('Respaldo descargado. Guárdalo fuera del dispositivo para recuperarlo después.', 'success')", self.html)
        self.assertIn("setDataBackupStatus('Preparando el respaldo local…', 'pending')", self.html)
        self.assertIn("setDataBackupStatus('Importación cancelada; tus datos locales siguen igual.', 'idle')", self.html)
        self.assertIn("El archivo no es JSON válido. No se importó nada y tus datos locales siguen igual.", self.html)
        self.assertIn("El respaldo supera los límites de tamaño o estructura. No se importó nada y tus datos locales siguen igual.", self.html)
        self.assertIn('.data-backup-status[data-state="error"]::before', self.html)
        import_handler = self.html.split("importDataInput.addEventListener('change'", 1)[1].split("resetAllButton.addEventListener('click'", 1)[0]
        reset_handler = self.html.split("resetAllButton.addEventListener('click'", 1)[1].split("window.addEventListener('training-progress-updated'", 1)[0]
        self.assertIn('await confirmDataAction({', import_handler)
        self.assertIn('await confirmDataAction({', reset_handler)
        self.assertNotIn('window.confirm', import_handler)
        self.assertNotIn('window.confirm', reset_handler)
        self.assertIn('importDataButton.addEventListener(\'click\', () => importDataInput.click())', self.html)

    def test_profile_save_confirms_in_place_without_reloading_the_page(self):
        self.assertIn('<details id="profileEditor" class="profile-editor" data-profile-state="optional">', self.html)
        self.assertIn('<summary id="profileEditorSummary">Completar perfil</summary>', self.html)
        save_handler = self.html.split("profileForm.addEventListener('submit'", 1)[1].split("profileSex.addEventListener", 1)[0]
        save_profile = save_handler.index('await window.TrainingProgressStore.saveProfile')
        render_profile = save_handler.index('renderProfile(result.profile)')
        success_message = save_handler.index('Perfil guardado en este dispositivo.')
        close_editor = save_handler.index('profileEditor.open = false')
        self.assertLess(save_profile, close_editor)
        self.assertLess(render_profile, success_message)
        self.assertLess(success_message, close_editor)
        self.assertNotIn('reloadPageOnce()', save_handler)
        self.assertIn("profileStatus.scrollIntoView({ block: 'center', behavior: 'instant' })", save_handler)
        self.assertIn("profileStatus.dataset.state = 'error'", save_handler)
        self.assertIn("profileStatus.dataset.state = 'dirty'", self.html)
        self.assertIn('</form>\n          </details>\n          <p id="profileStatus" class="profile-status" role="status" aria-live="polite"></p>', self.html)

    def test_service_worker_page_reloads_are_debounced_and_generic_descriptions_are_omitted(self):
        client = (ROOT / "page-update-client.js").read_text(encoding="utf-8")
        self.assertIn("let reloadRequested = false", client)
        self.assertIn("if (reloadRequested) return", client)
        for phrase in (
            'La portada te acompaña sin pedirte que prepares nada antes de salir.',
            'Lo que llevas registrado en este dispositivo, actualizado al abrir la portada.',
            'Consulta el avance de cada rutina. El progreso permanece en este dispositivo.',
            'Elige una sesión para ver ejercicios, descansos, técnica y controles de registro.',
        ):
            with self.subTest(phrase=phrase):
                self.assertNotIn(phrase, self.html)

    def test_homepage_derives_effort_mascot_from_profile_sex(self):
        for asset in ("data/profile/mouse-female-effort.webp", "data/profile/mouse-male-effort.webp"):
            with self.subTest(asset=asset):
                self.assertTrue((ROOT / asset).is_file())
                image = (ROOT / asset).read_bytes()
                self.assertEqual(image[:4], b"RIFF")
                self.assertEqual(image[8:12], b"WEBP")
        self.assertIn("female: { src: './data/profile/mouse-female-effort.webp'", self.html)
        self.assertIn("male: { src: './data/profile/mouse-male-effort.webp'", self.html)
        self.assertIn("return profileAvatars[sex] || profileAvatars.neutral;", self.html)
        self.assertIn("profileSex.addEventListener('change', () => renderProfileAvatar(profileSex.value));", self.html)
        self.assertIn("alt: 'Ratona haciendo press con mancuerna, con expresión de esfuerzo'", self.html)
        self.assertIn("alt: 'Ratón haciendo press con mancuerna, con expresión de esfuerzo'", self.html)

    def test_homepage_places_recorded_statistics_below_start(self):
        hero_end = self.html.index('</section>', self.html.index('<section class="hero"'))
        stats_start = self.html.index('<section id="progress" class="recorded-summary"')
        self.assertGreater(stats_start, hero_end)
        self.assertIn('Estadísticas registradas', self.html)
        self.assertIn('series de hoy', self.html)
        self.assertIn('sesiones completas', self.html)

    def test_homepage_exposes_explicit_reset_at_bottom(self):
        self.assertIn('id="resetAllButton"', self.html)
        self.assertIn('Reiniciar registros', self.html)
        self.assertIn('Se borrarán sesiones, series, actividad y snapshots archivados', self.html)

    def test_homepage_normalizes_partial_dashboard_data(self):
        self.assertIn('function normalizeDashboard', self.html)
        self.assertIn('fallbackRoutineProgress', self.html)
        self.assertIn('Array.isArray(source.routines)', self.html)
        self.assertIn('String(dashboard.todaySeries)', self.html)
        self.assertIn("source.temporal?.sameMinute === true", self.html)

    def test_homepage_cta_continues_a_session_started_today_even_before_first_set(self):
        script = r"""
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const html = fs.readFileSync(process.argv[1], 'utf8');
const match = html.match(/function renderNextSession\(dashboard, history = recentSessions, now = new Date\(\)\) \{[\s\S]*?(?=\n    function renderProgress)/);
assert.ok(match, 'homepage session CTA renderer must exist');
const weeklyRotation = html.match(/function localWeekBounds\([\s\S]*?(?=\n    function renderNextSession)/);
assert.ok(weeklyRotation, 'weekly session filter and recommendation must exist');
const nodes = Object.fromEntries(['pageTitle','nextSessionCta','nextSessionLink','nextSessionImage','nextSessionKicker','nextSessionTitle','nextSessionSummary','nextSessionMeta','nextSessionReason','nextSessionDetail','recommendationQuality'].map(id => [id, { textContent: '', href: '', src: '', alt: '', dataset: {} }]));
const context = {
  Date,
  Intl,
  MILLISECONDS_PER_DAY: 86400000,
  MUSCLE_VOLUME_LOOKBACK_MS: 7*86400000,
  MUSCLE_RECOVERY_CAUTION_MS: 48*60*60*1000,
  INDIRECT_SET_WEIGHT: 0.5,
  routineMuscleProfiles: JSON.parse(html.match(/<script type="application\/json" id="routineMuscleProfileData">([\s\S]*?)<\/script>/)[1]).routines,
  routineMuscleLabels: JSON.parse(html.match(/<script type="application\/json" id="routineMuscleProfileData">([\s\S]*?)<\/script>/)[1]).labels,
  document: { createElement: () => ({ style: { setProperty() {} }, setAttribute() {}, append() {} }) },
  nextSessionCard: { dataset: {} },
  recentSessions: [],
  weekTrainingCount: { textContent: '' },
  weekTrainingPills: { replaceChildren() {}, append() {} },
  routineCatalog: [
    { routineId: 'day1', day: 'Día 1', title: 'Tirón', summary: '', trainingGroup: 'upper', totalExercises: 6, totalSeries: 20, image: 'day1.webp', href: 'day1.html' },
    { routineId: 'day2', day: 'Día 2', title: 'Pierna', summary: '', trainingGroup: 'lower', totalExercises: 6, totalSeries: 20, image: 'day2.webp', href: 'day2.html' },
    { routineId: 'day3', day: 'Día 3', title: 'Empuje', summary: '', trainingGroup: 'upper', totalExercises: 7, totalSeries: 22, image: 'day3.webp', href: 'day3.html' },
    { routineId: 'day4', day: 'Día 4', title: 'Pierna posterior y core', summary: '', trainingGroup: 'lower', totalExercises: 7, totalSeries: 22, image: 'day4.webp', href: 'day4.html' }
  ],
  ...nodes
};
vm.createContext(context);
vm.runInContext(`${weeklyRotation[0]}\n${match[0]}`, context);
const routines = context.routineCatalog.map(item => ({ routineId: item.routineId, doneSeries: 0, updatedAt: 0, sessionStartedAt: 0, sessionEndedAt: 0 }));
routines[2].sessionStartedAt = Date.now();
context.renderNextSession({ routines, todaySeries: 0 }, []);
assert.strictEqual(context.nextSessionCta.textContent, 'Continuar Día 3');
assert.strictEqual(context.nextSessionCta.href, 'day3.html');
assert.strictEqual(context.pageTitle.textContent, 'Retoma tu sesión.');
assert.match(context.nextSessionReason.textContent, /Tu sesión de hoy está guardada/);
assert.match(context.nextSessionDetail.textContent, /tienes una sesión activa/);
assert.strictEqual(context.recommendationQuality.dataset.quality, 'active');
assert.strictEqual(context.recommendationQuality.textContent, 'Sesión activa · avance guardado');
console.log(JSON.stringify({ ok: true }));
"""
        result = subprocess.run(["node", "-e", script, str(INDEX)], cwd=ROOT, check=False, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_homepage_copy_matches_start_cta_when_selecting_next_routine(self):
        script = r"""
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const html = fs.readFileSync(process.argv[1], 'utf8');
const match = html.match(/function renderNextSession\(dashboard, history = recentSessions, now = new Date\(\)\) \{[\s\S]*?(?=\n    function renderProgress)/);
assert.ok(match, 'homepage session CTA renderer must exist');
const weeklyRotation = html.match(/function localWeekBounds\([\s\S]*?(?=\n    function renderNextSession)/);
assert.ok(weeklyRotation, 'weekly session filter and recommendation must exist');
const nodes = Object.fromEntries(['pageTitle','nextSessionCta','nextSessionLink','nextSessionImage','nextSessionKicker','nextSessionTitle','nextSessionSummary','nextSessionMeta','nextSessionReason','nextSessionDetail','recommendationQuality'].map(id => [id, { textContent: '', href: '', src: '', alt: '', dataset: {} }]));
const context = {
  Date,
  Intl,
  MILLISECONDS_PER_DAY: 86400000,
  MUSCLE_VOLUME_LOOKBACK_MS: 7*86400000,
  MUSCLE_RECOVERY_CAUTION_MS: 48*60*60*1000,
  INDIRECT_SET_WEIGHT: 0.5,
  routineMuscleProfiles: JSON.parse(html.match(/<script type="application\/json" id="routineMuscleProfileData">([\s\S]*?)<\/script>/)[1]).routines,
  routineMuscleLabels: JSON.parse(html.match(/<script type="application\/json" id="routineMuscleProfileData">([\s\S]*?)<\/script>/)[1]).labels,
  document: { createElement: () => ({ style: { setProperty() {} }, setAttribute() {}, append() {} }) },
  nextSessionCard: { dataset: {} },
  recentSessions: [],
  weekTrainingCount: { textContent: '' },
  weekTrainingPills: { replaceChildren() {}, append() {} },
  routineCatalog: [
    { routineId: 'day1', day: 'Día 1', title: 'Tirón', summary: '', trainingGroup: 'upper', totalExercises: 6, totalSeries: 20, image: 'day1.webp', href: 'day1.html' },
    { routineId: 'day2', day: 'Día 2', title: 'Pierna', summary: '', trainingGroup: 'lower', totalExercises: 6, totalSeries: 20, image: 'day2.webp', href: 'day2.html' },
    { routineId: 'day3', day: 'Día 3', title: 'Empuje', summary: '', trainingGroup: 'upper', totalExercises: 7, totalSeries: 22, image: 'day3.webp', href: 'day3.html' },
    { routineId: 'day4', day: 'Día 4', title: 'Pierna posterior y core', summary: '', trainingGroup: 'lower', totalExercises: 7, totalSeries: 22, image: 'day4.webp', href: 'day4.html' }
  ],
  ...nodes
};
vm.createContext(context);
vm.runInContext(`${weeklyRotation[0]}\n${match[0]}`, context);
const routines = context.routineCatalog.map(item => ({ routineId: item.routineId, doneSeries: 0, updatedAt: 0, sessionStartedAt: 0, sessionEndedAt: 0 }));
routines[1] = { ...routines[1], doneSeries: 12, updatedAt: Date.now() - 60000, sessionStartedAt: Date.now() - 60000, sessionEndedAt: Date.now() - 30000 };
context.renderNextSession({ routines, todaySeries: 0 }, []);
assert.strictEqual(context.nextSessionCta.textContent, 'Empezar Día 3');
assert.strictEqual(context.pageTitle.textContent, 'Tu siguiente sesión es Día 3.');
assert.match(context.nextSessionReason.textContent, /Día 3 alterna al tren inferior del último día registrado/);
assert.match(context.nextSessionDetail.textContent, /alterna el último entrenamiento registrado, Día 2 de tren inferior, con tren superior/);
assert.strictEqual(context.recommendationQuality.dataset.quality, 'legacy');
assert.strictEqual(context.recommendationQuality.textContent, 'Sesiones recientes sin detalle por ejercicio');
const thisMonday = new Date();
thisMonday.setHours(0, 0, 0, 0);
thisMonday.setDate(thisMonday.getDate() - ((thisMonday.getDay() + 6) % 7));
const lastSaturday = new Date(thisMonday);
lastSaturday.setDate(lastSaturday.getDate() - 2);
const recommendationNow = new Date(thisMonday.getTime() + 24*60*60*1000);
context.renderNextSession({ routines: context.routineCatalog.map(item => ({ routineId: item.routineId, doneSeries: 0, updatedAt: 0, sessionStartedAt: 0, sessionEndedAt: 0 })), todaySeries: 0 }, [
  { routineId: 'day1', startedAt: lastSaturday.getTime(), completedSeries: 20, totalSeries: 20 }
], recommendationNow);
assert.strictEqual(context.nextSessionCta.textContent, 'Empezar Día 2', 'the rolling window may recommend a different base day while weekly attendance resets');
assert.strictEqual(context.nextSessionCta.href, 'day2.html');
assert.match(context.nextSessionReason.textContent, /Día 2 alterna al tren superior del último día registrado/);
assert.match(context.nextSessionDetail.textContent, /alterna el último entrenamiento registrado, Día 1 de tren superior, con tren inferior/);
const optionalDayCompleted = new Date();
optionalDayCompleted.setHours(0, 0, 0, 0);
context.renderNextSession({ routines: context.routineCatalog.map(item => ({ routineId: item.routineId, doneSeries: 0, updatedAt: 0, sessionStartedAt: 0, sessionEndedAt: 0 })), todaySeries: 0 }, [
  { routineId: 'day2', startedAt: optionalDayCompleted.getTime(), completedSeries: 23, totalSeries: 23 },
  { routineId: 'day4', startedAt: optionalDayCompleted.getTime() + 1000, completedSeries: 22, totalSeries: 22 }
]);
assert.strictEqual(context.nextSessionCta.textContent, 'Empezar Día 1', 'a logged optional lower-body day participates in the four-routine rotation');
console.log(JSON.stringify({ ok: true }));
"""
        result = subprocess.run(["node", "-e", script, str(INDEX)], cwd=ROOT, check=False, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_homepage_ignores_future_sessions_in_day_indicators(self):
        script = r"""
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const html = fs.readFileSync(process.argv[1], 'utf8');
const dayHelpers = html.match(/function commonTrainingDays\([\s\S]*?(?=\n    function localWeekBounds)/);
const todayHelper = html.match(/function renderTodayProgress\([\s\S]*?(?=\n    function recommendedRoutineForWeek)/);
assert.ok(dayHelpers && todayHelper, 'day indicators must expose testable helpers');
const fixedNow = new Date(2026, 10, 13, 12).getTime();
const RealDate = Date;
class FixedDate extends RealDate { constructor(...args) { super(...(args.length ? args : [fixedNow])); } static now() { return fixedNow; } }
const trackSpan = { style: { setProperty() {} } };
const context = {
  Date: FixedDate,
  MILLISECONDS_PER_DAY: 86400000,
  localStorage: { getItem: () => null },
  activeProfile: { remindersEnabled: true, reminderDays: [new FixedDate().getDay()] },
  recentSessions: [],
  routineReminder: { hidden: true },
  routineReminderText: { textContent: '' },
  todayProgressCard: { hidden: true },
  todayProgressValue: { textContent: '' },
  todayProgressTrack: { hidden: true, setAttribute() {}, querySelector: () => trackSpan },
  todayProgressDetail: { textContent: '' },
  boundedNumber: (value, fallback) => Number.isFinite(Number(value)) ? Number(value) : fallback,
  routineCatalog: [{ routineId: 'day1', day: 'Día 1' }],
};
vm.createContext(context);
vm.runInContext(`${dayHelpers[0]}\n${todayHelper[0]}`, context);
const future = { startedAt: fixedNow + 60*60*1000, warmupCompleted: true, completedSeries: 1, totalSeries: 20, status: 'active', routineId: 'day1' };
assert.deepStrictEqual(Array.from(context.commonTrainingDays([future])), [], 'future sessions must not suggest a training day');
context.recentSessions = [future];
context.updateRoutineReminder();
assert.strictEqual(context.routineReminder.hidden, false, 'a future session must not dismiss today reminder');
context.renderTodayProgress({ todaySeries: 0 }, new FixedDate());
assert.strictEqual(context.todayProgressCard.hidden, true, 'a future session must not appear as active today progress');
const valid = { ...future, startedAt: fixedNow - 60*60*1000 };
assert.strictEqual(context.commonTrainingDays([valid]).length, 1);
context.recentSessions = [valid];
context.updateRoutineReminder();
assert.strictEqual(context.routineReminder.hidden, true, 'a valid session today still dismisses the reminder');
context.renderTodayProgress({ todaySeries: 0 }, new FixedDate());
assert.strictEqual(context.todayProgressCard.hidden, false);
assert.strictEqual(context.todayProgressValue.textContent, '1/20 series');
console.log(JSON.stringify({ ok: true }));
"""
        result = subprocess.run(["node", "-e", script, str(INDEX)], cwd=ROOT, check=False, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_homepage_weekly_pills_and_recommendation_use_local_completed_training(self):
        script = r"""
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const html = fs.readFileSync(process.argv[1], 'utf8');
const helpers = html.match(/function localWeekBounds\([\s\S]*?(?=\n    function renderNextSession)/);
assert.ok(helpers, 'weekly summary and recommendation helpers must exist');
const pills = [];
const context = {
  Date, Intl,
  MILLISECONDS_PER_DAY: 86400000,
  MUSCLE_VOLUME_LOOKBACK_MS: 7*86400000,
  MUSCLE_RECOVERY_CAUTION_MS: 48*60*60*1000,
  INDIRECT_SET_WEIGHT: 0.5,
  routineMuscleProfiles: JSON.parse(html.match(/<script type="application\/json" id="routineMuscleProfileData">([\s\S]*?)<\/script>/)[1]).routines,
  routineMuscleLabels: JSON.parse(html.match(/<script type="application\/json" id="routineMuscleProfileData">([\s\S]*?)<\/script>/)[1]).labels,
  document: { createElement: tag => ({ tag, children:[], style:{setProperty(){}}, attributes:{}, setAttribute(name,value){ this.attributes[name] = value; }, append(...nodes){ this.children.push(...nodes); }, textContent:'', className:'', title:'' }) },
  weekTrainingCount: { textContent:'' },
  weekTrainingPills: { replaceChildren(){ pills.length=0; }, append(node){ pills.push(node); } },
  routineCatalog: [
    {routineId:'day1',day:'Día 1',title:'Tren superior A',trainingGroup:'upper',weekFocus:'Espalda y bíceps',totalSeries:23,image:'./assets/branding/routine-covers/day1.webp'},
    {routineId:'day2',day:'Día 2',title:'Tren inferior A',trainingGroup:'lower',weekFocus:'Pierna y glúteo',totalSeries:23,image:'./assets/branding/routine-covers/day2.webp'},
    {routineId:'day3',day:'Día 3',title:'Tren superior B',trainingGroup:'upper',weekFocus:'Pecho y hombros',totalSeries:22,image:'./assets/branding/routine-covers/day3.webp'},
    {routineId:'day4',day:'Día 4',title:'Pierna posterior y core',trainingGroup:'lower',weekFocus:'Posterior y core',totalSeries:22,image:'./assets/branding/routine-covers/day4.webp'}
  ]
};
vm.createContext(context); vm.runInContext(helpers[0], context);
const now = new Date(2026,10,13,12), monday = new Date(2026,10,9,9);
const sessions = [
  {sessionId:'s1',routineId:'day1',startedAt:monday.getTime(),completedSeries:23,totalSeries:23,status:'completed',completionKind:'complete'},
  {sessionId:'s1',routineId:'day1',startedAt:monday.getTime(),completedSeries:23,totalSeries:23,status:'completed',completionKind:'complete'},
  {sessionId:'s2',routineId:'day2',startedAt:new Date(2026,10,11,9).getTime(),completedSeries:8,totalSeries:23,status:'completed',completionKind:'partial'},
  {sessionId:'s3',routineId:'day3',startedAt:new Date(2026,10,12,9).getTime(),completedSeries:1,totalSeries:22,status:'active'},
  {sessionId:'old',routineId:'day4',startedAt:new Date(2026,10,8,9).getTime(),completedSeries:22,totalSeries:22,status:'completed'},
  {sessionId:'future',routineId:'day2',startedAt:new Date(2026,10,15,9).getTime(),completedSeries:23,totalSeries:23,status:'completed'},
  {sessionId:'empty',routineId:'day4',startedAt:new Date(2026,10,12,10).getTime(),completedSeries:0,totalSeries:22,status:'completed'}
];
const week = context.currentWeekTrainingSessions(sessions, now);
assert.deepStrictEqual(Array.from(week, item => item.sessionId), ['s1','s2','s3']);
assert.strictEqual(context.recommendedRoutineForWeek([...sessions.slice(0,1), sessions[5]], now).routine.routineId, 'day2',
  'a future session in the current local week must not affect the recommendation');
context.renderWeeklyTrainingSummary(sessions, now);
assert.strictEqual(context.weekTrainingCount.textContent, '3 entrenamientos');
assert.strictEqual(pills.length, 3);
assert.match(pills[1].className, /week-training-pill--lower/);
assert.match(pills[1].className, /week-training-pill--partial/);
assert.strictEqual(pills[1].children[0].children[0].src, './assets/branding/routine-covers/day2.webp');
assert.strictEqual(pills[1].children[0].attributes['aria-hidden'], 'true');
assert.strictEqual(pills[1].children[1].children[2].textContent, 'Pierna y glúteo');
assert.strictEqual(pills[1].children[1].children[3].textContent, '8/23 series · Parcial');
assert.strictEqual(pills[0].children[0].children[0].src, './assets/branding/routine-covers/day1.webp');
assert.match(pills[1].title, /Parcial/);
assert.match(pills[2].className, /week-training-pill--active/);
assert.strictEqual(context.recommendedRoutineForWeek([sessions[0]], now).routine.routineId, 'day2');
assert.match(context.recommendedRoutineForWeek([sessions[0]], now).reason, /Faltan registros detallados por ejercicio/);
assert.match(context.recommendedRoutineForWeek([sessions[0]], now).reason, /también recomendamos descansar/);
assert.strictEqual(context.recommendedRoutineForWeek(sessions.slice(0,4), now).routine.routineId, 'day4', 'the fourth routine participates after the latest upper-body session');
const basesThenLower = [
  {sessionId:'b1',routineId:'day1',startedAt:new Date(2026,10,9,9).getTime(),completedSeries:23,totalSeries:23,status:'completed'},
  {sessionId:'b2',routineId:'day2',startedAt:new Date(2026,10,10,9).getTime(),completedSeries:23,totalSeries:23,status:'completed'},
  {sessionId:'b3',routineId:'day3',startedAt:new Date(2026,10,11,9).getTime(),completedSeries:22,totalSeries:22,status:'completed'},
  {sessionId:'b4',routineId:'day2',startedAt:new Date(2026,10,12,9).getTime(),completedSeries:23,totalSeries:23,status:'completed'}
];
const optionalAfterLower = context.recommendedRoutineForWeek(basesThenLower, now);
assert.strictEqual(optionalAfterLower.routine.routineId, 'day4');
assert.match(optionalAfterLower.reason, /Día 4/);
assert.match(optionalAfterLower.reason, /rotación pendiente/);
const performanceFor = routineId => context.routineMuscleProfiles[routineId].flatMap(exercise =>
  Array.from({length:exercise.series}, (_, index) => ({exerciseId:exercise.exerciseId, setKey:`e${exercise.exerciseId}s${index + 1}`})));
const oneValidSet = routineId => performanceFor(routineId).slice(0, 1);
const windowSessions = [
  {sessionId:'recent-volume',routineId:'day1',startedAt:now.getTime()-24*60*60*1000,completedSeries:1,performance:oneValidSet('day1')},
  {sessionId:'recent-volume',routineId:'day1',startedAt:now.getTime()-24*60*60*1000,completedSeries:1,performance:oneValidSet('day1')},
  {sessionId:'weekly-volume',routineId:'day2',startedAt:now.getTime()-3*24*60*60*1000,completedSeries:1,performance:oneValidSet('day2')},
  {sessionId:'outside-volume',routineId:'day3',startedAt:now.getTime()-8*24*60*60*1000,completedSeries:1,performance:oneValidSet('day3')},
  {sessionId:'future-volume',routineId:'day4',startedAt:now.getTime()+1000,completedSeries:1,performance:oneValidSet('day4')}
];
const measuredVolumes = context.measuredMuscleVolumes(windowSessions, now);
assert.strictEqual(measuredVolumes.sevenDay.recordedSets, 2, 'the weekly window includes the recent and three-day sessions once each');
assert.strictEqual(measuredVolumes.recent.recordedSets, 1, 'the 48-hour window includes only the recent session');
assert.strictEqual(measuredVolumes.sevenDay.reliable, true);
assert.strictEqual(measuredVolumes.recent.reliable, true);
const day1Complete = {sessionId:'e1',routineId:'day1',startedAt:new Date(2026,10,9,9).getTime(),completedSeries:23,totalSeries:23,status:'completed',completionKind:'complete',performance:performanceFor('day1')};
const day3Complete = {sessionId:'e3',routineId:'day3',startedAt:new Date(2026,10,10,9).getTime(),completedSeries:22,totalSeries:22,status:'completed',completionKind:'complete',performance:performanceFor('day3')};
const day2PartialPerformance = performanceFor('day2').slice(0,10);
const day2Partial = {sessionId:'e2',routineId:'day2',startedAt:new Date(2026,10,12,9).getTime(),completedSeries:day2PartialPerformance.length,totalSeries:23,status:'completed',completionKind:'partial',performance:day2PartialPerformance};
const optionalByDeficit = context.recommendedRoutineForWeek([day1Complete,day3Complete,day2Partial], now);
assert.strictEqual(optionalByDeficit.routine.routineId, 'day4', 'the fourth day is compared with all unfinished routines');
assert.match(optionalByDeficit.reason, /Día 4.*mejor cubre/);
const full = [
  {sessionId:'f1',routineId:'day1',startedAt:new Date(2026,10,9,9).getTime(),completedSeries:23,totalSeries:23,status:'completed'},
  {sessionId:'f2',routineId:'day2',startedAt:new Date(2026,10,10,9).getTime(),completedSeries:23,totalSeries:23,status:'completed'},
  {sessionId:'f3',routineId:'day3',startedAt:new Date(2026,10,11,9).getTime(),completedSeries:22,totalSeries:22,status:'completed'},
  {sessionId:'f4',routineId:'day4',startedAt:new Date(2026,10,12,9).getTime(),completedSeries:22,totalSeries:22,status:'completed'}
];
const completeWeek = context.recommendedRoutineForWeek(full, now);
assert.strictEqual(completeWeek.planComplete, true);
assert.strictEqual(completeWeek.summary, 'Ciclo completo. Prioriza recuperación; Día 1 inicia el siguiente.');
assert.match(completeWeek.reason, /Te recomendamos recuperación/);
assert.match(completeWeek.reason, /completaste los cuatro días de la rotación/);
assert.match(completeWeek.reason, /empezar con Día 1/);
const first = context.recommendedRoutineForWeek([], now);
assert.match(first.reason, /Te recomendamos Día 1/);
assert.match(first.reason, /Faltan registros detallados por ejercicio/);
console.log(JSON.stringify({ok:true,weekSessions:week.length,recommendations:['day2','day4','rest']}));
"""
        result = subprocess.run(["node", "-e", script, str(INDEX)], cwd=ROOT, check=False, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True, "weekSessions": 3, "recommendations": ["day2", "day4", "rest"]})

    def test_homepage_discloses_local_data_location_and_formats(self):
        self.assertIn('id="localDataBackupNotice"', self.html)
        self.assertIn('<strong>El respaldo es manual</strong>', self.html)
        self.assertIn('No se crea ni se sincroniza automáticamente.', self.html)
        self.assertIn('<details id="backupStorageDetails" class="backup-storage-details">', self.html)
        self.assertIn('<summary>Ver qué se guarda y cómo funciona</summary>', self.html)
        self.assertIn('este origen y perfil del navegador', self.html)
        schema_version = re.search(r"const DB_VERSION = (\d+);", (ROOT / "progress-store.js").read_text(encoding="utf-8"))
        self.assertIsNotNone(schema_version)
        self.assertIn(f'IndexedDB «entrenamiento-progress» v{schema_version.group(1)}', self.html)
        self.assertIn('La caché solo contiene recursos de la app', self.html)
        self.assertIn('localStorage no guarda el progreso nuevo', self.html)
        self.assertIn('puedes importar respaldos compatibles de esquema 3', self.html)
        self.assertIn('Importar requiere confirmación y reemplaza los datos locales actuales.', self.html)
        self.assertIn('al cambiar el día, su avance permanece en el historial como no reanudable', self.html)
        self.assertIn('JSON «gymratik-backup», esquema 4', self.html)

    def test_homepage_reloads_after_service_worker_controller_change(self):
        client = (ROOT / "page-update-client.js").read_text(encoding="utf-8")
        self.assertIn('src="./page-update-client.js"', self.html)
        self.assertNotIn('src="./page-update-client.js" defer', self.html)
        self.assertIn("addEventListener('controllerchange'", client)
        self.assertIn('window.location.reload()', client)

    def test_database_upgrade_from_another_tab_offers_safe_reload_on_every_surface(self):
        client = (ROOT / "page-update-client.js").read_text(encoding="utf-8")
        shared_styles = (ROOT / "ui-system.css").read_text(encoding="utf-8")
        store = (ROOT / "progress-store.js").read_text(encoding="utf-8")
        self.assertIn("addEventListener('training-database-versionchange', offerDatabaseUpgrade)", client)
        self.assertIn("tus datos guardados siguen intactos", client)
        self.assertIn("Recargar ahora", client)
        self.assertIn("Cierra la otra pestaña y vuelve a intentarlo", self.html)
        self.assertIn("training-database-versionchange", store)
        self.assertIn("DatabaseUpgradeRequiredError", store)
        self.assertIn(".database-upgrade-notice", shared_styles)
        self.assertIn(".database-upgrade-action:focus-visible", shared_styles)
        self.assertIn('href="./ui-system.css"', (ROOT / "records.html").read_text(encoding="utf-8"))
        self.assertIn("Cierra la otra pestaña y vuelve a intentarlo", self.html)
        self.assertIn("Cierra la otra pestaña y vuelve a intentarlo", (ROOT / "records.js").read_text(encoding="utf-8"))
        for page in CANONICAL.glob("Rutina_Dia_*_V1.html"):
            with self.subTest(page=page.name):
                self.assertIn("ui-system.css", page.read_text(encoding="utf-8"))

    def test_completed_service_worker_update_reloads_once_and_marks_startup_check(self):
        client = ROOT / "page-update-client.js"
        script = r"""
const fs=require('fs');const vm=require('vm');const handlers={};const values=new Map();let reloads=0;
const storage={setItem:(key,value)=>values.set(key,String(value)),getItem:key=>values.get(key)||null,removeItem:key=>values.delete(key)};
const worker={controller:{postMessage(){}},addEventListener:(type,handler)=>(handlers[type]??=[]).push(handler)};
const context={navigator:{serviceWorker:worker},sessionStorage:storage,Date:{now:()=>12345},console:{error(){}},document:{querySelector:()=>null},window:{__gymratikPageUpdateClient:false,sessionStorage:storage,location:{reload:()=>reloads++},clearTimeout(){},setTimeout(){return 1},addEventListener(){},dispatchEvent(){}}};
vm.runInNewContext(fs.readFileSync(process.argv[1],'utf8'),context);
handlers.message[0]({data:{type:'APP_UPDATED'}});handlers.controllerchange[0]();
console.log(JSON.stringify({reloads,activationPending:values.get('gymratik-update-activation-pending-v1')}));
"""
        result = subprocess.run(["node", "-e", script, str(client)], cwd=ROOT, check=False, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"reloads": 1, "activationPending": "12345"})

    def test_all_top_level_screens_share_service_worker_update_reload(self):
        client = (ROOT / "page-update-client.js").read_text(encoding="utf-8")
        self.assertIn("addEventListener('controllerchange'", client)
        for page in (ROOT / "records.html", *CANONICAL.glob("Rutina_Dia_*_V1.html")):
            with self.subTest(page=page.name):
                self.assertIn("page-update-client.js", page.read_text(encoding="utf-8"))

    def test_homepage_is_offline_first_without_manual_preparation_prompt(self):
        self.assertNotIn('Prepáralo antes de salir', self.html)
        self.assertNotIn('Preparar sesiones', self.html)
        self.assertNotIn('cacheButton', self.html)
        self.assertNotIn('prepareOffline', self.html)

    def test_homepage_exposes_liquid_glass_accessibility_redesign(self):
        self.assertIn('data-redesign="liquid-glass-wcag-v13"', self.html)
        self.assertIn('backdrop-filter:blur(18px) saturate(145%)', self.html)
        self.assertIn('#ffd166', self.html)
        self.assertIn('@media (prefers-reduced-motion:reduce)', self.html)

    def test_canonical_routines_use_distinct_progress_storage_keys(self):
        keys = []
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            marker = "const storageKey = '"
            start = source.index(marker) + len(marker)
            keys.append(source[start:source.index("'", start)])
        self.assertEqual(len(keys), 4)
        self.assertEqual(len(set(keys)), 4)
        self.assertIn("day1", keys[0])
        self.assertIn("day2", keys[1])
        self.assertIn("day3", keys[2])
        self.assertIn("day4", keys[3])

    def test_canonical_routines_publish_progress_to_shared_store(self):
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            self.assertIn('src="../../../progress-store.js"', source)
            self.assertIn('src="../../../install-gate.js"', source)
            self.assertIn('TrainingProgressStore?.capture', source)
            self.assertIn("if (!window.GymratikInstallGate?.isInstalled()) return;", source)
            self.assertIn("window.TrainingProgressStore.getRoutineState(routineId)", source)
            self.assertNotIn("localStorage.getItem(storageKey)", source)
            self.assertNotIn("localStorage.setItem(storageKey", source)
            self.assertIn("if (window.GymratikInstallGate?.isInstalled() && window.TrainingProgressStore?.getHistory)", source)

    def test_routine_performance_uses_clear_sliders_and_preserves_pound_reference(self):
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            with self.subTest(routine=path.name):
                self.assertIn("repsInput.type = 'range'", source)
                self.assertIn("loadInput.type = 'range'", source)
                self.assertIn("Repeticiones realizadas", source)
                self.assertIn("value === 'kg' ? 'Kilogramos' : 'Libras'", source)
                self.assertIn("loadKg", source)
                self.assertIn("'repeticiones'", source)
                self.assertNotIn(" rep.", source)
                self.assertNotIn("reps de esta serie", source.lower())
                self.assertNotIn("performanceReps'; repsInput.type = 'number'", source)
                self.assertNotIn("performanceLoad'; loadInput.type = 'number'", source)

    def test_homepage_animates_motivation_and_entrance_with_reduced_motion_support(self):
        for marker in (
            "@keyframes homeArrive",
            "@keyframes motivationArrive",
            "@keyframes motivationRefresh",
            "@keyframes mascotDrift",
            "@keyframes cardArrive",
            "function updateHomeMotivation(message)",
            "prefers-reduced-motion:reduce",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, self.html)

    def test_routine_celebrations_and_motivation_are_event_based_and_motion_safe(self):
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            with self.subTest(routine=path.name):
                self.assertIn('data-enhancement="motivational-celebrations-v1"', source)
                self.assertIn('id = \'gymratikEncouragement\'', source)
                self.assertIn("role', 'status'", source)
                self.assertIn("Ejercicio terminado. Un paso más", source)
                self.assertIn("¡Sesión completada! Buen trabajo", source)
                self.assertIn("Calentamiento listo.", source)
                self.assertIn("celebrate(completionPanel, 38)", source)
                self.assertIn("prefers-reduced-motion:reduce", source)
                self.assertIn("toastMascot.className = 'toastMascot'", source)
                self.assertIn("toastCopy.textContent = message", source)
                self.assertIn("${variant}-approval.png", source)
                self.assertIn("}, 5200);", source)
                self.assertIn("animation:mascotToastApproval 1.4s", source)

    def test_profile_and_progress_reads_are_gated_by_installation(self):
        profile_refresh = self.html.split("async function refreshProfile()", 1)[1].split("function commonTrainingDays", 1)[0]
        self.assertIn("if (!window.GymratikInstallGate?.isInstalled() || !window.TrainingProgressStore)", profile_refresh)
        self.assertIn("window.TrainingProgressStore.getProfile()", profile_refresh)
        self.assertNotIn("getHistory(", profile_refresh)
        self.assertIn("if (refreshSequence !== profileRefreshSequence) return", profile_refresh)
        progress_refresh = self.html.split("async function refreshProgress()", 1)[1].split("function formatUpdateTimestamp", 1)[0]
        self.assertIn("if (!window.GymratikInstallGate?.isInstalled()) {", progress_refresh)
        self.assertIn("updateRecommendationNotice(", progress_refresh)
        self.assertIn("quality: 'unavailable'", progress_refresh)
        self.assertIn("if (!window.TrainingProgressStore) {", progress_refresh)
        self.assertLess(progress_refresh.index("if (!window.GymratikInstallGate?.isInstalled()) {"), progress_refresh.index("getHomeSnapshot()"))
        self.assertIn("const refreshSequence = ++progressRefreshSequence", progress_refresh)
        self.assertIn("if (refreshSequence !== progressRefreshSequence) return", progress_refresh)
        self.assertIn("renderHistory(recentSessions.slice(0, 8))", progress_refresh)
        self.assertIn("recommendationSessions = snapshot.analysisHistory || snapshot.history", progress_refresh)
        self.assertIn("renderProgress(snapshot.dashboard, recommendationSessions)", progress_refresh)

    def test_late_home_refresh_cannot_replace_a_newer_indexeddb_snapshot(self):
        script = r"""
const fs = require('fs'), assert = require('assert');
const html = fs.readFileSync(process.argv[1], 'utf8');
const match = html.match(/async function refreshProgress\(\) \{[\s\S]*?\n    \}/);
assert.ok(match, 'homepage refresh function must exist');
let progressRefreshSequence = 0;
let activeProfile = {};
let recentSessions = [];
let recommendationSessions = [];
let rendered = null;
let renderedHistory = null;
let calls = 0;
const window = {
  GymratikInstallGate: { isInstalled: () => true },
  TrainingProgressStore: { getHomeSnapshot: () => {
    calls += 1;
    const value = calls;
    return new Promise(resolve => setTimeout(() => resolve({ dashboard: { value }, history: [{ value }], analysisHistory: [{ value: value + 10 }] }), value === 1 ? 30 : 1));
  } }
};
function updateRecommendationNotice() {}
function renderProgress(dashboard, history) { rendered = dashboard.value; renderedHistory = history[0].value; }
function renderHistory() {}
function renderRoutineDaySuggestions() {}
function updateRoutineReminder() {}
eval(`${match[0]}\nPromise.all([refreshProgress(), refreshProgress()])`)
  .then(() => { assert.strictEqual(rendered, 2); assert.strictEqual(renderedHistory, 12); assert.strictEqual(recentSessions[0].value, 2); assert.strictEqual(recommendationSessions[0].value, 12); console.log(JSON.stringify({ ok: true })); })
  .catch(error => { console.error(error); process.exit(1); });
"""
        result = subprocess.run(["node", "-e", script, str(INDEX)], cwd=ROOT, check=False, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_day1_replaces_cross_day_duplicate_media_id(self):
        day1 = json.loads((ROOT / "data/rutinas_autocontenidas/evidencia/dia1_media_manifest.json").read_text(encoding="utf-8"))
        day3 = json.loads((ROOT / "data/rutinas_autocontenidas/evidencia/dia3_media_manifest.json").read_text(encoding="utf-8"))
        day1_ids = {item["dataset_id"] for item in day1["items"]}
        day3_ids = {item["repo_id"] for item in day3}
        self.assertIn("0575", day1_ids)
        self.assertNotIn("0577", day1_ids)
        self.assertIn("0577", day3_ids)
        self.assertTrue(day1_ids.isdisjoint(day3_ids))


if __name__ == "__main__":
    unittest.main()
