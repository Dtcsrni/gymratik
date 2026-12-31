"""Regresiones de batería y animación para las rutinas PWA."""

import sys
import re
import json
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from repair_day1_canonical import apply_battery_motion, normalize_day1_gif_injector  # noqa: E402
from pwa_battery import BATTERY_MOTION_SCRIPT  # noqa: E402
from standardize_muscle_visuals import ROUTINE_DISPLAY_STYLESHEETS, _move_routine_display_stylesheets_to_tail, standardize_muscle_visuals  # noqa: E402


class BatteryAwareMotionTests(unittest.TestCase):
    def test_full_mode_caps_decorative_animation_cycles_without_touching_timed_feedback(self) -> None:
        stylesheet = (ROOT / "display-mode.css").read_text(encoding="utf-8")
        policy = re.search(
            r"(?s)/\* Conserva el movimiento de entrada y de estado.*?\n}\n",
            stylesheet,
        )
        self.assertIsNotNone(policy)
        self.assertIn(':root[data-power-mode="full"] .milestone-hero::before', policy.group(0))
        self.assertIn(':root[data-power-mode="full"] #summaryActivityMascot', policy.group(0))
        self.assertIn(':root[data-power-mode="full"] .app-splash.update-detected .splash-card', policy.group(0))
        self.assertIn(':root[data-power-mode="full"] .update-notice[data-detected="true"]', policy.group(0))
        self.assertIn("animation-iteration-count: 2 !important", policy.group(0))
        self.assertNotIn("is-countdown-final", policy.group(0))
        self.assertNotIn("is-holding", policy.group(0))

    def test_workout_status_motion_is_finite_and_transition_scoped(self) -> None:
        routines = sorted((ROOT / "data/rutinas_autocontenidas/canonicas").glob("Rutina_Dia_*_V1.html"))
        self.assertEqual(len(routines), 4)
        perpetual_status_animation = re.compile(
            r"animation:(?:machineWaitingPulse|restSlowPulse|activityFastPulse|progressPulse|"
            r"progressActiveSweep|timerActivityPulse|timerActivitySweep)[^;}]*infinite"
        )
        for path in routines:
            with self.subTest(routine=path.name):
                source = path.read_text(encoding="utf-8")
                self.assertIn("animation:machineWaitingPulse .65s ease-out 1 both", source)
                self.assertIn("animation:exerciseBarPulse .55s ease-out 1 both", source)
                self.assertIn("animation:summaryBarWaiting .65s ease-out 1 both", source)
                self.assertIn("animation:restSlowPulse .65s ease-out 1 both", source)
                self.assertIsNone(
                    perpetual_status_animation.search(source),
                    f"{path.name}: hay un indicador de estado con animación infinita",
                )

    def test_day_one_gif_injector_is_idempotent_and_marks_only_after_insert(self) -> None:
        source = ('    card.dataset.mediaMode = "GIF";\n' * 17) + (
            '    visual.insertBefore(box, visual.querySelector(".videoProof"));\n'
        )

        once = normalize_day1_gif_injector(source, "\n")
        twice = normalize_day1_gif_injector(once, "\n")

        self.assertEqual(once, twice)
        self.assertEqual(once.count('card.dataset.mediaMode = "GIF";'), 1)
        self.assertLess(once.index("visual.insertBefore(box, proof)"), once.index('card.dataset.mediaMode = "GIF";'))
        self.assertIn("else visual.append(box);", once)

    def test_enhancement_is_idempotent_and_pauses_hidden_or_offscreen_motion(self) -> None:
        source = "<html><head></head><body></body></html>"
        once = apply_battery_motion(source, "\n")
        twice = apply_battery_motion(once, "\n")

        self.assertEqual(once, twice)
        self.assertEqual(once.count('data-enhancement="battery-aware-motion-v1"'), 2)
        self.assertIn("document.addEventListener('visibilitychange', syncAllMotion", once)
        self.assertIn("prefers-reduced-motion: reduce", once)
        self.assertIn("reducedMotion?.matches", once)
        self.assertIn("root.dataset.powerMode === 'lite'", once)
        self.assertIn("gymratik:display-mode-change", once)
        self.assertIn("reducedMotion?.addEventListener?.('change', syncAllMotion)", once)
        self.assertIn("new IntersectionObserver(", once)
        self.assertIn("setAttribute('data-motion-paused', String(!entry.isIntersecting))", once)
        self.assertIn("animation-play-state:paused!important", once)
        self.assertIn('[data-motion-paused="true"],[data-motion-paused="true"] *', once)
        self.assertIn('html.is-document-hidden,html.is-document-hidden *', once)
        self.assertIn("rootMargin: '96px 0px'", once)
        self.assertIn("image.setAttribute('src', posterSrc)", once)
        self.assertIn("image.dataset.staticSrc || image.getAttribute('data-static-src')", once)
        self.assertIn("image.setAttribute('src', source)", once)
        self.assertIn("new MutationObserver(records", once)
        self.assertIn("const frame = image.closest('.warmupVisual,.gifFrame') || image", once)
        self.assertIn("mediaObserver.observe(frame)", once)
        self.assertIn("frameVisibility.set(entry.target, entry.isIntersecting)", once)
        self.assertIn("for (const image of imagesByFrame.get(entry.target) || [])", once)
        self.assertIn("mediaMutationObserver.observe(document.documentElement", once)
        for selector in ("img.day3ExerciseGif", "img.day4ExerciseGif", ".day3ExerciseGif", ".day4ExerciseGif"):
            self.assertIn(selector, once)

    def test_lite_pauses_visible_gif_and_full_mode_resumes_it(self) -> None:
        script = r"""
const assert = require('node:assert/strict');
const listeners = new Map();
class HTMLImageElement {}
class MutationObserver { observe() {} }
let observedFrames = 0;
class IntersectionObserver {
  constructor(callback) { this.callback = callback; }
  observe(target) { observedFrames += 1; this.callback([{ target, isIntersecting: true }]); }
}
const poster = { getAttribute(name) { return name === 'src' ? '/poster.webp' : null; } };
const image = new HTMLImageElement();
image.dataset = {};
image.attributes = new Map([['src', '/exercise.gif']]);
image.getAttribute = name => image.attributes.get(name) ?? null;
image.setAttribute = (name, value) => image.attributes.set(name, String(value));
image.matches = () => true;
image.closest = () => null;
image.parentElement = { querySelector: () => poster };
global.HTMLImageElement = HTMLImageElement;
global.MutationObserver = MutationObserver;
global.IntersectionObserver = IntersectionObserver;
const root = { dataset: { powerMode: 'lite' }, classList: { toggle() {} } };
global.document = {
  documentElement: root,
  hidden: false,
  visibilityState: 'visible',
  addEventListener(type, listener) { listeners.set(`document:${type}`, listener); },
  querySelectorAll(selector) { return selector.startsWith('img.') ? [image] : []; },
};
global.window = {
  IntersectionObserver,
  matchMedia() { return { matches: false, addEventListener() {} }; },
  addEventListener(type, listener) { listeners.set(type, listener); },
};
const body = __BATTERY_SCRIPT__
  .replace(/^<script[^>]*>/, '')
  .replace(/<\/script>\s*$/, '');
new Function(body)();
assert.equal(observedFrames, 1);
assert.equal(image.getAttribute('src'), '/poster.webp');
assert.equal(image.dataset.batteryPaused, 'true');
root.dataset.powerMode = 'full';
listeners.get('gymratik:display-mode-change')();
assert.equal(image.getAttribute('src'), '/exercise.gif');
assert.equal(image.dataset.batteryPaused, undefined);
root.dataset.powerMode = 'lite';
listeners.get('gymratik:display-mode-change')();
assert.equal(image.getAttribute('src'), '/poster.webp');
assert.equal(image.dataset.batteryPaused, 'true');
""".replace("__BATTERY_SCRIPT__", json.dumps(BATTERY_MOTION_SCRIPT))
        result = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_initial_motion_sources_use_posters_until_the_observer_activates_motion(self) -> None:
        source = '''<div class="warmupVisual"><img class="warmupGif" src="./videos/warmup.gif"><img class="warmupFallback" src="./images/warmup.jpg" hidden></div>
<img class="routineExerciseGif" src="./videos/exercise.gif" data-static-src="./images/exercise.jpg">'''
        once = apply_battery_motion(source, "\n")
        twice = apply_battery_motion(once, "\n")
        self.assertEqual(once, twice)
        self.assertIn('src="./images/warmup.jpg"', once)
        self.assertIn('data-battery-motion-src="./videos/warmup.gif"', once)
        self.assertIn('src="./images/exercise.jpg"', once)
        self.assertIn('data-battery-motion-src="./videos/exercise.gif"', once)

    def test_existing_battery_style_is_upgraded_to_pause_animated_container_itself(self) -> None:
        source = (
            '<html><head><style data-enhancement="battery-aware-motion-v1">'
            '[data-motion-paused="true"] *{animation-play-state:paused!important}'
            '</style></head><body></body></html>'
        )

        upgraded = apply_battery_motion(source, "\n")

        self.assertIn('[data-motion-paused="true"],[data-motion-paused="true"] *', upgraded)
        self.assertIn('html.is-document-hidden,html.is-document-hidden *', upgraded)

    def test_all_canonical_routines_include_battery_aware_motion(self) -> None:
        routines = sorted((ROOT / "data/rutinas_autocontenidas/canonicas").glob("Rutina_Dia_*_V1.html"))
        self.assertEqual(len(routines), 4)
        for path in routines:
            with self.subTest(routine=path.name):
                source = apply_battery_motion(path.read_text(encoding="utf-8"), "\n")
                self.assertEqual(source.count('data-enhancement="battery-aware-motion-v1"'), 2)
                self.assertIn("document.addEventListener('visibilitychange', syncAllMotion", source)
                self.assertIn("prefers-reduced-motion: reduce", source)
                self.assertIn("reducedMotion?.matches", source)
                self.assertIn("new IntersectionObserver(", source)
                self.assertIn("setAttribute('data-motion-paused', String(!entry.isIntersecting))", source)
                self.assertIn("img.gifMotion,img.warmupGif,img.day3ExerciseGif,img.day4ExerciseGif", source)
                self.assertIn("image.dataset.staticSrc || image.getAttribute('data-static-src')", source)
                self.assertIn('[data-motion-paused="true"],[data-motion-paused="true"] *', source)
                self.assertIn('html.is-document-hidden,html.is-document-hidden *', source)
                self.assertNotIn("toggleAttribute('data-motion-paused'", source)
                motion_tags = [tag for tag in re.findall(r'<img\b[^>]*>', source, re.I) if 'data-battery-motion-src=' in tag]
                self.assertGreater(len(motion_tags), 0)
                for tag in motion_tags:
                    current = re.search(r'(?<![\w-])src="([^"]+)"', tag)
                    motion = re.search(r'data-battery-motion-src="([^"]+)"', tag)
                    self.assertIsNotNone(current)
                    self.assertIsNotNone(motion)
                    self.assertNotEqual(current.group(1), motion.group(1), "el src inicial debe ser el póster local")
                self.assertIn("mediaMutationObserver.observe(document.documentElement", source)
                self.assertIn("mediaObserver.observe(frame)", source)
                self.assertIn("const syncTimingInterval = () =>", source)
                self.assertIn("window.clearInterval(timingInterval)", source)
                self.assertIn("if (document.hidden) return;", source)
                self.assertIn("const hasActiveTimingWork = () =>", source)
                self.assertIn("if (document.hidden || !hasActiveTimingWork())", source)
                self.assertIn("['preparing', 'cardio', 'mobility'].includes(timing.warmup?.phase)", source)
                self.assertIn("Number(timing.sessionStartedAt) > 0", source)
                self.assertEqual(source.count("window.setInterval(refreshTimingDisplays, 1000)"), 1)
                self.assertIn("document.addEventListener('click', () => window.setTimeout(syncTimingInterval, 0)", source)
                self.assertIn("syncTimingInterval();", source)
                self.assertIn('<script src="../../../display-preferences.js"></script>', source)
                self.assertIn('<meta name="theme-color" content="#000000">', source)
                critical_style = '<style data-enhancement="routine-critical-oled-v1">'
                self.assertEqual(source.count(critical_style), 1)
                head_end = source.index('</head>')
                critical_start = source.index(critical_style)
                self.assertLess(critical_start, head_end)
                self.assertGreater(critical_start, source.rfind('</style>', 0, critical_start))
                display_stylesheet = '<link rel="stylesheet" href="../../../display-mode.css">'
                ui_stylesheet = '<link rel="stylesheet" href="../../../ui-system.css">'
                self.assertEqual(source.count(display_stylesheet), 1)
                self.assertEqual(source.count(ui_stylesheet), 1)
                self.assertNotIn('data-ui-surface="home"', source)
                self.assertGreater(source.rfind(ui_stylesheet), source.rfind(display_stylesheet))
                self.assertGreater(source.rfind(ui_stylesheet), source.rfind('</style>'))
                self.assertLess(source.rfind(ui_stylesheet), source.rfind('</body>'))

    def test_display_stylesheet_tail_transform_is_idempotent(self) -> None:
        routines = sorted((ROOT / "data/rutinas_autocontenidas/canonicas").glob("Rutina_Dia_*_V1.html"))
        self.assertEqual(len(routines), 4)
        for path in routines:
            with self.subTest(routine=path.name):
                source = path.read_text(encoding="utf-8")
                moved = _move_routine_display_stylesheets_to_tail(source)
                self.assertEqual(_move_routine_display_stylesheets_to_tail(moved), moved)
                ui_stylesheet = '<link rel="stylesheet" href="../../../ui-system.css">'
                self.assertGreater(moved.rfind(ui_stylesheet), moved.rfind('</style>'))
                self.assertEqual(moved.count(ui_stylesheet), 1)

    def test_display_stylesheet_tail_transform_cleans_removed_link_spacing(self) -> None:
        late_style = '<style data-enhancement="section-ledger-load-v2">.late{color:white}</style>'
        source = (
            '<html><head></head><body><style>.base{color:black}</style>'
            + '\n' * 64
            + '\n'.join(ROUTINE_DISPLAY_STYLESHEETS)
            + '\n'
            + late_style
            + '\n</body></html>'
        )

        moved = _move_routine_display_stylesheets_to_tail(source)

        self.assertIn('</style>\n\n' + late_style, moved)
        self.assertGreater(moved.index(late_style), moved.index('</style>'))
        self.assertGreater(moved.rfind(ROUTINE_DISPLAY_STYLESHEETS[-1]), moved.index(late_style))
        self.assertEqual(_move_routine_display_stylesheets_to_tail(moved), moved)

    def test_dynamic_exercise_gif_is_lazy_and_fallback_stays_ready(self) -> None:
        routines = [
            ROOT / "data/rutinas_autocontenidas/canonicas/Rutina_Dia_1_Espalda_Biceps_V1.html",
            ROOT / "data/rutinas_autocontenidas/canonicas/Rutina_Dia_2_Pierna_Gluteo_V1.html",
        ]
        for path in routines:
            with self.subTest(routine=path.name):
                source = apply_battery_motion(path.read_text(encoding="utf-8"), "\n")
                self.assertEqual(source.count('motion.loading = "lazy";'), 1)
                self.assertLess(source.index('motion.loading = "lazy";'), source.index("motion.dataset.batteryMotionSrc = item.gif;"))
                self.assertLess(source.index("motion.dataset.batteryMotionSrc = item.gif;"), source.index("motion.src = item.thumbnail;"))
                self.assertIn("fallback.src = item.thumbnail;", source)
                self.assertNotIn('fallback.loading = "lazy";', source)

    def test_timer_refresh_skips_unchanged_dom_writes_and_keeps_one_second_cadence(self) -> None:
        routines = sorted((ROOT / "data/rutinas_autocontenidas/canonicas").glob("Rutina_Dia_*_V1.html"))
        for path in routines:
            with self.subTest(routine=path.name):
                source = apply_battery_motion(path.read_text(encoding="utf-8"), "\n")
                self.assertIn("if (chip.dataset.kind !== entry.kind)", source)
                self.assertIn("chip.timerLabelNode = name;", source)
                self.assertIn("if (chip.timerValueNode.textContent !== entry.value)", source)
                self.assertIn("if (chip.getAttribute('aria-label') !== timerAriaLabel)", source)
                self.assertIn("if (display.getAttribute('aria-label') !== label)", source)
                self.assertIn("if (button.textContent !== label)", source)
                self.assertEqual(source.count("window.setInterval(refreshTimingDisplays, 1000)"), 1)

    def test_shared_routine_generator_recreates_battery_contract(self) -> None:
        path = ROOT / "data/rutinas_autocontenidas/canonicas/Rutina_Dia_1_Espalda_Biceps_V1.html"
        source = path.read_text(encoding="utf-8")
        source = re.sub(r'<style data-enhancement="battery-aware-motion-v1">.*?</style>', "", source, count=1, flags=re.S)
        source = re.sub(r'<script data-enhancement="battery-aware-motion-v1">.*?</script>', "", source, count=1, flags=re.S)
        rebuilt = standardize_muscle_visuals(source)
        self.assertEqual(rebuilt.count('data-enhancement="battery-aware-motion-v1"'), 2)
        self.assertIn("mediaMutationObserver.observe(document.documentElement", rebuilt)
        self.assertIn("window.clearInterval(timingInterval)", rebuilt)
        self.assertIn("if (document.hidden || !hasActiveTimingWork())", rebuilt)
        self.assertIn('<script src="../../../display-preferences.js"></script>', rebuilt)
        self.assertIn('<style data-enhancement="routine-critical-oled-v1">', rebuilt)
        self.assertIn('<link rel="stylesheet" href="../../../display-mode.css">', rebuilt)
        self.assertIn('<link rel="stylesheet" href="../../../ui-system.css">', rebuilt)
        self.assertIn('.hero>div:first-of-type{padding-top:72px!important}', rebuilt)

    def test_approximation_marker_scan_is_cached_until_target_changes(self) -> None:
        path = ROOT / "data/rutinas_autocontenidas/canonicas/Rutina_Dia_1_Espalda_Biceps_V1.html"
        source = standardize_muscle_visuals(path.read_text(encoding="utf-8"))
        match = re.search(r"(?ms)^  const updateCompleteButton = item => \{.*?^  \};", source)
        self.assertIsNotNone(match)
        button_update = match.group(0)
        self.assertIn("syncApproximationTargetMarkers()", button_update)
        self.assertNotIn("exerciseItems.forEach(entry =>", button_update)
        self.assertIn("if (targetIndex === lastApproximationTargetIndex) return approximationTarget;", source)

    def test_shared_standardizer_is_idempotent_for_all_canonical_days(self) -> None:
        routines = sorted((ROOT / "data/rutinas_autocontenidas/canonicas").glob("Rutina_Dia_*_V1.html"))
        for path in routines:
            with self.subTest(routine=path.name):
                source = path.read_text(encoding="utf-8")
                once = standardize_muscle_visuals(source)
                twice = standardize_muscle_visuals(once)
                self.assertEqual(once, twice)


if __name__ == "__main__":
    unittest.main()
