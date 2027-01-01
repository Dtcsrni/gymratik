from __future__ import annotations

import sys
import re
import json
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET
from unittest.mock import patch
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote
from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from validate_canonical_routines import validate_path  # noqa: E402
from build_fitness_quotes_js import BODYBUILDER_QUOTES, compact_payload  # noqa: E402
from build_day4_canonical import EXERCISES as DAY4_EXERCISES, build_card as build_day4_card  # noqa: E402
from apply_hypertrophy_4day_contract import disable_browser_zoom, disable_touch_pinch_zoom, apply_interaction_redesign, cards_of, close_div_offset, normalize_exercise_section_layout, REST_INTERVALS  # noqa: E402
import validate_repository  # noqa: E402
from standardize_muscle_visuals import (  # noqa: E402
    close_unterminated_segmented_progress_style,
    _ensure_routine_display_head,
    REST_COUNTDOWN_STYLE,
    standardize_offline_image_sources,
    standardize_series_entry_zone,
    standardize_summary_navigation,
    standardize_weekly_progress_reset,
    standardize_shared_session_contract,
    standardize_technique_accordion,
    standardize_technique_guidance,
    TECHNIQUE_CUES,
    standardize_warmup_cardio_minimum,
    standardize_visual_language,
    standardize_warmup_single_viewers,
)


CANONICAL = ROOT / "data" / "rutinas_autocontenidas" / "canonicas"


class CanonicalRoutineValidationTests(unittest.TestCase):
    def test_routine_generator_disables_mobile_page_zoom_and_is_idempotent(self) -> None:
        viewport = '<meta content="width=device-width, initial-scale=1, viewport-fit=cover, maximum-scale=5, user-scalable=yes" name="viewport"/>'
        expected = '<meta content="width=device-width, initial-scale=1, viewport-fit=cover, maximum-scale=1, user-scalable=no" name="viewport"/>'
        normalized = disable_browser_zoom(viewport)
        self.assertEqual(normalized, expected)
        self.assertEqual(disable_browser_zoom(normalized), expected)

    def test_routine_generator_disables_touch_pinch_zoom_and_is_idempotent(self) -> None:
        source = "html,body{touch-action:pan-y pinch-zoom!important}.page{touch-action:pan-y pinch-zoom!important}"
        expected = "html,body{touch-action:pan-y!important}.page{touch-action:pan-y!important}"
        normalized = disable_touch_pinch_zoom(source)
        self.assertEqual(normalized, expected)
        self.assertEqual(disable_touch_pinch_zoom(normalized), expected)

    def test_canonical_headers_match_their_day(self) -> None:
        expected_titles = (
            "DÍA 1 · ESPALDA, BÍCEPS Y DELTOIDES POSTERIORES",
            "DÍA 2 · CUÁDRICEPS, GLÚTEOS E ISQUIOSURALES",
            "DÍA 3 · PECHO, HOMBROS Y TRÍCEPS",
            "DÍA 4 · PIERNA, CADERA Y ABDOMEN",
        )
        routine_paths = sorted(CANONICAL.glob("Rutina_Dia_*_V1.html"))
        self.assertEqual(len(routine_paths), len(expected_titles))
        for path, expected_title in zip(routine_paths, expected_titles):
            match = re.search(r"<h1>([^<]+)</h1>", path.read_text(encoding="utf-8"))
            with self.subTest(routine=path.name):
                self.assertIsNotNone(match)
                self.assertEqual(match.group(1), expected_title)

    def test_display_preferences_follow_document_metadata_and_are_idempotent(self) -> None:
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            with self.subTest(routine=path.name):
                source = path.read_text(encoding="utf-8")
                standardized = _ensure_routine_display_head(source)
                self.assertEqual(_ensure_routine_display_head(standardized), standardized)
                self.assertIn("html,body{background:#000!important;color:var(--d-text)!important}", source)
                charset = standardized.index('<meta charset="utf-8"/>')
                theme_color = standardized.index('<meta name="theme-color" content="#000000">')
                preferences = standardized.index('<script src="../../../display-preferences.js"></script>')
                title = standardized.index("<title>")
                self.assertLess(charset, theme_color)
                self.assertLess(theme_color, preferences)
                self.assertLess(preferences, title)
                self.assertNotIn("<head>\n\n", standardized)

    def test_shared_visual_refresh_preserves_hold_feedback_and_touch_states(self) -> None:
        stylesheet = (ROOT / "routine-liquid-glass-v13.css").read_text(encoding="utf-8")
        self.assertIn("--liquid-teal:var(--gk-color-accent);", stylesheet)
        self.assertIn(".completeSetButton.is-holding{background-image:", stylesheet)
        self.assertIn("background-size:var(--hold-progress,0%) 100%,100% 100%!important", stylesheet)
        self.assertIn('.machinePendingToggle[aria-pressed="true"]', stylesheet)
        self.assertIn("@media(prefers-reduced-motion:reduce)", stylesheet)

    def test_shared_session_contract_is_idempotent_for_all_canonical_days(self) -> None:
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            with self.subTest(routine=path.name):
                source = path.read_text(encoding="utf-8")
                self.assertEqual(standardize_shared_session_contract(source), source)

    def test_gamification_series_counter_matches_each_routine_plan(self) -> None:
        expected_series = {1: 23, 2: 23, 3: 22, 4: 22}
        routine_paths = sorted(CANONICAL.glob("Rutina_Dia_*_V1.html"))
        self.assertEqual(len(routine_paths), 4)
        for day, path in enumerate(routine_paths, 1):
            source = path.read_text(encoding="utf-8")
            fallback = re.search(r'id="gamificationSeries">0/(\d+) series efectivas</span>', source)
            with self.subTest(day=day, routine=path.name):
                self.assertIsNotNone(fallback)
                self.assertEqual(int(fallback.group(1)), expected_series[day])
                self.assertIn("const plannedEffectiveSeries = trackers.reduce(", source)
                self.assertRegex(
                    source,
                    r"seriesEl\.textContent\s*=\s*`\$\{progress\.doneSeries\}/\$\{plannedEffectiveSeries\} series efectivas`",
                )
                self.assertNotIn("progress.doneSeries}/28 series", source)

    def test_each_routine_exposes_a_guided_start_link_to_warmup(self) -> None:
        styles = (ROOT / "ui-system.css").read_text(encoding="utf-8")
        self.assertIn(".routine-start-link", styles)
        self.assertIn(".routine-start-link:focus-visible", styles)
        self.assertIn("@media (prefers-reduced-motion: reduce)", styles)
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            hero = source.split('<header class="hero">', 1)[1].split("</header>", 1)[0]
            with self.subTest(routine=path.name):
                self.assertEqual(hero.count('class="routine-start-link"'), 1)
                self.assertIn('href="#warmupTracker"', hero)
                self.assertIn("Empezar por el calentamiento", hero)
                self.assertIn('id="warmupTracker"', source)

    def test_rest_intervals_match_all_routine_cards_and_minimum_timer_contract(self) -> None:
        previous_minima_seconds = {
            1: (120, 120, 120, 90, 90, 90, 120),
            2: (180, 150, 120, 120, 90, 90, 60),
            3: (120, 120, 90, 120, 60, 75, 75),
            4: (120, 120, 90, 60, 60, 60, 60),
        }
        routine_paths = sorted(CANONICAL.glob("Rutina_Dia_*_V1.html"))
        self.assertEqual(len(routine_paths), 4)
        for day, path in enumerate(routine_paths, 1):
            source = path.read_text(encoding="utf-8")
            cards = cards_of(source)
            self.assertEqual(len(cards), 7, path.name)
            self.assertEqual(len(REST_INTERVALS[day]), len(cards), path.name)
            for index, (card, cue, old_minimum) in enumerate(zip(cards, REST_INTERVALS[day], previous_minima_seconds[day]), 1):
                match = re.search(
                    r'<div\s+class="metric rest".*?<div\s+class="metricVal">\s*<strong\s+class="timeCue">([^<]+)</strong>',
                    card,
                    re.S,
                )
                with self.subTest(day=day, exercise=index):
                    self.assertIsNotNone(match)
                    self.assertEqual(match.group(1), cue)
                    first_value = re.search(r"(\d+(?:\.\d+)?)\s*(min|s)", cue)
                    self.assertIsNotNone(first_value)
                    minimum_ms = float(first_value.group(1)) * (60000 if first_value.group(2) == "min" else 1000)
                    self.assertGreaterEqual(minimum_ms, (old_minimum + 15) * 1000)
            self.assertIn("const minMs = matches.length > 1 ? Math.min(base, matches[1]) : base;", source)
            self.assertIn("const maxMs = matches.length > 1 ? Math.max(base, matches[1]) : base;", source)
            self.assertNotIn("Math.round(base * .85)", source)

    def test_session_recap_has_one_lexical_declaration_per_routine(self) -> None:
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            with self.subTest(routine=path.name):
                self.assertEqual(source.count("const renderSessionRecap = complete =>"), 1)
                self.assertEqual(source.count("const updateSessionCompletion = (celebrate = false) =>"), 1)
                self.assertIn('../../../page-update-client.js', source)
                self.assertIn('data-enhancement="mobile-summary-layout-v1"', source)

    def test_interaction_generator_collapses_repeated_session_recap_blocks(self) -> None:
        path = CANONICAL / "Rutina_Dia_3_Pecho_Hombro_Triceps_V1.html"
        source = path.read_text(encoding="utf-8")
        block_start = source.index("  const renderSessionRecap = complete => {")
        block_end = source.index("\n  const updateTracker = (tracker, celebrate = false) => {", block_start)
        recap_block = source[block_start:block_end]
        duplicated = source[:block_end] + "\n" + recap_block + source[block_end:]

        normalized = apply_interaction_redesign(duplicated)

        self.assertEqual(normalized.count("const renderSessionRecap = complete =>"), 1)
        self.assertEqual(normalized.count("const updateSessionCompletion = (celebrate = false) =>"), 1)
        self.assertIn('../../../page-update-client.js', normalized)

    def test_interaction_generator_removes_legacy_duplicate_warmup_load_panel(self) -> None:
        path = CANONICAL / "Rutina_Dia_1_Espalda_Biceps_V1.html"
        source = path.read_text(encoding="utf-8")
        start = source.index('<style data-enhancement="section-ledger-load-v2">')
        end = source.index('</script>', source.index('<script data-enhancement="section-ledger-load-v2">', start)) + len('</script>')
        legacy_block = source[start:end].replace(
            "window.gymratikSyncOccupiedCard?.(card);",
            "const warmup = document.createElement('section'); warmup.className = 'performanceWarmupLoad';\n    window.gymratikSyncOccupiedCard?.(card);",
            1,
        )
        legacy = source[:start] + legacy_block + source[end:]

        normalized = apply_interaction_redesign(legacy)

        self.assertNotIn("performanceWarmupLoad", normalized)
        self.assertEqual(normalized.count('data-enhancement="section-ledger-load-v2"'), 2)
        self.assertIn("performanceNormalLast", normalized)

    def test_mobile_summary_and_motion_layout_are_guarded_on_all_days(self) -> None:
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            with self.subTest(routine=path.name):
                self.assertIn('main.cards article.card .phaseRow{grid-template-columns:minmax(0,1fr)!important', source)
                self.assertIn('main.cards article.card .phaseRow .swap{justify-self:center!important;align-self:center!important', source)
                self.assertIn('main.cards article.card .zone{display:inline-flex!important;align-self:flex-start!important', source)
                self.assertIn('main.cards article.card .chipRow{display:none!important}', source)
                self.assertIn('--floating-summary-clearance', source)
                self.assertIn('syncSummaryClearance', source)
                self.assertIn('overflow-wrap:break-word', source)
                self.assertIn('rgba(6,24,37,.94)', source)
                self.assertIn('min-height:min(132px,32dvh)!important;max-height:min(38dvh,150px)!important', source)
                self.assertIn("compactActivityLabels[displayActivity.kind]", source)
                self.assertIn("if (selector === '.phaseRow') block.before(stamp)", source)
                self.assertIn('@media(max-width:360px){.performanceRepsControl{grid-template-columns:40px', source)
                self.assertIn('.performanceFieldLabel{flex:1 1 120px!important;flex-wrap:wrap!important}', source)

    def test_mobile_exercise_reference_precedes_controls_on_all_days(self) -> None:
        expected_order = (
            'main.cards article.card>.meta{display:flex!important;flex:0 0 auto!important;flex-direction:column!important;align-items:stretch!important;justify-content:flex-start!important;gap:7px!important;width:100%!important;height:auto!important;min-height:0!important;margin:0!important;padding:0!important;order:1!important}',
            'main.cards article.card>.meta>.exTitle{display:block!important',
            'main.cards article.card>.visual{display:block!important;flex:0 0 auto!important;order:2!important',
            'main.cards article.card>.coach{display:flex!important;flex:0 0 auto!important;flex-direction:column!important;align-items:stretch!important;justify-content:flex-start!important;order:3!important',
        )
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            with self.subTest(routine=path.name):
                for rule in expected_order:
                    self.assertIn(rule, source)
                cards = cards_of(source)
                for card in cards:
                    self.assertLess(card.index('class="metaTop"'), card.index('class="exTitle"'))

    def test_session_completion_is_compact_and_uses_local_mascot_when_quote_art_is_missing(self) -> None:
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            with self.subTest(routine=path.name):
                self.assertIn("portraitEl.dataset.mascotFallback = 'true'", source)
                self.assertIn("classList.add('hasMascot')", source)
                self.assertIn("states-v1/${selectedVariant}-pose-atlas.png", source)
                self.assertIn("data-mascot-variant", source)
                self.assertIn("neutral-exercise-50fps.gif", source)
                self.assertNotIn("completionSnack", source)
                self.assertIn(".motivationPhotoWrap.hasMascot .motivationPortrait.isMascot[data-mascot-variant=\"male\"]", source)
                self.assertIn("@keyframes completionPoseCycle", source)
                self.assertIn("@keyframes sessionArrival", source)
                self.assertIn("@keyframes milestonePop", source)
                self.assertIn('id="sessionMilestone"', source)
                self.assertIn('id="sessionMilestoneTitle"', source)
                self.assertIn("complete ? '¡Meta cumplida!' : 'Sesión guardada'", source)
                self.assertIn(".sessionCompletionPanel.sessionCelebrating .sessionMilestone", source)
                self.assertIn("background-size:300% 300%", source)
                self.assertIn("finishDayButton.hidden = complete;", source)
                self.assertIn("finishDayButton.closest('.sessionFooter')?.classList.toggle('is-session-complete', complete);", source)
                self.assertIn("#finishDay[hidden]{display:none!important}", source)
                self.assertIn("left:50%!important;right:auto!important;transform:translateX(-50%)!important", source)
                self.assertIn("width:clamp(8rem,16vw,11rem)!important;height:clamp(8rem,16vw,11rem)!important", source)
                self.assertIn("width:min(6.6rem,24vw)!important;height:min(6.6rem,24vw)!important", source)
                self.assertIn(".sessionCompletionPanel .sessionCompletionCopy{display:contents!important}", source)
                self.assertIn("grid-template-columns:repeat(3,minmax(0,1fr))!important", source)
                self.assertIn("@media(prefers-reduced-motion:reduce)", source)

    def test_session_completion_graphs_confirmed_series_and_muscle_zones_on_all_days(self) -> None:
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            with self.subTest(routine=path.name):
                self.assertIn('id="sessionProgressRing"', source)
                self.assertIn('id="sessionRingProgress"', source)
                self.assertIn('id="sessionMuscleMap"', source)
                self.assertIn('id="sessionAnatomyAnterior"', source)
                self.assertIn('id="sessionAnatomyPosterior"', source)
                for anatomy_asset in ("upper_anterior_anatomy_v1.webp", "upper_posterior_anatomy_v1.webp", "lower_anterior_anatomy_v1.webp", "lower_posterior_anatomy_v1.webp"):
                    self.assertIn(anatomy_asset, source)
                self.assertIn('id="sessionMuscleRows"', source)
                self.assertIn("const groupCounts = new Map()", source)
                self.assertIn("current.planned += item.seriesKeys.length", source)
                self.assertIn("filter(([, count]) => count.done > 0)", source)
                self.assertIn("aria-valuemax", source)
                self.assertIn("count.done / Math.max(1, count.planned)", source)
                self.assertIn("muscleGrowthPulse", source)
                self.assertIn(".muscleAnatomyFigure img,.muscleAnatomyFigure::after{animation:none!important}", source)
                self.assertNotIn("Ilustración anatómica educativa", source)
                self.assertNotIn("PULSO ILUSTRATIVO", source)
                self.assertNotIn("Series confirmadas por zona", source)
                self.assertIn("sessionRingPercent", source)

    def test_translucent_summary_state_colors_keep_wcag_aa_text_contrast(self) -> None:
        def luminance(color: tuple[int, int, int]) -> float:
            channels = [value / 255 for value in color]
            linear = [value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4 for value in channels]
            return sum(value * weight for value, weight in zip(linear, (0.2126, 0.7152, 0.0722)))

        def contrast(foreground: tuple[int, int, int], background: tuple[int, int, int]) -> float:
            high, low = sorted((luminance(foreground), luminance(background)), reverse=True)
            return (high + 0.05) / (low + 0.05)

        def composite_on_white(background: tuple[int, int, int], alpha: float = 0.94) -> tuple[int, int, int]:
            return tuple(round(channel * alpha + 255 * (1 - alpha)) for channel in background)

        state_pairs = (
            ((255, 228, 164), ((112, 79, 21), (83, 61, 29))),
            ((185, 255, 241), ((19, 105, 91), (19, 73, 72))),
            ((216, 245, 255), ((24, 75, 101), (15, 45, 65))),
            ((255, 240, 180), ((112, 79, 21), (72, 51, 80))),
        )
        for foreground, backgrounds in state_pairs:
            for background in backgrounds:
                with self.subTest(foreground=foreground, background=background):
                    self.assertGreaterEqual(contrast(foreground, composite_on_white(background)), 4.5)

    def test_repository_validator_blocks_duplicate_session_script_declarations(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            routine = Path(directory) / "Rutina_Dia_3_Pecho_Hombro_Triceps_V1.html"
            routine.write_text(
                "<script>const renderSessionRecap = () => {}; const renderSessionRecap = () => {}; "
                "const updateSessionCompletion = () => {};</script>",
                encoding="utf-8",
            )
            errors: list[str] = []
            with patch.object(validate_repository, "CANONICAL_ROUTINES_DIR", Path(directory)):
                validate_repository.validate_routine_script_contract(errors)

        self.assertEqual(len(errors), 1)
        self.assertIn("renderSessionRecap 2 veces", errors[0])

    def test_all_days_have_realistic_warmup_and_cardio_durations(self) -> None:
        expected_minimums = {
            "Rutina_Dia_1_Espalda_Biceps_V1.html": "≥17 min",
            "Rutina_Dia_2_Pierna_Gluteo_V1.html": "≥19 min",
            "Rutina_Dia_3_Pecho_Hombro_Triceps_V1.html": "≥18 min",
            "Rutina_Dia_4_Pierna_Equilibrio_V1.html": "≥19 min",
        }
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            warmup = re.search(r'<section class="warmupGuide".*?</section>', source, re.S)
            self.assertIsNotNone(warmup, path.name)
            section = warmup.group(0)
            heading = re.search(r'<h2 id="warmup-title">.*?</h2>', section, re.S)
            cardio = re.search(r'<div class="warmupIndex">01 · CARDIO</div>.*?</article>', section, re.S)
            self.assertIsNotNone(heading, path.name)
            self.assertIsNotNone(cardio, path.name)
            self.assertIn(expected_minimums[path.name], heading.group(0))
            self.assertIn("16 min mínimo", cardio.group(0))
            self.assertNotRegex(section, r"95–115 min", path.name)

    def test_cardio_gate_counts_sixteen_minutes_and_guards_transition(self) -> None:
        source_path = ROOT / "scripts" / "standardize_muscle_visuals.py"
        source = source_path.read_text(encoding="utf-8")
        start = source.index("  const WARMUP_CARDIO_MIN_MS = 16 * 60 * 1000;")
        end = source.index("  const renderWarmupTiming = () =>", start)
        helper = source[start:end]
        script = f"""const assert = require('node:assert/strict');
const getWarmupTiming = () => ({{ cardioStartedAt: 0 }});
{helper}
const started = 5000;
const warmup = {{ cardioStartedAt: started }};
assert.equal(warmupCardioRemaining(warmup, started), 960000);
assert.equal(warmupCardioRemaining(warmup, started + 15 * 60 * 1000), 60000);
assert.equal(warmupCardioRemaining(warmup, started + 16 * 60 * 1000), 0);
assert.equal(warmupCardioRemaining(warmup, started - 1), 960000);
"""
        result = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)

        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            page = path.read_text(encoding="utf-8")
            with self.subTest(routine=path.name):
                self.assertIn('data-routine-content-version="4"', page)
                self.assertIn("warmupActionButton.disabled = preparing || cardioLocked || warmup.phase === 'done';", page)
                self.assertIn("if (warmupCardioRemaining(warmup) > 0) return;", page)
                self.assertIn('id="skipWarmupCardio" class="skipExerciseButton"', page, path.name)
                self.assertIn("const WARMUP_CARDIO_SKIP_HOLD_MS = 10000;", page)
                self.assertIn("current.cardioSkipped = true;", page)
                self.assertIn("warmupCardioSkipButton?.addEventListener('pointerdown', startWarmupCardioSkip);", page)
                self.assertIn("['pointerup', 'pointercancel', 'pointerleave', 'keyup', 'blur'].forEach(type => warmupCardioSkipButton?.addEventListener(type, cancelWarmupCardioSkip));", page)
                self.assertIn("Completa el mínimo recomendado de 16 minutos de cardio o mantén pulsado «Omitir cardio» durante 10 segundos", page)
                self.assertIn("Ejercicio ${String(item.index + 1).padStart(2, '0')} · ${item.title}", page, path.name)
                self.assertIn("role', 'heading'", page, path.name)
                self.assertEqual(standardize_warmup_cardio_minimum(page), page)

    def test_routine_reset_is_reachable_and_archives_training_history(self) -> None:
        source = '''<html><head></head><body><aside class="floatingSessionSummary"><div class="summaryBody" id="summaryBody"><div class="summaryActivityStatus"></div><div class="summaryProgressTrack" id="summaryOverallProgress"></div><ul id="sessionSummaryList"></ul></div></aside><footer class="sessionFooter" aria-label="Acciones del día"><button type="button" id="resetSession">Reiniciar día</button></footer><script>const save = () => {\n    if (!window.GymratikInstallGate?.isInstalled()) return;\n  };\n  const migrateTimingState = () => {};\n  migrateTimingState();\n  document.addEventListener('click', async event => {\n    const resetSessionButton = event.target instanceof Element ? event.target.closest('#resetSession') : null;\n    if (!resetSessionButton) return;\n    const confirmed = window.confirm('¿Reiniciar el progreso de esta sesión? Se borrarán marcadores, pendientes y tiempos.');\n    if (!confirmed) return;\n    clearPreparationTimers();\n    state = {};\n    save();\n  });</script></body></html>'''
        result = standardize_weekly_progress_reset(source)
        self.assertEqual(result.count('id="resetSession"'), 1)
        self.assertEqual(result.count('id="finishDay"'), 1)
        self.assertIn('aria-label="Acciones del día"', result)
        self.assertIn('id="resetSession">Reiniciar día</button>', result)
        self.assertIn('id="finishDay">Cerrar sesión parcial (opcional)</button>', result)
        self.assertIn("closest('#finishDay')", result)
        self.assertIn("archiveAndResetRoutine", result)
        self.assertIn("if (!result?.source)", result)
        self.assertLess(result.index("if (!result?.source)"), result.index("state = {};"))
        self.assertIn("sessionEndReason = 'partial'", result)
        self.assertIn('Las series sin confirmar no se contarán', result)
        self.assertIn('await save()', result)
        self.assertGreater(result.index('id="resetSession"'), result.index('id="summaryOverallProgress"'))
        self.assertLess(result.index('id="resetSession"'), result.rindex('</body>'))
        self.assertIn('El avance se guardará en el historial', result)
        self.assertNotIn('resetPreviousWeekProgress', result)
        self.assertNotIn('localStorage', result)
        self.assertIn('margin:1.5rem auto calc(10rem + env(safe-area-inset-bottom,0px))', result)
        self.assertLess(result.index('migrateTimingState();'), result.index('publishProgress();'))
        self.assertNotIn('clearRoutine?.(routineId)', result)
        self.assertEqual(standardize_weekly_progress_reset(result), result)

    def test_finish_day_closes_without_confirming_an_incomplete_series(self) -> None:
        source = '''<html><head></head><body><aside class="floatingSessionSummary"><div class="summaryBody" id="summaryBody"><div class="summaryActivityStatus"></div><div class="summaryProgressTrack" id="summaryOverallProgress"></div><ul id="sessionSummaryList"></ul></div></aside><footer class="sessionFooter" aria-label="Acciones del día"><button type="button" id="resetSession">Reiniciar día</button></footer><script>
  const save = () => {
    if (!window.GymratikInstallGate?.isInstalled()) return;
    return Promise.resolve({ source: 'indexeddb' });
  }; const clearPreparationTimers = () => {}; const render = () => {}; const getTimingState = () => state.__timing; const state = { e1s1: true, e1s2: false, __timing: { sessionStartedAt: Date.now() - 60000, exercises: { '1': { seriesStartedAt: Date.now(), restStartedAt: Date.now(), preparationEndsAt: Date.now() + 5000 } } } }; const summaryToggle = null;
  const migrateTimingState = () => {};
  migrateTimingState();
</script></body></html>'''
        result = standardize_weekly_progress_reset(source)
        handler = re.search(r"document\.addEventListener\('click', async event => \{\s*const finishDayButton.*?\n  \}\);", result, re.S)
        self.assertIsNotNone(handler)
        script = f"""
const vm = require('vm'), assert = require('assert'); let clickHandler; let saveAttempts = 0; let rendered = false; let accepted = false;
class Element {{ constructor(target) {{ this.target = target; }} closest(selector) {{ return selector === '#finishDay' ? this.target : null; }} }}
const button = {{ disabled: false, textContent: 'Terminar día', attributes: {{}}, setAttribute(key, value) {{ this.attributes[key] = value; }} }};
const state = {{ e1s1: true, e1s2: false, __timing: {{ sessionStartedAt: Date.now() - 60000, exercises: {{ '1': {{ seriesStartedAt: Date.now(), restStartedAt: Date.now(), preparationEndsAt: Date.now() + 5000 }} }} }} }};
const context = {{ state,
  window: {{ confirm: () => accepted, dispatchEvent() {{}} }}, document: {{ addEventListener(_name, handler) {{ clickHandler = handler; }} }}, Element, Date,
  clearPreparationTimers() {{}}, getTimingState: () => state.__timing, async save() {{ saveAttempts += 1; return saveAttempts === 1 ? undefined : {{ source: 'indexeddb' }}; }}, render() {{ rendered = true; }}, CustomEvent: class CustomEvent {{}} }};
vm.createContext(context); vm.runInContext({json.dumps(handler.group(0))}, context);
(async () => {{ const untouched = JSON.stringify(context.state); await clickHandler({{ target: new Element(button) }}); assert.strictEqual(JSON.stringify(context.state), untouched, 'cancelar no muta el progreso'); accepted = true; await clickHandler({{ target: new Element(button) }}); assert.strictEqual(saveAttempts, 1); assert.strictEqual(button.disabled, false); assert.strictEqual(button.textContent, 'Reintentar guardado'); assert.strictEqual(rendered, false); assert.strictEqual(context.state.e1s1, true); assert.strictEqual(context.state.e1s2, false); assert.strictEqual(context.state.__timing.sessionEndReason, 'partial'); assert.ok(context.state.__timing.sessionEndedAt > 0); assert.strictEqual(context.state.__timing.exercises['1'].seriesStartedAt, 0); assert.strictEqual(context.state.__timing.exercises['1'].restStartedAt, 0); assert.strictEqual(context.state.__timing.exercises['1'].preparationEndsAt, 0); const endedAt = context.state.__timing.sessionEndedAt; await clickHandler({{ target: new Element(button) }}); assert.strictEqual(saveAttempts, 2); assert.strictEqual(context.state.__timing.sessionEndedAt, endedAt); assert.strictEqual(rendered, true); assert.strictEqual(button.disabled, true); assert.strictEqual(button.textContent, 'Día terminado'); console.log(JSON.stringify({{ ok: true }})); }})().catch(error => {{ console.error(error); process.exit(1); }});
"""
        node = subprocess.run(["node", "-e", script], cwd=ROOT, check=False, capture_output=True, text=True)
        self.assertEqual(node.returncode, 0, node.stderr)
        self.assertEqual(json.loads(node.stdout), {"ok": True})

    def test_unscoped_legacy_completion_is_reset_instead_of_adopted_as_current_week(self) -> None:
        source = '''<html><head></head><body><aside class="floatingSessionSummary"><div class="summaryBody" id="summaryBody"><div class="summaryActivityStatus"></div><div class="summaryProgressTrack" id="summaryOverallProgress"></div><ul id="sessionSummaryList"></ul></div></aside><footer class="sessionFooter" aria-label="Acciones del día"><button type="button" id="resetSession">Reiniciar día</button></footer><script>const save = () => {\n    if (!window.GymratikInstallGate?.isInstalled()) return;\n  };\n  const migrateTimingState = () => {\n  };\n  migrateTimingState();\n  document.addEventListener('click', async event => {\n    const resetSessionButton = event.target instanceof Element ? event.target.closest('#resetSession') : null;\n    if (!resetSessionButton) return;\n  });</script></body></html>'''
        result = standardize_weekly_progress_reset(source)
        self.assertNotIn('resetPreviousWeekProgress', result)
        self.assertIn('archiveAndResetRoutine', result)
        self.assertIn('No se pudo archivar el avance', result)
        self.assertEqual(standardize_weekly_progress_reset(result), result)

    def test_resume_boundary_uses_local_date_not_week_marker(self) -> None:
        store = (ROOT / "progress-store.js").read_text(encoding="utf-8")
        self.assertIn("const resumeAnchor = startedAt || nonNegativeNumber(record.updatedAt) || nonNegativeNumber(record.capturedAt);", store)
        self.assertIn("if (resumeAnchor > 0 && !sameLocalDay(resumeAnchor)) return null;", store)

    def test_technique_steps_are_collapsed_in_an_accessible_accordion(self) -> None:
        source = '''<html><head></head><body><article><details class="techAccordion" data-enhancement="technique-accordion-v1"><summary>Guía breve de técnica</summary></details><div class="techSteps"><div class="techStep"><div class="techStepTitle">Ajuste</div><div class="techStepText">Postura estable.</div></div><div class="techStep"><div class="techStepTitle">Ejecución</div><div class="techStepText">Controla el recorrido.</div></div></div></article></body></html>'''
        result = standardize_technique_accordion(source)
        self.assertEqual(result.count('data-enhancement="technique-accordion-v1"'), 1)
        self.assertIn('<summary>Técnica esencial</summary>', result)
        self.assertNotIn('<details class="techAccordion" open', result)
        self.assertEqual(result.count('<div class="techSteps">'), 1)
        accordion = re.search(r'<details class="techAccordion".*?</details>', result, re.S).group(0)
        self.assertIn('<div class="techSteps">', accordion)
        self.assertEqual(standardize_technique_accordion(result), result)

    def test_technique_guidance_uses_three_compact_exercise_specific_cues(self) -> None:
        source = '''<article class="card"><div class="exTitle">JALÓN AL PECHO</div><div class="techSteps"><div class="techStep setup">old setup</div><div class="techStep move">old movement</div><div class="techStep control">old tempo</div><div class="techStep warning">old warning</div></div></article>'''
        result = standardize_technique_guidance(source)
        self.assertEqual(len(TECHNIQUE_CUES), 27)
        self.assertEqual(result.count('class="techStep setup"'), 1)
        self.assertEqual(result.count('class="techStep move"'), 1)
        self.assertEqual(result.count('class="techStep warning"'), 1)
        self.assertNotIn('class="techStep control"', result)
        self.assertIn("Movimiento", result)
        self.assertIn("Lleva los codos hacia abajo", result)
        self.assertEqual(standardize_technique_guidance(result), result)

    def test_summary_navigation_preserves_free_scroll_and_clicks_to_exercise(self) -> None:
        source = '''<html><head></head><body><div class="sessionSummaryList"></div><script>
const focusedIndex = rows.findIndex(row => !row.complete && row.done > 0) >= 0 ? rows.findIndex(row => !row.complete && row.done > 0) : rows.findIndex(row => !row.complete);
if (list) {
    new MutationObserver(scheduleAlignment).observe(list, {childList:true, subtree:true});
    list.addEventListener('click', function(event){
      var button = event.target.closest('.summaryExercise');
      if (!button) return;
      requestedExercise = button.dataset.exercise || '';
      window.setTimeout(scheduleAlignment, 0);
    });
  }
function alignSummary(exerciseNumber){
    list.scrollTop = target.offsetTop;
  }
function scheduleAlignment() {}
</script></body></html>'''
        result = standardize_summary_navigation(source)
        self.assertNotIn('new MutationObserver(scheduleAlignment)', result)
        self.assertIn('window.gymratikFocusedExerciseIndex', result)
        self.assertIn("scrollIntoView({behavior:'smooth', block:'center'})", result)
        self.assertIn('max-height:min(24dvh,168px)', result)
        self.assertIn('#floatingSessionSummary .sessionSummaryList{max-height:150px!important}', result)
        self.assertIn('#floatingSessionSummary .sessionSummaryList{max-height:78px!important', result)
        self.assertIn('@media(max-width:380px) and (max-height:600px){#floatingSessionSummary{max-height:min(38dvh,216px)!important}', result)
        self.assertIn('#floatingSessionSummary .sessionSummaryList{max-height:min(17dvh,96px)!important}', result)
        self.assertIn('width:108px!important;height:108px!important', result)
        uppercase_head = source.replace('</head>', '</HEAD>', 1)
        uppercase_result = standardize_summary_navigation(uppercase_head)
        self.assertIn('data-enhancement="summary-free-navigation-v1"', uppercase_result)
        self.assertIn('@media(max-width:380px) and (max-height:600px){#floatingSessionSummary{max-height:min(38dvh,216px)!important}', uppercase_result)
        self.assertEqual(standardize_summary_navigation(uppercase_result), uppercase_result)

    def test_summary_repaint_preserves_manual_scroll_position(self) -> None:
        source = '''<html><head></head><body><script>
const focusedIndex = activeIndex >= 0 ? activeIndex : selectedIndex >= 0 && selectedIndex < rows.length ? selectedIndex : rows.findIndex(row => !row.complete);
const updateSummary = () => {
    summaryList.replaceChildren();
    exerciseItems.forEach(item => {
      const li = document.createElement('li');
      summaryList.append(li);
    });
  };
</script></body></html>'''

        result = standardize_summary_navigation(source)

        self.assertIn('const summaryScrollTop = summaryList.scrollTop;', result)
        self.assertIn('summaryList.scrollTop = summaryScrollTop;', result)
        self.assertIn('const focusedIndex = selectedIndex >= 0 && selectedIndex < rows.length ? selectedIndex : activeIndex >= 0 ?', result)
        self.assertEqual(standardize_summary_navigation(result), result)
        partially_standardized = source.replace(
            '    summaryList.replaceChildren();',
            '    const summaryScrollTop = summaryList.scrollTop;\n    summaryList.replaceChildren();',
            1,
        )
        self.assertIn('summaryList.scrollTop = summaryScrollTop;', standardize_summary_navigation(partially_standardized))
        crlf_source = partially_standardized.replace('\n', '\r\n')
        self.assertIn('summaryList.scrollTop = summaryScrollTop;\r\n  };', standardize_summary_navigation(crlf_source))

    def test_warmup_media_groups_become_single_active_viewers_with_accessible_choices(self) -> None:
        source = '''<html><head></head><body><article class="warmupStep cardio">
          <div class="warmupMedia warmupMediaStrip" role="list" aria-label="Opciones">
            <div class="warmupVisual"><img class="warmupGif" src="videos/elliptical.gif" alt="Elíptica"><img class="warmupFallback" src="images/elliptical.jpg" hidden><span class="warmupMediaLabel">ELÍPTICA</span></div>
            <div class="warmupVisual"><img class="warmupGif" src="videos/treadmill.gif" alt="Caminadora"><img class="warmupFallback" src="images/treadmill.jpg" hidden><span class="warmupMediaLabel">CAMINADORA</span></div>
          </div>
        </article></body></html>'''

        standardized = standardize_warmup_single_viewers(source)

        self.assertIn('data-enhancement="warmup-single-active-viewer-v1"', standardized)
        self.assertEqual(standardized.count('class="warmupVisual"'), 1)
        self.assertEqual(standardized.count('class="warmupGif"'), 1)
        self.assertEqual(standardized.count('class="warmupMediaChoice"'), 2)
        self.assertIn('aria-pressed="true"', standardized)
        self.assertIn('data-gif-src="videos/treadmill.gif"', standardized)
        self.assertIn('data-poster-src="images/treadmill.jpg"', standardized)
        self.assertEqual(standardize_warmup_single_viewers(standardized), standardized)

    def test_all_canonical_warmup_viewers_keep_one_active_gif_and_local_choices(self) -> None:
        class ViewerInventory(HTMLParser):
            def __init__(self) -> None:
                super().__init__()
                self.groups: list[dict[str, list[dict[str, str]]]] = []
                self.current: dict[str, list[dict[str, str]]] | None = None
                self.depth = 0

            def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
                values = {key: value or "" for key, value in attrs}
                classes = values.get("class", "").split()
                if tag == "div" and "warmupSingleViewer" in classes:
                    self.current = {"gifs": [], "choices": []}
                    self.groups.append(self.current)
                    self.depth = 1
                    return
                if self.current is None:
                    return
                if tag == "div":
                    self.depth += 1
                if tag == "img" and "warmupGif" in classes:
                    self.current["gifs"].append(values)
                elif tag == "button" and "warmupMediaChoice" in classes:
                    self.current["choices"].append(values)

            def handle_endtag(self, tag: str) -> None:
                if self.current is not None and tag == "div":
                    self.depth -= 1
                    if self.depth == 0:
                        self.current = None

        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            inventory = ViewerInventory()
            inventory.feed(source)
            with self.subTest(routine=path.name):
                self.assertEqual(source.count('data-fix="warmup-single-active-viewer-script-v1"'), 1)
                self.assertIn("document.querySelectorAll('.warmupSingleViewer')", source, path.name)
                self.assertNotIn("document.querySelectorAll('.warmupMediaSingleViewer')", source, path.name)
                self.assertTrue(inventory.groups)
                for group in inventory.groups:
                    self.assertEqual(len(group["gifs"]), 1)
                    self.assertGreaterEqual(len(group["choices"]), 2)
                    for choice in group["choices"]:
                        for attr in ("data-gif-src", "data-poster-src"):
                            asset = (path.parent / unquote(choice[attr].split("?", 1)[0])).resolve()
                            self.assertTrue(asset.is_relative_to(ROOT.resolve()))
                            self.assertTrue(asset.is_file(), f"{path.name}: falta el recurso {choice[attr]}")
                        self.assertTrue(choice["data-label"])

    def test_unterminated_progress_style_is_closed_before_the_next_stylesheet(self) -> None:
        malformed = (
            '<head><style data-enhancement="segmented-progress-bars-v1">.progress{color:red}'
            '<style data-enhancement="interaction-feedback-v1">.clear{color:blue}</style></head>'
        )
        repaired = close_unterminated_segmented_progress_style(malformed)
        self.assertIn(
            '.progress{color:red}\n</style>\n<style data-enhancement="interaction-feedback-v1">',
            repaired,
        )
        self.assertEqual(close_unterminated_segmented_progress_style(repaired), repaired)

    def test_series_entry_standardizer_adds_licensed_icons_and_touch_slider_feedback(self) -> None:
        source = """<script>
const performancePanel = document.createElement('div');
const repsTitle = document.createElement('span'); repsTitle.textContent = 'Repeticiones realizadas · opcional'; const repsClear = document.createElement('button');
const loadHead = document.createElement('span'); loadHead.className = 'performanceLoadHead';
    const loadTitle = document.createElement('span'); loadTitle.textContent = 'Carga utilizada (opcional)';
const updateLoadControl = () => {};
loadOutput.textContent = item.performanceLoadSelected ? `${Number.isInteger(value) ? value : value.toFixed(1)} ${item.performanceLoadUnit}` : 'Sin registrar · tocar para añadir'; loadClear.hidden = !item.performanceLoadSelected;
item.performanceRepsOutput.dataset.selected = String(selected); repsClear.hidden = !selected; repsDown.disabled
</script>"""
        standardized = standardize_series_entry_zone(source)
        self.assertIn("createPerformanceIcon('repeat-2')", standardized)
        self.assertIn("createPerformanceIcon('weight')", standardized)
        self.assertIn("const updateRangeFill = input =>", standardized)
        self.assertIn("updateRangeFill(item.performanceReps)", standardized)
        self.assertIn("loadOutput.dataset.selected = String(item.performanceLoadSelected)", standardized)

    def test_standardizer_replaces_img_src_without_overwriting_provenance(self) -> None:
        source = (
            '<img data-original-src="https://shop.lifefitness.com/machine.jpg" '
            'src="https://shop.lifefitness.com/machine.jpg" alt="Máquina">'
        )
        standardized = standardize_offline_image_sources(source)
        self.assertIn('data-original-src="https://shop.lifefitness.com/machine.jpg"', standardized)
        self.assertIn(
            'src="../medios_publicados/ejercicios-compartido/images/0577-T0yTjgW-machine-only.webp"',
            standardized,
        )

    def test_optional_gifs_reveal_packaged_posters_when_offline(self) -> None:
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            with self.subTest(path=path.name):
                self.assertIn(
                    "loadUnitSelect.addEventListener('keydown', event => { if (event.key === 'Enter') event.stopPropagation(); });",
                    source,
                    "Enter en kg/lb no debe propagarse y activar otra acción de la rutina",
                )
                self.assertEqual(source.count('data-fix="offline-optional-gif-fallback-v1"'), 1)
                self.assertIn('.warmupVisual[data-media-state="FALLBACK_STATIC"] .warmupFallback', source)
                self.assertIn('.gifFrame[data-media-state="FALLBACK_STATIC"] .gifFallback', source)
                self.assertIn("document.addEventListener('error', event => revealPoster(event.target), true)", source)
                self.assertIn("fallback.hidden = false", source)

    def test_all_routine_images_are_local_and_packaged(self) -> None:
        class ImageSources(HTMLParser):
            def __init__(self) -> None:
                super().__init__()
                self.sources: list[str] = []

            def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
                if tag.lower() == "img":
                    source = dict(attrs).get("src") or ""
                    if source:
                        self.sources.append(source)

        for path in sorted(CANONICAL.glob("Rutina_Dia_*.html")):
            parser = ImageSources()
            parser.feed(path.read_text(encoding="utf-8"))
            for source in parser.sources:
                with self.subTest(routine=path.name, source=source[:100]):
                    self.assertFalse(source.startswith(("http://", "https://")), "la imagen requiere red")
                    self.assertFalse(source.startswith("data:image/"), "las imágenes canónicas deben ser recursos locales diferibles")
                    asset = (path.parent / unquote(source.split("?", 1)[0])).resolve()
                    self.assertTrue(asset.is_relative_to(ROOT.resolve()), "la imagen sale del repositorio")
                    self.assertTrue(asset.is_file(), f"no existe el recurso empaquetado: {source}")

    def test_day2_matches_its_declared_contract(self) -> None:
        self.assertEqual(
            validate_path(CANONICAL / "Rutina_Dia_2_Pierna_Gluteo_V1.html"), []
        )

    def test_day1_matches_its_declared_contract(self) -> None:
        self.assertEqual(
            validate_path(CANONICAL / "Rutina_Dia_1_Espalda_Biceps_V1.html"), []
        )

    def test_day1_corruption_is_detected(self) -> None:
        source = (CANONICAL / "Rutina_Dia_1_Espalda_Biceps_V1.html").read_text(
            encoding="utf-8"
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "Rutina_Dia_1_Espalda_Biceps_V1.html"
            path.write_text(source.replace('data-exercise="3"', 'data-exercise="5"', 1), encoding="utf-8")
            errors = validate_path(path)
        self.assertTrue(any("secuencia contigua" in error for error in errors))

    def test_day3_matches_its_declared_contract(self) -> None:
        self.assertEqual(
            validate_path(CANONICAL / "Rutina_Dia_3_Pecho_Hombro_Triceps_V1.html"), []
        )

    def test_day4_matches_its_declared_contract(self) -> None:
        self.assertEqual(
            validate_path(CANONICAL / "Rutina_Dia_4_Pierna_Equilibrio_V1.html"), []
        )

    def test_day3_current_exercise_cue_is_detected(self) -> None:
        source = (CANONICAL / "Rutina_Dia_3_Pecho_Hombro_Triceps_V1.html").read_text(
            encoding="utf-8"
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "Rutina_Dia_3_Pecho_Hombro_Triceps_V1.html"
            path.write_text(source.replace('data-next="2"', 'data-next="1"', 1), encoding="utf-8")
            errors = validate_path(path)
        self.assertTrue(any("apunta a 1; se esperaba 2" in error for error in errors))

    def test_day3_does_not_keep_day1_media_repairs(self) -> None:
        source = (CANONICAL / "Rutina_Dia_3_Pecho_Hombro_Triceps_V1.html").read_text(
            encoding="utf-8"
        )
        self.assertNotIn("machineOnlyCurl", source)
        self.assertNotIn("finalAssets", source)
        self.assertNotIn(
            "confirma directamente la identidad de la máquina del gimnasio", source
        )

    def test_canonical_routines_do_not_embed_license_or_attribution_metadata(self) -> None:
        forbidden_markers = (
            '"license":',
            'portraitLicense',
            'portraitCredit',
            'portraitSource',
            'authorContextSource',
            'CANDIDATE_PENDING_LICENSE_REVIEW',
            'sourceUrl:',
            'mediaStatus',
            'motivationSource',
            'gifAttribution',
        )
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            for marker in forbidden_markers:
                with self.subTest(path=path.name, marker=marker):
                    self.assertNotIn(marker, source)

    def test_canonical_routines_show_full_motivational_phrases(self) -> None:
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            match = re.search(r"\.sessionCompletionCopy p\{([^}]*)\}", source)
            self.assertIsNotNone(match, path.name)
            rules = match.group(1)
            self.assertIn("display:block", rules, path.name)
            self.assertIn("overflow:visible", rules, path.name)
            self.assertIn("overflow-wrap:anywhere", rules, path.name)
            self.assertNotIn("-webkit-line-clamp", rules, path.name)

    def test_day1_has_machine_only_reference_and_two_phases_per_exercise(self) -> None:
        source = (CANONICAL / "Rutina_Dia_1_Espalda_Biceps_V1.html").read_text(
            encoding="utf-8"
        )
        self.assertEqual(
            len(re.findall(r'<div[^>]*class="[^"]*machineRefBox[^"]*"', source)),
            7,
        )
        self.assertEqual(source.count('<div class="phaseLabel">Inicio'), 7)
        self.assertEqual(source.count('<div class="phaseLabel">Final'), 7)
        self.assertIn("3025-butterfly-reverse-front.jpg", source)
        self.assertIn("0592-b6hQYMb-machine-only.jpg", source)

    def test_every_exercise_has_a_complete_position_pair_or_explicit_hip_thrust_guide(self) -> None:
        expected_counts = {
            "Rutina_Dia_1_Espalda_Biceps_V1.html": 7,
            "Rutina_Dia_2_Pierna_Gluteo_V1.html": 7,
            "Rutina_Dia_3_Pecho_Hombro_Triceps_V1.html": 7,
            "Rutina_Dia_4_Pierna_Equilibrio_V1.html": 7,
        }
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            cards = re.findall(
                r'<article\b(?=[^>]*\bdata-exercise-index="(\d+)")(?=[^>]*\bdata-media-mode="([^"]+)")[^>]*>(.*?)</article>',
                source,
                re.S,
            )
            with self.subTest(routine=path.name):
                self.assertEqual(len(cards), expected_counts[path.name])
                for index, declared_mode, card in cards:
                    motion_tags = re.findall(r'<img\b[^>]*class="[^"]*routineExerciseGif[^"]*"[^>]*>', card)
                    motion_srcs = [re.search(r'\bsrc="([^"]+)"', tag).group(1).casefold() for tag in motion_tags]
                    expected_mode = "ANIMATED_SVG" if any(src.split("?", 1)[0].endswith(".svg") for src in motion_srcs) else "GIF" if motion_tags else "STATIC_ONLY"
                    self.assertEqual(declared_mode, expected_mode, f"ejercicio {index}")
                    if expected_mode == "STATIC_ONLY":
                        self.assertNotRegex(card, r"GIF LOCAL", f"ejercicio {index} promete un GIF que no contiene")
                    if "class=\"phaseRow hipThrustGuide\"" in card:
                        self.assertIn('class="phaseRow hipThrustGuide"', card)
                        self.assertEqual(card.count('class="hipThrustGuideTitle"'), 3)
                        self.assertNotIn('class="phaseCol"', card)
                        continue
                    self.assertEqual(card.count('class="phaseCol"'), 2, f"ejercicio {index}")
                    self.assertEqual(card.count('class="phaseLabel">Inicio'), 1, f"ejercicio {index}")
                    self.assertEqual(card.count('class="phaseLabel">Final'), 1, f"ejercicio {index}")
                    phase_images = re.findall(r'<div class="phaseCol">.*?</div>\s*</div>', card, re.S)
                    self.assertEqual(len(phase_images), 2, f"ejercicio {index}")
                    self.assertTrue(all(re.search(r'<img\b[^>]*class="[^"]*realphoto[^"]*"', phase) for phase in phase_images), f"ejercicio {index}")
                if path.name == "Rutina_Dia_1_Espalda_Biceps_V1.html":
                    first = next(card for index, _mode, card in cards if index == "1")
                    self.assertIn("0197-qdRxqCj-start.jpg", first)
                    self.assertIn("0197-qdRxqCj-final.jpg", first)
                    self.assertNotIn("0577-T0yTjgW", first)

    def test_day1_row_has_matching_media_and_metrics(self) -> None:
        source = (CANONICAL / "Rutina_Dia_1_Espalda_Biceps_V1.html").read_text(
            encoding="utf-8"
        )
        cards = re.findall(r'<article\b(?=[^>]*data-exercise-index="(\d+)")[^>]*>.*?</article>', source, re.S)
        card = next(card for index, card in re.findall(r'<article\b(?=[^>]*data-exercise-index="(\d+)")[^>]*>(.*?)</article>', source, re.S) if index == "3")
        self.assertIn("▶ VIDEO TÉCNICO · Remo horizontal", card)
        self.assertIn("Jl0r78dnqGU", card)
        self.assertIn("8–12 repeticiones", card)
        self.assertIn("2.25–2.75 min", card)
        self.assertIn("7–9 min", card)

    def test_all_routines_have_explicit_rest_transition_and_alert_contract(self) -> None:
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            self.assertIn("startSeriesButton", source)
            self.assertIn("restPhase", source)
            self.assertIn("restNotifiedAt", source)
            self.assertIn("restReminderNotifiedAt", source)
            self.assertIn("sessionAbandonedAt", source)
            self.assertIn("sendBrowserNotification", source)
            self.assertIn("navigator.vibrate", source)
            self.assertIn("timing.timingVersion = 6", source)

    def test_series_flow_uses_one_button_and_enforces_minimum_rest(self) -> None:
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            with self.subTest(path=path.name):
                self.assertNotIn("className = 'startSeriesButton'", source)
                self.assertIn(
                    "const startSeriesButton = item.tracker.querySelector('.completeSetButton');",
                    source,
                )
                self.assertIn("Completar serie ${nextIndex + 1}", source)
                self.assertIn("Iniciar serie ${nextIndex + 1}", source)
                self.assertIn("Descanso · ${formatElapsed(restRemaining)}", source)
                self.assertIn("mantén 5 s para continuar", source)
                self.assertNotIn("startExerciseButton", source)
                self.assertNotIn("item.startButton", source)
                self.assertIn("beginSeries(item, timestamp)", source)
                self.assertIn("}, 5000);", source)
                self.assertIn(
                    "longPressResetTimer = window.setTimeout(() => { longPressDetected = false; longPressResetTimer = 0; }, 350);",
                    source,
                )
                self.assertIn("window.clearTimeout(longPressResetTimer);", source)
                self.assertIn(
                    "resting && restRemaining > 0",
                    source,
                )
                self.assertIn(
                    "Date.now() - timing.restStartedAt < getRestRecommendation(item).minMs",
                    source,
                )
                self.assertNotRegex(source, r"\bseriesPreparing\b")

    def test_machine_series_rest_countdown_and_floating_activity_indicator(self) -> None:
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            timing_display = source[
                source.index("const renderTimingDisplays = () => {") : source.index(
                    "const PREPARATION_MS = 16000;"
                )
            ]
            complete_button = source[
                source.index("const updateCompleteButton = item => {") : source.index(
                    "const updateSummary = () => {"
                )
            ]
            with self.subTest(path=path.name):
                self.assertIn("const restRemaining = Math.max(0, recommendation.minMs - restElapsed);", timing_display)
                self.assertIn("Descanso restante: <strong>${formatCountdown(restRemaining)}</strong>", timing_display)
                self.assertIn("item.restDisplay.hidden = !restActive", timing_display)
                self.assertIn("if (!row.complete && !root?.sessionEndedAt && timing?.restStartedAt) notifyRestReady(item, timing, restElapsed);", timing_display)
                self.assertIn("Boolean(!row.complete && !root?.sessionEndedAt && timing?.restStartedAt && restRemaining > 0)", timing_display)
                self.assertIn("else { timing.restStartedAt = 0; timing.endedAt = timestamp; const nextExercise = exerciseItems.find(entry => !snapshot(entry).complete); root.interExerciseRest = nextExercise ?", source)
                self.assertIn("row.complete && timing?.startedAt ? timing.startedAt + recordedElapsed : now", timing_display)
                self.assertIn("button.classList.toggle('is-resting', resting && restRemaining > 0)", complete_button)
                self.assertIn("button.classList.toggle('is-series-active', seriesActive && !preparing)", complete_button)
                self.assertIn("summaryButton.classList.toggle('isResting', restActive)", timing_display)
                self.assertIn("summaryButton.classList.toggle('isSeriesActive', seriesActive)", timing_display)
                self.assertIn("`● S${row.done + 1} activa · ${formatElapsed(now - timing.seriesStartedAt)}`", timing_display)
                self.assertIn("item.timerChips = new Map()", timing_display)
                self.assertIn("display.setAttribute('aria-live', 'off')", timing_display)
                self.assertIn("if (chip.parentElement !== display) display.append(chip)", timing_display)
                self.assertIn("item.timingDisplay.prepend(item.preparationIndicator)", source)
                self.assertNotIn("item.timingDisplay.textContent = `⏳ ${label}", source)
                self.assertIn("kind: active ? 'active-set' : 'set'", timing_display)
                self.assertIn("kind: 'active-rest'", timing_display)
                self.assertIn("value: formatElapsed(elapsed), kind: 'active-rest'", timing_display)
                self.assertNotIn("value: `${formatCountdown(restRemaining)} restante`, kind: 'active-rest'", timing_display)
                self.assertIn("item.seriesKeys.forEach((seriesKey, index) =>", timing_display)
                self.assertIn("const setStatus = completed ? 'complete' : active ? 'active' : row.skipped ? 'skipped' : 'pending';", timing_display)
                self.assertIn("kind: active ? 'active-set' : 'set', seriesIndex: index + 1, setStatus", timing_display)
                self.assertIn("chip.dataset.setStatus = entry.setStatus", timing_display)
                self.assertIn("'Sin tiempo' : row.skipped ? 'Omitida' : 'Pendiente'", timing_display)
                self.assertIn("entries.push({ key: `set-${index + 1}`", timing_display)
                self.assertIn('.exerciseTimerChip[data-kind="set"][data-set-status="pending"]', source)
                self.assertIn(".exerciseTimerChip[data-kind=\"active-set\"]::after", source)
                self.assertIn(".exerciseTimerChip[data-kind=\"active-rest\"]::after", source)
                self.assertIn(".exerciseTimerChip[data-kind=\"active-set\"]::before", source)
                self.assertIn("@media(prefers-reduced-motion:reduce){.exerciseTimerChip", source)
                floating_summary = source[
                    source.index('<aside class="floatingSessionSummary"') : source.index("</aside>")
                ]
                self.assertEqual(source.count('<aside class="floatingSessionSummary"'), 1)
                self.assertEqual(floating_summary.count('<button'), 1)
                self.assertIn('id="summaryActivityIcon"', floating_summary)
                self.assertIn('id="summaryHeadline"', floating_summary)
                self.assertEqual(source.count('id="summaryActivityHeadline"'), 1)
                self.assertEqual(source.count('id="summaryActivityStatus"'), 1)
                self.assertEqual(source.count('id="summaryOverallProgress"'), 1)
                self.assertEqual(floating_summary.count('id="summaryActivityMascot"'), 1)
                self.assertIn('id="summaryToggle"', floating_summary[:floating_summary.index('id="summaryBody"')])
                self.assertIn('aria-expanded="false"', floating_summary)
                self.assertRegex(floating_summary, r'<div class="summaryBody" id="summaryBody"[^>]*\shidden(?:\s|>)')
                self.assertIn('class="summaryMascotWrap"', floating_summary[:floating_summary.index('id="summaryBody"')])
                self.assertEqual(floating_summary.count('class="summaryMascotWrap"'), 1)
                self.assertNotIn('id="summaryActivityMascot"', floating_summary[floating_summary.index('id="summaryBody"'):])
                self.assertNotIn('id="summaryActivity"', floating_summary)
                self.assertIn("let currentActivity = null", timing_display)
                self.assertIn("Descanso listo · ${item.title}", timing_display)
                self.assertIn("const transitionRest = root?.interExerciseRest;", timing_display)
                self.assertIn("Descanso entre ejercicios · ${completedExercise?.title", timing_display)
                self.assertIn("${formatElapsed(elapsed)} transcurridos", timing_display)
                self.assertIn("${formatCountdown(remainingMs)} restantes", timing_display)
                self.assertIn("root.interExerciseRest = nextExercise ?", source)
                self.assertIn("if (remaining > 0) return;", source)
                self.assertIn("root.interExerciseRest = null;", source)
                self.assertIn("timing.interExerciseRest = null", source)
                self.assertIn("timing.timingVersion = 6", source)
                self.assertEqual(source.count("const transitionRest = timing.interExerciseRest;"), 1)
                self.assertEqual(source.count("if (timingRoot.interExerciseRest?.fromExerciseIndex === item.index) timingRoot.interExerciseRest = null;"), 2)
                self.assertIn("mantén 5 s para continuar", source)
                self.assertIn("activityButton.classList.toggle('isActive'", timing_display)
                self.assertIn("activityHeadline.textContent = progressText", timing_display)
                self.assertIn("if (compactActivityHeadline) compactActivityHeadline.textContent = activityText", timing_display)
                self.assertIn("kind: 'strength'", timing_display)
                self.assertIn("kind: warmup.phase", timing_display)
                self.assertIn("const mascotMode = displayActivity.kind === 'complete' ? 'celebration' : displayActivity.kind", timing_display)
                self.assertIn("kind: 'complete', label: 'Rutina completada'", timing_display)
                self.assertIn("kind: 'start', label: '¡Rutina iniciada!'", timing_display)
                self.assertIn("document.getElementById('summaryActivityMascot')", timing_display)
                self.assertIn("summaryToggle.getAttribute('aria-expanded') === 'true'", source)
                self.assertIn("mascot.hidden = false", timing_display)
                self.assertIn("neutral-${fallbackState}-still.webp", timing_display)
                self.assertIn("const poseState = ({ start: 'idle', ready: 'ready'", timing_display)
                self.assertIn("states-v1/${mascotVariant}-${poseState}.png", timing_display)
                self.assertIn("${mascotVariant}-activity-${activityMotionState}-50fps.webp", timing_display)
                self.assertIn("const mascotAsset = !document.hidden && !reducedMotion ? mascotActivityGif : mascotStillAsset", timing_display)
                self.assertIn("mascot.classList.toggle('hasActivityMotion'", timing_display)
                self.assertIn("mascot.dataset.poseState = poseState", timing_display)
                self.assertIn("mascot.dataset.motion = document.hidden ? 'paused' : mascotMode", timing_display)
                summary_style_source = re.search(r'<style data-fix="rest-countdown-activity-v1">.*?</style>', source, re.S).group(0)
                self.assertIn("#summaryActivityMascot{position:relative;z-index:1;display:block;width:calc(100% - 4px);height:calc(100% - 4px)", summary_style_source)
                self.assertIn("width:clamp(108px,29vw,118px)", summary_style_source)
                self.assertIn("width:112px;height:112px", summary_style_source)
                self.assertIn("width:108px;height:108px", summary_style_source)
                self.assertIn("clamp(104px,29vw,118px)", summary_style_source)
                self.assertIn("overflow:visible!important;display:flex!important", summary_style_source)
                self.assertNotIn("mascot.removeAttribute('src')", timing_display)
                self.assertIn("document.addEventListener('visibilitychange', syncTimingInterval", source)
                self.assertIn("window.clearInterval(timingInterval)", source)
                self.assertIn("mascotCardioCadence", summary_style_source)
                self.assertIn("mascotStrengthEffort", summary_style_source)
                self.assertIn("mascotIdleBreath", summary_style_source)
                self.assertIn("#summaryActivityMascot.hasActivityMotion[data-motion]{animation:none!important}", summary_style_source)
                self.assertIn("mascotApprovalCelebrate", summary_style_source)
                self.assertIn("mascotRecoveryBreath", summary_style_source)
                self.assertIn("mascotWarmupFlow", summary_style_source)
                self.assertIn("mascotPreparationBrace", summary_style_source)
                self.assertIn(".summaryMascotWrap{position:absolute!important", summary_style_source)
                self.assertIn("@keyframes mascotEffortAura", summary_style_source)
                self.assertIn("@keyframes mascotRecoveryAura", summary_style_source)
                self.assertIn("translateY(-9px)", summary_style_source)
                self.assertNotIn("25fps.gif", timing_display)
                self.assertIn('data-enhancement="compact-routine-metrics-v1"', source)
                self.assertIn('data-enhancement="approval-toast-mascot-v1"', source)
                self.assertIn("if (longPressTimer) { window.clearTimeout(longPressTimer); longPressTimer = 0; }", source)
                self.assertIn("longPressDetected = false;\n      startSeriesButton.style.setProperty('--hold-progress', '0%');", source)
                self.assertNotIn("timing.seriesStartedAt || longPressTimer) return;", source)
                self.assertIn("window.TrainingProgressStore?.getProfile?.().then(updateActivityMascotProfile)", source)
                self.assertIn("activityStatus.classList.toggle('isIdle', ['start', 'ready', 'complete'].includes(displayActivity.kind))", timing_display)
                self.assertIn("overallProgress.setAttribute('aria-valuenow', String(doneSeries))", timing_display)
                summary_style = re.search(
                    r'<style data-fix="rest-countdown-activity-v1">.*?</style>', source, re.S
                )
                self.assertIsNotNone(summary_style)
                self.assertIn(".summaryToggle.isResting", summary_style.group(0))
                self.assertIn(".summaryToggle.isActive", summary_style.group(0))
                self.assertNotIn(".summaryActivity{", summary_style.group(0))
                self.assertIn(".summaryExercise.isSeriesActive .summaryExerciseState", summary_style.group(0))
                self.assertIn("button.completeSetButton.is-resting", summary_style.group(0))
                self.assertIn("animation:restSlowPulse .65s ease-out 1 both", summary_style.group(0))
                self.assertIn("animation:activityFastPulse .65s ease-out 1 both", summary_style.group(0))
                self.assertIn(".exerciseTracker:has(.completeSetButton.is-series-active) .seriesProgressSegment.is-current", summary_style.group(0))
                self.assertIn("#summaryActivityHeadline", summary_style.group(0))
                self.assertIn("#floatingSessionSummary{position:fixed!important", summary_style.group(0))
                self.assertIn("max-height:min(44dvh,400px)", summary_style.group(0))
                self.assertIn("max-height:min(28dvh,180px)", summary_style.group(0))
                self.assertIn("max-height:min(62dvh,380px)", summary_style.group(0))
                self.assertIn("max-height:min(58dvh,380px)", summary_style.group(0))
                self.assertIn('#summaryToggle[aria-expanded="true"] #summaryActivityHeadline{display:block!important', summary_style.group(0))
                self.assertIn('#summaryToggle[aria-expanded="true"] + #summaryBody .summaryActivityStatus{position:absolute!important', summary_style.group(0))
                self.assertIn('#summaryToggle[aria-expanded="true"] + #summaryBody .summaryTotals{display:none!important}', summary_style.group(0))
                self.assertIn("max-height:min(62.5dvh,225px)", summary_style.group(0))
                self.assertIn("max-height:min(24dvh,90px)", summary_style.group(0))
                self.assertIn(".summaryTotals span{min-height:20px!important", summary_style.group(0))
                self.assertIn(".summaryExercise::after", summary_style.group(0))
                self.assertIn(".summaryExercise::before,.summaryExercise::after", summary_style.group(0))
                self.assertIn("transform:scaleX(var(--summary-progress,0))", summary_style.group(0))
                self.assertIn(".summaryExercise.isSeriesActive::after", summary_style.group(0))
                self.assertIn("white-space:nowrap!important;display:block!important", summary_style.group(0))
                self.assertIn(".summaryExercise.isSeriesActive::after,button.completeSetButton", summary_style.group(0))
                self.assertIn(".summaryProgressTrack>span", summary_style.group(0))
                self.assertIn(".summaryActivityStatus.isIdle .summaryActivityIndicator{background:#82aebb;animation:none}", summary_style.group(0))
                self.assertIn(".seriesProgressSegment.is-current.is-resting", summary_style.group(0))
                self.assertIn("@keyframes activityFillGlow", summary_style.group(0))
                self.assertNotIn("@keyframes progressActivityFill", summary_style.group(0))
                self.assertIn("repsRequired.textContent = 'Requerido'", source)
                self.assertIn("loadRequired.textContent = 'Requerida'", source)
                self.assertNotIn("repsOptional", source)
                self.assertNotIn("loadOptional", source)
                self.assertIn("Registra repeticiones y carga para completar", source)
                self.assertNotRegex(summary_style.group(0), r"@keyframes activityFillGlow\s*\{[^}]*transform\s*:")
                self.assertIn("@media(prefers-reduced-motion:reduce)", summary_style.group(0))

    def test_repetition_selector_uses_exercise_range_plus_four_without_defaulting(self) -> None:
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            control = source[
                source.index("const repsTitle"):source.index("const loadLabel")
            ]
            reps_logic = source[
                source.index("const renderPerformanceReps"):source.index(
                    "item.performanceLoad.addEventListener", source.index("const renderPerformanceReps")
                )
            ]
            with self.subTest(path=path.name):
                self.assertIn("repsInput.min = String(Math.max(1, item.repMinimum - 3))", source)
                self.assertIn("repsInput.max = String(item.repMaximum + 4)", source)
                self.assertIn("repsInput.dataset.selected = 'false'", source)
                self.assertIn("item.performanceReps.dataset.selected === 'true'", source)
                self.assertIn("reps <= item.repMaximum + 4", source)
                self.assertIn("performanceRepsNudge", control)
                self.assertIn("repsLabelText.textContent = 'Repeticiones'", source)
                self.assertIn("repsHeading.append(repsTitle);", control)
                self.assertIn("repsActions.className = 'performanceRepsActions'", control)
                self.assertIn("repsLabel.append(repsHeading, repsControl, repsInput, repsActions)", source)
                self.assertNotIn("repsHeading.append(repsTitle, repsClear)", source)
                self.assertIn(".performanceRepsActions{display:flex;justify-content:flex-end", source)
                self.assertIn("createPerformanceIcon('repeat-2')", source)
                self.assertIn("const repFeedbackZone = value =>", source)
                self.assertIn("data-zone=\"below\"", source)
                self.assertIn("const loadProfiles = [", source)
                self.assertIn("if (!loadProfileBase) throw new Error(`Falta un perfil de carga revisado para: ${item.title}`)", source)
                self.assertIn("dataset.maxKg = String(item.performanceLoadProfile.maxKg)", source)
                self.assertIn("Elige ${minPossible}–${maxPossible}; objetivo ${item.repMinimum}–${item.repMaximum}", reps_logic)
                self.assertIn("repsClear.addEventListener('click'", source)
                self.assertIn("aria-live', 'polite", source)
                self.assertIn("Math.min(item.repMaximum + 4", reps_logic)
                self.assertIn("Math.max(item.repMinimum", reps_logic)
                self.assertIn("savePerformanceDraft()", reps_logic)
                self.assertIn("data-enhancement=\"interaction-feedback-v1\"", source)
                self.assertIn("performanceClear", source)
                self.assertIn("loadClear.addEventListener('click'", source)
                self.assertIn("loadLabelText.textContent = 'Carga'", source)
                self.assertIn("createPerformanceIcon('weight')", source)
                self.assertIn("await confirmMissingPerformance(missingPerformance)", source)
                self.assertIn("Guardar sin estos datos", source)
                self.assertIn("reps: repsSelected ? reps : null", source)
                self.assertIn("durationMs: Math.min(MAX_TIMING_MS", source)
                self.assertIn("item.performanceRepsClear.hidden = true", source)
                self.assertNotIn("repsClear.hidden = true; updateRangeFill", source)
                self.assertEqual(source.count("repsClear.addEventListener('click'"), 1)
                self.assertEqual(source.count("loadClear.addEventListener('click'"), 1)
                self.assertEqual(source.count("const activeRest = Boolean("), 1)
                self.assertIn("button:not(:disabled):active", source)
                self.assertNotIn("Number(item.performanceReps.value) > 0 ?", source)

    def test_mobile_prescription_metrics_fill_available_width_on_every_day(self) -> None:
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            with self.subTest(routine=path.name):
                source = path.read_text(encoding="utf-8")
                style_match = re.search(
                    r'<style data-enhancement="uniform-mobile-exercise-layout-v1">(.*?)</style>',
                    source,
                    re.S,
                )
                self.assertIsNotNone(style_match)
                style = style_match.group(1)
                self.assertIn("main.cards article.card>.coach>.metrics{align-self:stretch!important;width:100%!important;max-width:100%!important;", style)
                self.assertIn("grid-template-columns:repeat(auto-fit,minmax(min(100%,9rem),1fr))!important", style)

    def test_floating_mascot_is_larger_and_has_no_square_frame_on_every_day(self) -> None:
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            with self.subTest(routine=path.name):
                source = path.read_text(encoding="utf-8")
                style_match = re.search(
                    r'<style data-enhancement="uniform-mobile-exercise-layout-v1">(.*?)</style>',
                    source,
                    re.S,
                )
                self.assertIsNotNone(style_match)
                style = style_match.group(1)
                self.assertIn("width:clamp(108px,29vw,118px)!important;height:clamp(108px,29vw,118px)!important", style)
                self.assertIn("width:calc(100% - 4px)!important;height:calc(100% - 4px)!important", style)
                self.assertIn("border:0!important;border-radius:0!important;background:transparent!important;box-shadow:none!important", style)
                self.assertIn("width:112px!important;height:112px!important", style)
                self.assertIn("width:108px!important;height:108px!important", style)
                self.assertIn("width:76px!important;height:76px!important", style)
                self.assertIn("width:74px!important;height:74px!important", style)
                for activity in ("start", "ready", "rest", "preparing", "approximation", "strength", "cardio", "mobility", "complete"):
                    self.assertIn(f'#summaryToggle[data-activity="{activity}"]::after', style)
                self.assertIn("activityButton.dataset.activity = displayActivity.kind;", source)
                self.assertIn("activityButton.classList.toggle('isReady', displayActivity.kind === 'ready');", source)
                self.assertIn("activityButton.classList.toggle('isWaiting', displayActivity.kind === 'start');", source)
                self.assertIn("@media(prefers-reduced-motion:reduce){#summaryToggle::after", style)

    def test_all_26_exercises_have_explicit_orientative_load_profiles(self) -> None:
        source = (ROOT / "scripts" / "standardize_muscle_visuals.py").read_text(encoding="utf-8")
        profile_start = source.index("    load_profile_block = \"\"\"")
        profile_end = source.index('"""', profile_start + len('    load_profile_block = """'))
        profile_block = source[profile_start:profile_end]
        profile_rows = re.findall(r"\[/\^(.+?)/, \{ referenceKg: ([0-9.]+), stepKg: ([0-9.]+),", profile_block)
        patterns = [re.compile(pattern.removesuffix("$"), re.I) for pattern, _reference, _step in profile_rows]
        self.assertEqual(len(profile_rows), 26)
        for _pattern, reference, _step in profile_rows:
            center = float(reference)
            capture_min = max(0, center - 150)
            capture_max = center + 150
            self.assertGreaterEqual(capture_min, 0)
            self.assertAlmostEqual(capture_max - center, 150)
            self.assertAlmostEqual(center - capture_min, min(150, center))
        self.assertIn("minKg: Math.max(0, loadProfileBase.referenceKg - 150)", profile_block)
        self.assertIn("maxKg: loadProfileBase.referenceKg + 150", profile_block)
        self.assertIn("guideMinKg: loadProfileBase.referenceKg * 0.75", profile_block)
        self.assertIn("guideMaxKg: loadProfileBase.referenceKg * 1.25", profile_block)
        self.assertIn("intervalo de captura orientativo ±150 kg", profile_block)
        self.assertIn("estimación orientativa ±25%", profile_block)
        exercise_count = 0
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            html = path.read_text(encoding="utf-8")
            titles = re.findall(r'<div class="exTitle">([^<]+)</div>', html)
            exercise_count += len(titles)
            self.assertEqual(html.count("const loadProfiles = ["), 1, path.name)
            for title in titles:
                with self.subTest(day=path.name, exercise=title):
                    self.assertEqual(sum(bool(pattern.search(title.lower())) for pattern in patterns), 1)
        self.assertEqual(exercise_count, 28)
        self.assertIn("{ referenceKg: 50, stepKg: 2.5, label: 'barra libre · peso total con barra", profile_block)
        self.assertIn("/^curl de bíceps sentado en máquina$/, { referenceKg: 25, stepKg: 5, discreteStepKg: true, label: 'curl alterno Panatta · pila selectorizada en kg · incrementos de 5 kg' }", profile_block)
        self.assertIn("{ referenceKg: 30, stepKg: 2.5, label: 'curl femoral", profile_block)
        self.assertNotIn("maxKg: 250", profile_block)
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            html = path.read_text(encoding="utf-8")
            self.assertEqual(html.count("const loadMath = {"), 1, path.name)
            self.assertIn("const { min: profileMin, max: profileMax, step: unitStep } = loadMath.bounds(item.performanceLoadProfile, unit)", html)
            self.assertIn("item.performanceLoadExact = entered", html)
            self.assertNotIn("item.performanceLoadExact = loadMath.toDisplay(loadMath.normalizeKg(loadMath.toKg(entered", html)
            self.assertIn("const kilograms = item.platePickerExactLoadKg != null ? Number(item.platePickerExactLoadKg) : loadMath.toKg(currentLoad, previousUnit)", html)
            self.assertNotIn("loadKg: loadSelected ? loadMath.normalizeKg(loadMath.toKg(load, item.performanceLoadUnit), item.performanceLoadProfile)", html)
            self.assertIn("loadUnit: warmupLoadUnit, loadKg: loadSelected ? warmupLoadKg : null", html)
            self.assertIn("loadUnit, loadKg: loadSelected ? loadKg : null", html)
            self.assertIn("const loadKg = load === null ? null : loadUnit === 'lb' ? load * 0.45359237 : load;", html)
            self.assertIn("const updateLoadControl = () => {", html)
            self.assertIn("loadInput.min = String(profileMin); loadInput.max = String(profileMax);", html)
            self.assertIn("savedLoadKg >= item.performanceLoadProfile.minKg && savedLoadKg <= item.performanceLoadProfile.maxKg", html)
            self.assertIn("historyLoadIsValid(record)", html)
            self.assertIn("Number.isFinite(kg) && kg >= item.performanceLoadProfile.minKg && kg <= item.performanceLoadProfile.maxKg", html)
            self.assertIn("item.performanceLoadSelected = Number.isFinite(entered); updateLoadControl(); savePerformanceDraft();", html)
            self.assertIn("warmupLast.hidden = false", html)
            self.assertIn("normalLast.textContent = Number.isFinite(kg)", html)
            self.assertIn("platePickerAppliedPiece", html)
            self.assertIn("state.__platePickerComposition[plateStateKey()] = Object.fromEntries(platePickerCounts)", html)
            self.assertIn("loadLabel.append(platePickerToggle,platePickerApplied)", html)
            self.assertEqual(html.count("const platePickerToggle = document.createElement('button')"), 1)
            self.assertEqual(html.count("const renderAppliedPlates = () =>"), 1)
            self.assertIn("loadInput.step = 'any'", html)
            self.assertIn("const restKind = transitionRemaining > 0 ? 'transition' : seriesRemaining > 0 ? 'series' : '';", html)
            self.assertIn("if (restKind === 'transition') {", html)
            self.assertNotIn("const unitStep = pounds ? 5", html)
            self.assertNotIn("Number(record.load)}${record.loadUnit", html)

    def test_suspicious_load_confirmation_is_shared_and_blocks_save_until_confirmed(self) -> None:
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            with self.subTest(routine=path.name):
                source = path.read_text(encoding="utf-8")
                self.assertEqual(source.count("const confirmSuspiciousLoad = async item =>"), 1)
                self.assertEqual(source.count("await confirmSuspiciousLoad(item)"), 2)
                self.assertIn("enteredKg >= baselineKg * 2", source)
                self.assertIn("¿Estás seguro de que son ${formatted} kg y no ${formatted} lb?", source)
                self.assertIn('value="cancel">Revisar peso</button>', source)
                self.assertIn('value="continue">Sí, registrar</button>', source)
                self.assertLess(source.index("await confirmSuspiciousLoad(item)"), source.index("state[nextKey] === true"))

    def test_machine_load_conversion_keeps_real_stack_steps_and_saved_kilograms(self) -> None:
        source = (CANONICAL / "Rutina_Dia_1_Espalda_Biceps_V1.html").read_text(encoding="utf-8")
        helper = re.search(r"const loadMath = (\{.*?\n    \});", source, re.S)
        self.assertIsNotNone(helper)
        script = f"""
const assert = require('assert');
const loadMath = {helper.group(1)};
const panatta = {{ stepKg: 5, discreteStepKg: true, minKg: 0, maxKg: 175 }};
const kg = loadMath.bounds(panatta, 'kg');
const lb = loadMath.bounds(panatta, 'lb');
assert.deepStrictEqual(kg, {{ min: 0, max: 175, step: 5, factor: 1 }});
assert.ok(Math.abs(lb.min - 0) < 1e-8);
assert.ok(Math.abs(lb.max - (175 / 0.45359237)) < 1e-8);
assert.ok(Math.abs(lb.step - 11.0231131092) < 1e-8);
const selectedLb = loadMath.toDisplay(30, 'lb');
assert.ok(Math.abs(loadMath.toKg(selectedLb, 'lb') - 30) < 0.001);
assert.strictEqual(loadMath.normalizeKg(loadMath.toKg(154.802004495799, 'lb'), panatta), 70);
assert.strictEqual(loadMath.normalizeKg(30.4, panatta), 30);
assert.strictEqual(loadMath.normalizeKg(19.23, {{ stepKg: 2.5, minKg: 0, maxKg: 50 }}), 19.2);
console.log(JSON.stringify({{ savedLoadKg: loadMath.normalizeKg(loadMath.toKg(selectedLb, 'lb'), panatta), labelLb: selectedLb.toFixed(2) }}));
"""
        result = subprocess.run(["node", "-e", script], cwd=ROOT, capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"savedLoadKg": 30, "labelLb": "66.14"})

    def test_orientative_load_range_is_150kg_each_side_and_corrupt_values_cannot_expand_slider(self) -> None:
        source = (CANONICAL / "Rutina_Dia_1_Espalda_Biceps_V1.html").read_text(encoding="utf-8")
        helper = re.search(r"const loadMath = (\{.*?\n    \});", source, re.S)
        self.assertIsNotNone(helper)
        profile_start = source.index("    const loadProfiles = [")
        profile_end = source.index("    ];", profile_start)
        profile_block = source[profile_start:profile_end]
        profiles = [
            {"referenceKg": float(reference), "stepKg": float(step), "discreteStepKg": "discreteStepKg: true" in details}
            for _pattern, reference, step, details in re.findall(
                r"\[/\^(.+?)/, \{ referenceKg: ([0-9.]+), stepKg: ([0-9.]+),([^\n]*)",
                profile_block,
            )
        ]
        self.assertEqual(len(profiles), 26)
        profile_json = json.dumps(profiles)
        script = f"""
const assert = require('assert');
const loadMath = {helper.group(1)};
const profiles = {profile_json};
for (const base of profiles) {{
  const profile = {{...base,minKg:Math.max(0,base.referenceKg-150),maxKg:base.referenceKg+150}};
  for (const unit of ['kg','lb']) {{
    const bounds = loadMath.bounds(profile,unit);
    const factor = unit === 'lb' ? 1/0.45359237 : 1;
    const step = base.stepKg;
    const expectedMinKg = profile.minKg;
    const expectedMaxKg = profile.maxKg;
    assert.ok(Math.abs(bounds.min-expectedMinKg*factor)<1e-8);
    assert.ok(Math.abs(bounds.max-expectedMaxKg*factor)<1e-8);
    assert.ok(Math.abs(bounds.step-step*factor)<1e-8);
    assert.ok(bounds.min>=0);
    assert.strictEqual(loadMath.normalizeKg(6.377053202642387e25,profile),profile.maxKg);
    assert.strictEqual(loadMath.normalizeKg(-1e20,profile),profile.minKg);
  }}
}}
console.log(JSON.stringify({{profiles:profiles.length,units:2}}));
"""
        result = subprocess.run(["node", "-e", script], cwd=ROOT, capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"profiles": 26, "units": 2})
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            html = path.read_text(encoding="utf-8")
            with self.subTest(routine=path.name):
                start = html.index("item.performanceLoad.addEventListener('input'")
                end = html.index("loadClear.addEventListener('click'", start)
                handler = html[start:end]
                self.assertIn("updateLoadControl()", handler)
                self.assertNotIn("loadInput.max =", handler)
                self.assertNotIn("Math.max(profileMax", html)

    def test_all_routines_use_persistent_sixteen_second_preparation_before_timing(self) -> None:
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            with self.subTest(path=path.name):
                self.assertEqual(source.count("const PREPARATION_MS = 16000;"), 1)
                self.assertIn("warmup.phase = 'preparing'", source)
                self.assertIn("warmup.preparationEndsAt = warmupPreparationEndsAt", source)
                self.assertIn("timing.preparationEndsAt = endsAt", source)
                self.assertIn("timing.preparationKind = kind", source)
                self.assertIn("const finishExercisePreparation = (item, kind) =>", source)
                self.assertIn("startSeriesPreparation(item, 'approximation')", source)
                self.assertIn("timing.warmupStartedAt = timestamp", source)
                self.assertIn("preparationKind === 'approximation' ? 'approximation' : 'series'", source)
                self.assertIn("if (!Number(getExerciseTiming(item).warmupStartedAt)) return", source)
                self.assertIn("if (restoredWarmup.phase === 'preparing')", source)
                self.assertIn("Omitir ejercicio · mantén 10 s", source)
                self.assertIn("setTimeout(() => { skipHoldTimer = 0", source)
                self.assertIn("loadOutput.addEventListener('click'", source)
                self.assertIn("performanceLoadDirect", source)
                self.assertIn("--hold-progress", source)
                self.assertIn("root.sessionStartedAt = timestamp", source)
                self.assertIn("startSeriesPreparation(item);", source)
                self.assertIn(
                    "const startTiming = (item, timestamp = Date.now(), startSeries = false)",
                    source,
                )
                self.assertIn("startTiming(item, timestamp, true)", source)
                self.assertIn("clearPreparationTimers();", source)
                self.assertEqual(
                    source.count("sendBrowserNotification('Descanso listo'"), 1
                )
                self.assertNotIn(
                    "const preparing = isSeriesPreparing(item); if (preparing) "
                    "{ renderPreparationDisplay(item); if (item.restDisplay) item.restDisplay.hidden = true; return; } "
                    "const preparing = isSeriesPreparing(item);",
                    source,
                )
                self.assertIn('data-enhancement="uniform-mobile-exercise-layout-v1"', source)
                self.assertIn("main.cards article.card>.meta{display:flex!important", source)
                self.assertIn("main.cards article.card>.visual{display:block!important;flex:0 0 auto!important;order:2!important", source)
                self.assertIn("main.cards article.card>.coach{display:flex!important", source)

    def test_mobile_exercise_layout_is_identical_across_all_routines(self) -> None:
        layout_styles = []
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            match = re.search(
                r'<style data-enhancement="uniform-mobile-exercise-layout-v1">.*?</style>',
                source,
                flags=re.S,
            )
            with self.subTest(path=path.name):
                self.assertIsNotNone(match, "la rutina debe usar la hoja común móvil")
                layout_styles.append(match.group(0))
                cards = cards_of(source)
                self.assertTrue(cards)
                for index, card in enumerate(cards, 1):
                    with self.subTest(path=path.name, exercise=index):
                        sections = [card.find(f'class="{section}"') for section in ('meta', 'visual', 'coach')]
                        self.assertTrue(all(position >= 0 for position in sections))
                        self.assertEqual(sections, sorted(sections), "encabezado, referencia y prescripción deben conservar el orden común")
        self.assertEqual(len(set(layout_styles)), 1, "los cuatro días deben compartir exactamente el mismo layout móvil")

    def test_every_exercise_keeps_one_ordered_control_and_technique_section_inside_its_coach(self) -> None:
        coach_open = re.compile(r'<div\b(?=[^>]*\bclass=["\'][^"\']*\bcoach\b)[^>]*>', re.I)
        tracker_open = re.compile(r'<div\b(?=[^>]*\bclass=["\'][^"\']*\bexerciseTracker\b)[^>]*>', re.I)
        technique_open = re.compile(r'<details\b(?=[^>]*\bclass=["\'][^"\']*\btechAccordion\b)[^>]*>', re.I)
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            original = path.read_text(encoding="utf-8")
            source = normalize_exercise_section_layout(original)
            self.assertEqual(normalize_exercise_section_layout(source), source, path.name)
            for card in cards_of(source):
                if 'data-exercise-index=' not in card:
                    continue
                index = re.search(r'data-exercise-index=["\'](\d+)', card).group(1)
                coach = coach_open.search(card)
                trackers = list(tracker_open.finditer(card))
                techniques = list(technique_open.finditer(card))
                with self.subTest(path=path.name, exercise=index):
                    self.assertIsNotNone(coach)
                    for section in ('meta', 'visual'):
                        self.assertEqual(card.count(f'class="{section}"'), 1)
                    self.assertEqual(card.count('class="coach"'), 1)
                    self.assertEqual(len(trackers), 1)
                    self.assertEqual(len(techniques), 1)
                    coach_end = close_div_offset(card, coach.end())
                    self.assertTrue(coach.end() < trackers[0].start() < coach_end)
                    self.assertTrue(coach.end() < techniques[0].start() < coach_end)
                    self.assertLess(trackers[0].start(), techniques[0].start())

    def test_all_routines_expose_direct_decimal_load_entry_and_hold_feedback(self) -> None:
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            with self.subTest(path=path.name):
                self.assertIn("loadOutput.addEventListener('click'", source)
                self.assertIn("editor.step = 'any'", source)
                self.assertIn("entered <= Number(loadInput.max)", source)
                self.assertIn("item.performanceLoadExact = entered; item.performanceLoadSelected = true", source)
                self.assertIn("load: item.performanceLoadSelected ? String(item.performanceLoadExact) : ''", source)
                self.assertIn("loadSelected: item.performanceLoadSelected", source)
                self.assertIn("item.tracker.append(performancePanel)", source)
                self.assertIn("item.performanceLoadSelected && Number.isFinite(loadValue)", source)
                self.assertIn("queueMicrotask(() => finish(true))", source)
                self.assertIn("startSeriesButton.style.setProperty('--hold-progress', '100%')", source)
                self.assertIn("--hold-progress", source)
                self.assertIn("}, 10000);", source)
                self.assertIn("state.__skippedExercises[key] = true", source)
                self.assertIn("row.skipped ? '↷ Omitido'", source)

    def test_hold_progress_style_is_shared_and_survives_button_state_backgrounds(self) -> None:
        expected_css = re.search(r"<style[^>]*>(.*?)</style>", REST_COUNTDOWN_STYLE, re.S).group(1)
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            shared_blocks = re.findall(r'<style data-fix="rest-countdown-activity-v1">(.*?)</style>', source, re.S)
            with self.subTest(path=path.name):
                self.assertTrue(shared_blocks, "falta la fuente compartida del feedback")
                self.assertTrue(all(block == expected_css for block in shared_blocks))
                self.assertIn(".exerciseTracker button.completeSetButton.is-holding", expected_css)
                self.assertIn(".exerciseTracker button.skipExerciseButton.is-holding", expected_css)
                self.assertIn(".warmupTrackerActions button.skipExerciseButton.is-holding", expected_css)
                self.assertIn(".exerciseTrackerExerciseName", expected_css)
                self.assertIn("background-size:var(--hold-progress,0%) 100%,100% 100%", expected_css)
                self.assertIn("transition:background-size 5s linear", expected_css)
                self.assertIn("transition:background-size 10s linear", expected_css)
                self.assertIn("@keyframes holdPressPulse", expected_css)
                self.assertIn("@media(prefers-reduced-motion:reduce){.exerciseTracker button.completeSetButton.is-holding", expected_css)
                self.assertIn(".warmupTrackerActions button.skipExerciseButton.is-holding{animation:none}", expected_css)
                self.assertIn('.exerciseTracker .machinePendingToggle[aria-pressed="true"]', expected_css)
                self.assertIn("animation:machineWaitingPulse .65s ease-out 1 both", expected_css)
                self.assertIn("@keyframes machineWaitingPulse", expected_css)
                self.assertIn("@media(prefers-reduced-motion:reduce){.exerciseTracker .machinePendingToggle[aria-pressed=\"true\"]{animation:none}}", expected_css)
                self.assertIn("event?.type === 'pointerleave' && skipHoldPointerType === 'touch' && skipHoldTimer", source)
                self.assertIn("event.type === 'pointerleave' && longPressPointerType === 'touch' && longPressTimer", source)
                hover = re.search(r"\.exerciseTracker \.skipExerciseButton:hover[^{}]*\{([^}]*)\}", expected_css).group(1)
                self.assertIn("background-color:", hover)
                self.assertNotRegex(hover, r"(?<!-)background:")

    def test_active_exercise_switch_decision_is_shared_across_all_days(self) -> None:
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            with self.subTest(path=path.name):
                self.assertIn("const resolveActiveExerciseBeforeStart = nextItem =>", source)
                self.assertIn("resolveActiveExerciseBeforeStart(item);", source)
                self.assertIn("Las series completadas se conservan.", source)
                self.assertIn("timing.seriesStartedAt = 0;", source)
                self.assertIn("if (markBusy) state[previous.pendingKey] = true;", source)
                self.assertIn("window.gymratikSyncOccupiedCard?.", source)
                self.assertIn("skipExerciseButton.classList.add('is-holding'); void skipExerciseButton.offsetWidth; requestAnimationFrame(() => skipExerciseButton.style.setProperty('--hold-progress', '100%'));", source)
                self.assertIn("startSeriesButton.classList.add('is-holding');\n      void startSeriesButton.offsetWidth;\n      requestAnimationFrame(() => startSeriesButton.style.setProperty('--hold-progress', '100%'));", source)
                self.assertIn("const setPerformanceLoadMode = isWarmup =>", source)
                self.assertIn("item.setPerformanceLoadMode = setPerformanceLoadMode;", source)
                self.assertIn("loadLabelText.dataset.loadMode = nextMode ? 'approximation' : 'normal';", source)

    def test_saved_load_is_restored_and_completed_exercise_inputs_are_locked(self) -> None:
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            with self.subTest(path=path.name):
                self.assertIn("const latestLoadRecord = item.performanceHistory.flatMap", source)
                self.assertIn("record.loadSelected !== false && record.load !== null && record.load !== undefined && String(record.load).trim() !== ''", source)
                self.assertIn("!savedDraft && !item.performanceLoadSelected && !isExerciseStarted(item)", source)
                self.assertIn("item.performanceLoadExact = restored; item.performanceLoad.value = String(restored); item.performanceLoadSelected = true", source)
                self.assertIn("item.previousLoadKg = storedKg", source)
                self.assertIn("performancePanel.setAttribute('aria-disabled', String(completed))", source)
                self.assertIn("performancePanel.querySelectorAll('input, select, button').forEach(control => { control.disabled = completed; })", source)
                self.assertIn("gymratik:weight-change", source)
                self.assertIn("direction: 'up'", source)
                self.assertIn("direction: 'down'", source)
                self.assertIn("¡Carga aumentada en ${detail.title}!", source)
                self.assertIn("Buen ajuste en ${detail.title}", source)

    def test_every_exercise_shows_only_range_valid_historical_max_and_series_metrics(self) -> None:
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            with self.subTest(path=path.name):
                self.assertIn("Máximo histórico válido", source)
                self.assertIn("exerciseHistorySummary", source)
                self.assertIn("item.renderExerciseHistory = () =>", source)
                self.assertIn("Number.isFinite(kg) && kg >= realisticMinKg && kg <= realisticMaxKg", source)
                self.assertIn("Number(record.reps) >= 1 && Number(record.reps) <= 100", source)
                self.assertIn("exerciseHistoryBest.textContent =", source)
                self.assertIn("item.tracker.append(performancePanel)", source)
                self.assertIn("item.tracker.querySelector('.exerciseTrackerHead')?.after(display)", source)
                self.assertIn("entries.push({ key: `set-${index + 1}`, label: `S${index + 1} · ${details}`, value, kind: active ? 'active-set' : 'set', seriesIndex: index + 1, setStatus });", source)
                self.assertNotIn("exerciseSetPills", source)
                self.assertNotIn("Series de la sesión", source)
                self.assertIn("seriesIndex: index + 1", source)
                self.assertIn("item.seriesKeys.forEach((seriesKey, index) =>", source)
                self.assertIn("chip.dataset.setStatus = entry.setStatus", source)
                self.assertIn("chip.dataset.seriesIndex !== seriesIndex", source)
                self.assertIn("chip.dataset.seriesIndex = seriesIndex", source)
                for series_index in range(1, 6):
                    self.assertIn(f'data-series-index="{series_index}"', source)
                self.assertIn('.exerciseTimerChip[data-kind="set"]{border-color:#45d8c4', source)
                self.assertIn('.exerciseTimerChip[data-kind="rest"]{border-color:#ffc95e', source)
                self.assertIn('.exerciseTimerChip[data-kind="exercise"]{border-color:#63cfff', source)
                self.assertIn('.exerciseTimerChip[data-kind="preparation"]{border-color:#bba0ff', source)
                self.assertIn("realisticDeltaKg", source)
                self.assertIn("item.renderExerciseHistory?.();", source)
                self.assertIn('aria-label="Iniciar serie 1 de ', source)

    def test_editable_load_value_persists_decimal_independently_of_slider_step(self) -> None:
        source = (CANONICAL / "Rutina_Dia_1_Espalda_Biceps_V1.html").read_text(encoding="utf-8")
        self.assertIn("item.performanceLoadExact = entered; item.performanceLoadSelected = true", source)
        self.assertIn("load: item.performanceLoadSelected ? String(item.performanceLoadExact) : ''", source)
        self.assertIn("item.performanceLoadSelected = true", source)
        self.assertIn("item.performanceLoadSelected = false", source)
        self.assertIn("const loadValue = Number(item.performanceLoadExact)", source)
        self.assertIn("loadInput.step = 'any'", source)
        self.assertIn("const displayValue = String(Number(value.toFixed(2)))", source)
        self.assertIn("const loadKg = load === null ? null : loadUnit === 'lb' ? load * 0.45359237 : load", source)
        self.assertIn("editor.addEventListener('blur', () => queueMicrotask(() => finish(true))", source)

    def test_enter_only_commits_load_and_celebration_requires_a_recorded_series(self) -> None:
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            manual_entry = source[
                source.index("editor.addEventListener('keydown'") : source.index(
                    "editor.addEventListener('blur'", source.index("editor.addEventListener('keydown'")
                )
            ]
            series_logic = source[
                source.index("tracker.querySelector('.completeSetButton')?.addEventListener('click', async") : source.index(
                    "item.undoSeriesButton?.addEventListener", source.index("tracker.querySelector('.completeSetButton')?.addEventListener('click', async")
                )
            ]
            celebration_logic = source[
                source.index("const totalSeries = trackers.reduce") : source.index("badges.forEach(badge =>", source.index("const totalSeries = trackers.reduce"))
            ]
            with self.subTest(routine=path.name):
                self.assertIn("event.preventDefault(); finish(true); event.stopPropagation()", manual_entry)
                self.assertNotIn("gymratik:series-completed", manual_entry)
                self.assertIn("await confirmMissingPerformance(missingPerformance)", series_logic)
                self.assertIn("if (state[nextKey] === true) return", series_logic)
                self.assertIn("state[nextKey] = true", series_logic)
                self.assertIn("gymratik:series-completed", series_logic)
                self.assertNotIn("document.addEventListener('click', event =>", celebration_logic)
                self.assertIn("window.addEventListener('gymratik:series-completed'", celebration_logic)
                self.assertIn("celebrate(target,", celebration_logic)
                self.assertIn("doneSeries === 1", celebration_logic)
                self.assertIn("trackers.slice(completedIndex + 1)", celebration_logic)
                self.assertIn("card?.dataset.machineOccupied !== 'true'", celebration_logic)
                self.assertIn("nextTracker.closest('article.card')?.scrollIntoView", celebration_logic)
                self.assertIn("behavior: reducedMotion() ? 'auto' : 'smooth'", celebration_logic)

    def test_e2e_uses_shared_exercise_gif_class_for_all_four_routines(self) -> None:
        source = (ROOT / "scripts" / "e2e_routine_activity_check.py").read_text(encoding="utf-8")
        self.assertIn('cards.locator("img.routineExerciseGif")', source)
        self.assertIn('expected_exercise_media = {1: 7, 2: 7, 3: 7, 4: 7}[day_number]', source)
        self.assertIn('expected = 7', source)
        self.assertIn('article.card svg animateMotion', source)
        self.assertIn('absoluteTop - window.innerHeight - 120', source)
        self.assertIn('img.routineExerciseGif', source)
        battery = (ROOT / "scripts" / "pwa_battery.py").read_text(encoding="utf-8")
        self.assertIn("img.routineExerciseGif", battery)
        self.assertIn(".routineExerciseGif", battery)
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            self.assertIn("img.routineExerciseGif", path.read_text(encoding="utf-8"), path.name)

    def test_all_routines_share_the_canonical_page_layout_contract(self) -> None:
        expected_cards = {"Rutina_Dia_1_Espalda_Biceps_V1.html": 7, "Rutina_Dia_2_Pierna_Gluteo_V1.html": 7, "Rutina_Dia_3_Pecho_Hombro_Triceps_V1.html": 7, "Rutina_Dia_4_Pierna_Equilibrio_V1.html": 7}
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            with self.subTest(path=path.name):
                self.assertEqual(source.count('<main class="cards">'), 1)
                self.assertRegex(source, r'<span id="summaryHeadline">0/7 ejercicios · 0/\d+ series</span>')
                self.assertEqual(source.count('<footer class="sessionFooter"'), 1)
                self.assertEqual(source.count('id="finishDay"'), 1)
                self.assertIn('id="resetSession">Reiniciar día</button>', source)
                self.assertIn('id="finishDay">Cerrar sesión parcial (opcional)</button>', source)
                self.assertIn("timingRoot.sessionEndReason = 'partial'", source)
                self.assertIn("sessionEndedPartial", source)
                self.assertIn("timing.sessionEndReason !== 'partial'", source)
                self.assertIn('El progreso se guarda automáticamente', source)
                self.assertIn('no necesitas cerrar el día para conservarla', source)
                self.assertIn('display:block!important;visibility:visible!important;opacity:1!important', source)
                self.assertGreater(source.index('id="resetSession"'), source.index('id="summaryOverallProgress"'))
                self.assertLess(source.index('id="resetSession"'), source.rindex('</body>'))
                self.assertNotIn('clearRoutine?.(routineId)', source)
                self.assertIn('state.__routineWeek = routineWeekKey(Date.now())', source)
                self.assertNotIn('<footer class="footer">', source)
                card_indexes = [int(value) for value in re.findall(r'<article\b(?=[^>]*\bdata-exercise-index="(\d+)")[^>]*>', source)]
                self.assertEqual(card_indexes, list(range(1, expected_cards[path.name] + 1)))

    def test_day_four_uses_the_same_shared_enhancement_styles_as_all_routines(self) -> None:
        shared_styles: dict[str, dict[str, str]] = {}
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            styles = {
                name: body.strip()
                for name, body in re.findall(
                    r'<style\s+data-enhancement="([^"]+)">(.*?)</style>',
                    source,
                    re.S,
                )
            }
            with self.subTest(routine=path.name):
                for name in (
                    "plate-picker-v1",
                    "uniform-mobile-exercise-layout-v1",
                    "exercise-focus-occupied-quote-v12",
                    "section-ledger-load-v2",
                ):
                    self.assertIn(name, styles)
                    if name in shared_styles:
                        self.assertEqual(styles[name], shared_styles[name], f"{name} diverge en {path.name}")
                    else:
                        shared_styles[name] = styles[name]

    def test_all_routines_share_the_compact_context_and_mobile_logging_order(self) -> None:
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            with self.subTest(path=path.name):
                self.assertEqual(source.count('data-enhancement="routine-context-v1"'), 1)
                context_start = source.index('<details class="routineContextDisclosure"')
                context_end = source.index('</details>', context_start)
                context = source[context_start:context_end]
                self.assertNotIn(' open', source[context_start:source.index('>', context_start)])
                self.assertIn('class="routineContextHint">Objetivo y músculos del día', context)
                self.assertLess(context.index('class="heroSummary"'), context.index('class="muscleDayPanel"'))
                self.assertIn('@media(max-width:820px)', source)
                self.assertIn('main.cards article.card>.coach{display:flex!important;flex:0 0 auto!important;flex-direction:column!important;align-items:stretch!important;justify-content:flex-start!important;order:3!important', source)
                self.assertIn('main.cards article.card>.visual{display:block!important;flex:0 0 auto!important;order:2!important', source)
                self.assertEqual(source.count('data-enhancement="technique-accordion-v1"'), len(re.findall(r'<article\b(?=[^>]*\bdata-exercise-index="\d+")[^>]*>', source)))

    def test_routine_navigation_targets_every_exercise_card_in_the_document(self) -> None:
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            with self.subTest(path=path.name):
                self.assertNotIn("main.cards > article.card", source)
                self.assertGreaterEqual(
                    source.count("article.card[data-exercise-index]"), 4
                )
                self.assertIn("summaryExercise", source)
                self.assertIn("nextExerciseCue", source)

    def test_all_routines_expose_accessible_segmented_warmup_and_series_progress(self) -> None:
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            with self.subTest(path=path.name):
                self.assertEqual(source.count('data-enhancement="segmented-progress-bars-v1"'), 1)
                self.assertIn("warmupProgressSegments", source)
                self.assertIn('id="warmupProgress"', source)
                self.assertIn('aria-label="Progreso del calentamiento"', source)
                self.assertIn("warmupProgress.setAttribute('aria-valuenow', String(completedPhases))", source)
                self.assertIn("warmupProgress.dataset.state = progressState", source)
                self.assertEqual(source.count('id="warmupAction"'), 1)
                self.assertIn("warmupActionButton?.addEventListener('click'", source)
                self.assertIn('id="warmupInstructions"', source)
                self.assertIn("Sigue cardio y movilidad en ese orden.", source)
                self.assertNotIn('id="warmupStart"', source)
                self.assertNotIn('id="warmupAdvance"', source)
                self.assertNotIn('id="warmupFinish"', source)
                self.assertNotIn("warmupFinishButton", source)
                self.assertIn("Progreso del calentamiento", source)
                self.assertIn('aria-valuemax="2"', source)
                self.assertIn("seriesProgressSegments", source)
                self.assertIn("Series completadas", source)
                self.assertIn("seriesProgress.setAttribute('aria-valuenow', String(done))", source)
                self.assertIn("segment.classList.toggle('is-complete'", source)
                self.assertIn("seriesProgress.dataset.state = seriesState", source)
                self.assertIn("'empty'", source)
                self.assertIn("'filling'", source)
                self.assertIn("'full'", source)
                self.assertIn("@keyframes progressSweep", source)
                self.assertIn("@keyframes progressPulse", source)
                self.assertIn("@keyframes progressFinish", source)
                self.assertIn("@keyframes progressActiveSweep{from{background-position:100% 0}to{background-position:-120% 0}}", source)
                self.assertNotRegex(source, r"@keyframes progressFinish\s*\{[^}]*transform\s*:")
                self.assertIn("background-size:220% 100%;animation:progressActiveSweep", source)
                self.assertIn("prefers-reduced-motion:reduce", source)

    def test_all_routines_have_well_formed_progress_and_open_licensed_logging_icons(self) -> None:
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            with self.subTest(path=path.name):
                progress_style = source.index('<style data-enhancement="segmented-progress-bars-v1">')
                interaction_style = source.index('<style data-enhancement="interaction-feedback-v1">')
                self.assertLess(source.index("</style>", progress_style), interaction_style)
                self.assertIn("createPerformanceIcon('repeat-2')", source)
                self.assertIn("createPerformanceIcon('weight')", source)
                self.assertIn("lucide lucide-repeat-2", source)
                self.assertIn("lucide lucide-weight", source)

    def test_shared_visual_language_uses_local_lucide_sprite_and_keeps_copy_compact(self) -> None:
        expected_icons = (
            "activity", "arrow-left", "dumbbell", "list-checks", "move-up-right",
            "repeat-2", "settings-2", "target", "timer", "triangle-alert", "weight", "wind",
        )
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            with self.subTest(path=path.name):
                self.assertEqual(source.count('id="gymratikLucideSprite"'), 1)
                for icon in expected_icons:
                    self.assertIn(f'id="gymratik-icon-{icon}"', source)
                    self.assertIn(f"gymratik-icon-{icon}", source)
                self.assertIn('data-enhancement="visual-language-lucide-v1"', source)
                self.assertIn(".exerciseQuickSummary{display:none!important}", source)
                self.assertIn("Sigue cardio y movilidad en ese orden.", source)
                self.assertNotIn("Sigue las actividades, tiempos y técnica indicados arriba para este día.", source)
                self.assertIn(".note.notePanel{display:none!important}", source)
                self.assertEqual(standardize_visual_language(source), source)

    def test_each_exercise_has_one_dynamic_action_for_approximation_and_sets(self) -> None:
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            with self.subTest(path=path.name):
                self.assertIn('class="setButton warmupSet"', source)
                self.assertRegex(source, r'class="setButton warmupSet"[^>]*\shidden')
                self.assertIn('class="completeSetButton"', source)
                self.assertIn('id="exerciseWarmupHint"', source)
                self.assertRegex(source, r'class="exerciseWarmupHint" id="exerciseWarmupHint" hidden')
                self.assertIn("Serie de aproximación", source)
                self.assertIn("__warmupPerformance", source)
                self.assertIn("warmupDurationMs", source)
                self.assertIn("approximationProgress", source)
                self.assertIn("Aproximación activa ·", source)
                self.assertIn("if (warmup && state[warmup.dataset.key] !== true) {", source)
                self.assertIn("state[warmup.dataset.key] = true;", source)
                self.assertIn("const approximationTarget = activeApproximation || (!warmupRecorded ? exerciseItems.find(entry => !snapshot(entry).complete && !snapshot(entry).machinePending) : null);", source)
                self.assertIn("item.setPerformanceLoadMode?.(warmupDue);", source)
                self.assertIn("loadLabelText.dataset.loadMode = nextMode ? 'approximation' : 'normal';", source)
                self.assertIn("state.__warmupDraft[exerciseId] = {", source)
                self.assertTrue("item.previousWarmupPerformance" in source, path.name)
                self.assertTrue("item.applyWarmupLoadReference?.();" in source, path.name)
                self.assertTrue("Última aproximación registrada" in source, path.name)
                self.assertIn("item.performanceLoadExact = 0;\n          item.performanceLoadSelected = false;", source)
                self.assertIn("const load = Number(item.performanceLoadExact);", source)
                self.assertNotIn("performanceWarmupLoad", source)
                self.assertIn("if (item) updatePendingButton(item);\n      exerciseItems.forEach(updateCompleteButton);\n      updateSummary();", source)
                self.assertNotIn("warmup.click(); return;", source)
                self.assertIn("const restKind = transitionRemaining > 0 ? 'transition' : seriesRemaining > 0 ? 'series' : '';", source)
                self.assertIn("longPressDetected = false;\n      startSeriesButton.style.setProperty('--hold-progress', '0%');", source)
                self.assertIn("button.classList.toggle('is-preparing', preparing)", source)

    def test_routine_audio_and_haptic_feedback_match_session_events(self) -> None:
        expected_cues = ("warmup", "cardio", "mobility", "preparation", "activity", "series", "rest", "exercise", "session")
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            with self.subTest(path=path.name):
                self.assertIn("const playFeedback = type => { playMilestoneSound(type); playHaptic(type); };", source)
                self.assertIn("gymratik-haptics-v1", source)
                self.assertIn('id="hapticsToggle"', source)
                self.assertEqual(source.count('id="hapticsToggle"'), 1)
                self.assertIn("exponentialRampToValueAtTime", source)
                self.assertIn("const peakGain = Math.min(.09, gain * 2);", source)
                self.assertIn("exponentialRampToValueAtTime(peakGain, startAt + .022)", source)
                for cue in expected_cues:
                    self.assertIn(f"{cue}:", source)

    def test_load_slider_can_be_saved_when_completing_a_series(self) -> None:
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            with self.subTest(path=path.name):
                self.assertIn("item.performanceLoadOutput = loadOutput", source)
                self.assertIn("item.performanceLoadOutput.textContent = loadUnit", source)
                self.assertNotIn("loadOutput.textContent = loadUnit", source)

    def test_load_values_use_compact_unit_appropriate_precision(self) -> None:
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            with self.subTest(path=path.name):
                self.assertIn("String(Number(value.toFixed(2)))", source)
                self.assertIn("String(Number(loadValue.toFixed(2)))", source)
                self.assertIn("String(Number(Number(record.load).toFixed(2)))", source)
                self.assertNotIn("Serie completada con ${detail.load} ${detail.loadUnit}", source)

    def test_motivation_fallback_remains_sourced_and_uses_local_portrait(self) -> None:
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            with self.subTest(path=path.name):
                self.assertIn("if (!motivationalQuotes.length) motivationalQuotes.push({ content: 'Hard work works.'", source)
                self.assertIn("portrait: '../frases_fitness/retratos/arnold-schwarzenegger-eu-2026.jpg'", source)
                self.assertIn("quoteType: 'bodybuilder'", source)

    def test_motivation_catalog_contains_only_sourced_bodybuilders_and_local_portraits(self) -> None:
        bank_path = ROOT / "data" / "rutinas_autocontenidas" / "frases_fitness" / "fitness_quotes.json"
        compact = compact_payload()
        self.assertEqual(compact["count"], len(BODYBUILDER_QUOTES))
        self.assertEqual(compact["count"], 120)
        self.assertEqual(len({quote["author"] for quote in compact["quotes"]}), 10)
        self.assertEqual(len({quote["quoteOriginal"] for quote in compact["quotes"]}), compact["count"])
        self.assertTrue(all(len(quote["quoteEs"]) <= 220 for quote in compact["quotes"]))
        self.assertNotIn("Jerry Ferrara", {quote["author"] for quote in compact["quotes"]})
        bodybuilders = [quote for quote in compact["quotes"] if quote["quoteType"] == "bodybuilder"]
        self.assertEqual({quote["author"] for quote in bodybuilders}, {quote["author"] for quote in BODYBUILDER_QUOTES})
        self.assertEqual(len(bodybuilders), len(BODYBUILDER_QUOTES))
        self.assertEqual(len({quote["author"] for quote in bodybuilders}), 10)
        self.assertTrue({"Mike Mentzer", "Reg Park"}.issubset({quote["author"] for quote in bodybuilders}))
        self.assertNotIn("Gymratik", {quote["author"] for quote in bodybuilders})
        self.assertNotIn("https://www.schwarzenegger.com/fitness/post/got-resistance", {quote["sourceUrl"] for quote in bodybuilders})
        self.assertTrue(all(quote["quoteType"] == "bodybuilder" for quote in bodybuilders))
        self.assertTrue(all(quote["quoteOriginal"] and quote["sourceUrl"].startswith("https://") for quote in bodybuilders))
        self.assertTrue(all("traducción al español" in quote["authorContext"].lower() for quote in bodybuilders))
        self.assertTrue(all(quote["portrait"] and quote["photoSourceUrl"].startswith("https://") and quote["photoCredit"] for quote in bodybuilders))
        runtime_js = bank_path.with_suffix(".js")
        runtime = runtime_js.read_text(encoding="utf-8")
        runtime_payload = json.loads(runtime.removeprefix("window.fitnessQuotesData = ").removesuffix(";\n"))
        normalized_runtime_payload = json.loads(json.dumps(runtime_payload))
        for quote in normalized_runtime_payload["quotes"]:
            portrait = quote.get("portrait")
            if isinstance(portrait, str):
                quote["portrait"] = portrait.removesuffix(".optimized.webp")
        self.assertEqual(normalized_runtime_payload, compact)
        self.assertNotIn("Jerry Ferrara", runtime)
        self.assertNotIn("Sólo soy un tipo de temporada", runtime)
        portrait_root = bank_path.parent
        self.assertTrue(all((portrait_root / quote["portrait"]).is_file() for quote in bodybuilders))
        self.assertTrue(all(quote["quoteType"] == "bodybuilder" for quote in bodybuilders))
        self.assertTrue(any(quote["author"] == "Arnold Schwarzenegger" and quote["photoCredit"].endswith("CC BY 4.0") for quote in bodybuilders))
        self.assertTrue(any(quote["author"] == "Kai Greene" and quote["photoCredit"].startswith("Photo by: www.localfitness.com.au") for quote in bodybuilders))
        self.assertTrue(any(quote["author"] == "Mike Mentzer" and quote["photoCredit"] == "Qalamarchuk · CC0 1.0" for quote in bodybuilders))
        self.assertTrue(any(quote["author"] == "Reg Park" and quote["photoCredit"] == "Crazybrain89 · CC BY-SA 4.0" for quote in bodybuilders))
        self.assertIn("window.fitnessQuotesData = ", runtime)
        self.assertLess(runtime_js.stat().st_size, 65_536)
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            with self.subTest(path=path.name):
                self.assertIn('<script defer src="../frases_fitness/fitness_quotes.js"></script>', source)
                self.assertIn("const fitnessQuotePayload = window.fitnessQuotesData || {};", source)
                self.assertIn("const motivationKey = 'gymratik-motivation-rotation-v1';", source)
                self.assertIn("const quoteIndexes = motivationalQuotes.flatMap", source)
                self.assertIn("quote.quoteType === 'bodybuilder' && quote.quoteLink && quote.portrait", source)
                self.assertNotIn("originalQuoteIndexes", source)
                self.assertNotIn("gymratik-motivation-category-v1", source)
                self.assertIn("const selectionPool = eligiblePool.length ? eligiblePool", source)
                self.assertNotIn("motivationIndex = (motivationIndex + 1)", source)
                self.assertEqual(source.count("if (window.fitnessQuotesData?.quotes?.length) motivationalQuotes ="), 1)
                self.assertIn("Math.floor(Math.random() * selectionPool.length)", source)
                self.assertIn("CITA DE CULTURISTA", source)
                self.assertNotIn("FRASE ORIGINAL · GYMRATIK", source)
                self.assertNotIn("'author': 'Gymratik'", source)
                self.assertIn("window.fitnessQuotesData?.quotes?.length", source)
                self.assertTrue(
                    "photoCreditEl.textContent = phrase.photoLine" in source,
                    f"{path.name}: el crédito de la foto no se enlaza con la frase visible",
                )
                self.assertEqual(source.count("photoCreditEl.textContent = phrase.photoLine"), 1)
                self.assertIn('class="motivationPhotoWrap"', source)
                self.assertEqual(source.count('class="motivationPhotoWrap"'), 1)
                self.assertIn("sessionCompletionCopy p{display:block!important", source)
                self.assertIn("portraitEl.onload = () =>", source)
                self.assertIn("portraitEl.onerror = useMascotFallback", source)
                self.assertIn("classList.add('hasMascot')", source)
                self.assertIn("portraitEl.loading = 'eager'", source)
                self.assertIn(".motivationPhotoCredit:not([hidden]){display:block!important", source)
                self.assertIn("portraitEl.hidden = true; initialsEl.hidden = false;", source)
                self.assertNotIn('id="fitnessQuotesPayload"', source)
        self.assertNotIn('"author":"Gymratik"', runtime)
        self.assertNotIn('"quoteType":"original"', runtime)

    def test_shared_technique_template_is_compact_and_identical_across_all_days(self) -> None:
        seen_titles: set[str] = set()
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            with self.subTest(path=path.name):
                source = path.read_text(encoding="utf-8")
                card_count = len(re.findall(r'<article class="card', source))
                cards = re.findall(r'<article class="card\b.*?</article>', source, re.S)
                for card in cards:
                    raw_title = re.search(r'<div class="exTitle">(.*?)</div>', card, re.S)
                    self.assertIsNotNone(raw_title, f"{path.name}: tarjeta sin título")
                    title = unescape(re.sub(r"<[^>]+>", "", raw_title.group(1))).strip()
                    self.assertIn(title, TECHNIQUE_CUES, f"{path.name}: guía no definida para {title}")
                    repeated_by_weekly_frequency = {
                        "PRESS DE PECHO SENTADO EN MÁQUINA",
                        "JALÓN DE TRÍCEPS EN POLEA",
                        "ELEVACIÓN LATERAL EN MÁQUINA",
                        "REMO HORIZONTAL EN MÁQUINA",
                        "CURL DE BÍCEPS SENTADO EN MÁQUINA",
                        "HIP THRUST",
                        "ABDUCCIÓN DE CADERA SENTADA",
                        "ADUCCIÓN DE CADERA SENTADA",
                        "EXTENSIÓN DE PIERNAS",
                    }
                    if title in seen_titles:
                        self.assertIn(title, repeated_by_weekly_frequency, f"Duplicado no programado: {title}")
                    seen_titles.add(title)
                    actual_cues = re.findall(r'<div class="techStepText">(.*?)</div>', card, re.S)
                    self.assertEqual(actual_cues, list(TECHNIQUE_CUES[title]), f"{path.name}: guía desactualizada para {title}")
                    self.assertTrue(all(len(cue) <= 75 for cue in actual_cues), f"{path.name}: indicación extensa para {title}")
                for step_class in ("setup", "move", "warning"):
                    self.assertEqual(source.count(f'class="techStep {step_class}"'), card_count)
                self.assertNotIn('class="techStep control"', source)
                self.assertEqual(source.count('class="techSteps"'), card_count)
                self.assertEqual(source.count('data-enhancement="technique-accordion-v1"'), card_count)
                self.assertEqual(source.count('<summary>Técnica esencial</summary>'), card_count)
                self.assertIn(".techSteps{display:grid!important", source)
                self.assertIn(".techAccordion:not([open])>.techSteps{display:none!important}", source)
                self.assertIn(".techAccordion[open]>.techSteps{display:grid!important}", source)
                self.assertIn('data-enhancement="summary-free-navigation-v1"', source)
                self.assertNotIn("new MutationObserver(scheduleAlignment)", source)
                self.assertIn("scrollIntoView({behavior:'smooth', block:'start'})", source)
                self.assertIn("width:84px!important;height:84px!important", source)
        self.assertEqual(set(TECHNIQUE_CUES) - seen_titles, {"PESO MUERTO RUMANO CON BARRA"})

    def test_day_four_uses_smith_romanian_deadlift_and_owned_local_media(self) -> None:
        path = CANONICAL / "Rutina_Dia_4_Pierna_Equilibrio_V1.html"
        source = path.read_text(encoding="utf-8")
        manifest = json.loads((ROOT / "data/rutinas_autocontenidas/evidencia/dia4_media_manifest.json").read_text(encoding="utf-8"))
        manifest_ids = [item["repo_id"] for item in manifest["entries"]]
        self.assertEqual(len(manifest_ids), len(set(manifest_ids)))
        entry = next(item for item in manifest["entries"] if item["repo_id"] == "smith-rdl-v2")
        self.assertIn("PESO MUERTO RUMANO EN SMITH", source)
        self.assertIn('data-history-exercise-id="day4-smith-rdl-v2"', source)
        timer_entries_start = source.index("const renderTimerEntries =")
        timer_entries = source[timer_entries_start : timer_entries_start + 900]
        self.assertIn("const exerciseId = String(item.index + 1);", timer_entries)
        self.assertIn("const historyExerciseId = item.historyExerciseId || String(item.index + 1);", source)
        self.assertIn("record.exerciseId === (item.historyExerciseId || String(item.index + 1))", source)
        self.assertIn("smith-rdl-v2.svg", source)
        self.assertIn("ANIMACIÓN VECTORIAL · CICLO COMPLETO", source)
        self.assertIn("/frame-3.svg", source)
        self.assertIn("/frame-2.svg", source)
        self.assertIn("Lleva la cadera atrás", source)
        self.assertIn("barra cerca del cuerpo", source)
        self.assertIn("máquina Smith · barra guiada y seguros", source)
        self.assertNotIn("PESO MUERTO EN MÁQUINA", source)
        self.assertNotIn("0578-GUT8I22", source)
        motion = (ROOT / entry["published"]["animation"]).resolve()
        animation = ET.parse(motion).getroot()
        self.assertEqual(entry["animation"]["format"], "svg")
        self.assertEqual(entry["animation"]["poses"], 3)
        self.assertEqual(len(animation.findall("{http://www.w3.org/2000/svg}g")), 3)
        self.assertIn("@media(prefers-reduced-motion:reduce)", motion.read_text(encoding="utf-8"))
        self.assertEqual(entry["equipment_identity_status"], "GENERIC_SMITH_MACHINE_PATTERN")
        self.assertEqual(entry["license"], "Véase animation_license y el aviso de atribución del arte de ejercicios.")
        self.assertIn("CC BY-SA 4.0 para las superficies musculares Écorché derivadas", entry["animation_license"])
        self.assertEqual(entry["attribution"], "Render local de Gymratik; las referencias estáticas son de Bryl Lim. Las superficies musculares derivan de Écorché.")
        self.assertFalse(entry["candidate_animation"]["active"])
        for key in ("animation", "start", "final", "machine_reference"):
            asset = (ROOT / entry["published"][key]).resolve()
            self.assertTrue(asset.is_file(), f"Falta medio del peso muerto rumano: {asset}")
        source_frames = [ROOT / f"data/rutinas_autocontenidas/evidencia/workout-guide/smith-machine-romanian-deadlift/frame-{index}.svg" for index in (1, 2, 3)]
        self.assertTrue(all(frame.is_file() and ET.parse(frame).getroot().attrib.get("viewBox") == "0 0 512 512" for frame in source_frames))
        generated_card = build_day4_card(DAY4_EXERCISES[1], 1)
        self.assertIn('data-media-mode="ANIMATED_SVG"', generated_card)
        self.assertIn("/frame-3.svg", generated_card)
        self.assertIn("/frame-2.svg", generated_card)
        self.assertIn("smith-rdl-v2.svg", generated_card)
        self.assertNotIn("smith-rdl-v2.gif", generated_card)

    def test_all_routines_expose_access_to_homepage(self) -> None:
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            with self.subTest(path=path.name):
                match = re.search(
                    r'<a class="routine-home-link" href="([^"]+)"[^>]*>', source
                )
                self.assertIsNotNone(match)
                self.assertEqual((path.parent / match.group(1)).resolve(), ROOT / "index.html")
                self.assertIn('aria-label="Volver a la portada"', source)
                self.assertIn('<span>Portada</span></a>', source)

    def test_all_routines_use_the_shared_liquid_glass_redesign(self) -> None:
        stylesheet = ROOT / "routine-liquid-glass-v13.css"
        self.assertTrue(stylesheet.is_file())
        css = stylesheet.read_text(encoding="utf-8")
        for marker in ("backdrop-filter:blur(18px)", "#ffd166", "prefers-reduced-motion:reduce"):
            self.assertIn(marker, css)
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            with self.subTest(path=path.name):
                source = path.read_text(encoding="utf-8")
                self.assertIn('href="../../../routine-liquid-glass-v13.css"', source)
                self.assertIn('grid-template-areas:"intro meta" "details details"', css)

    def test_all_routines_share_the_canonical_exercise_card_contract(self) -> None:
        required_markers = (
            r'class="machineRefBox(?:\s|\")',
            r'class="muscleRefBox(?:\s|\")',
            r'class="phaseRow(?:\s|\")',
            r'data-exercise-quick-summary',
            r'class="exerciseTracker(?:\s|\")',
            r'class="techSteps(?:\s|\")',
        )
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            cards = re.findall(
                r'<article\b(?=[^>]*\bdata-exercise-index="\d+")[^>]*>.*?</article>',
                source,
                re.S,
            )
            with self.subTest(path=path.name):
                self.assertTrue(cards)
                self.assertIn('data-enhancement="canonical-card-contract-v1"', source)
                for card in cards:
                    for marker in required_markers:
                        self.assertEqual(len(re.findall(marker, card)), 1, marker)

    def test_all_routines_share_focus_occupied_and_quote_interaction_redesign(self) -> None:
        for path in sorted(CANONICAL.glob("*.html")):
            with self.subTest(routine=path.name):
                source = path.read_text(encoding="utf-8")
                self.assertEqual(source.count('data-enhancement="exercise-focus-occupied-quote-v12"'), 2)
                self.assertEqual(source.count('data-enhancement="section-ledger-load-v2"'), 2)
                self.assertIn('data-machine-occupied="true"', source)
                self.assertIn("setFocusedCard", source)
                self.assertIn("syncOccupiedState", source)
                self.assertIn('article.card[data-machine-occupied="true"]>:not(.exerciseTracker):not(.coach)', source)
                self.assertIn('article.card[data-machine-occupied="true"]>.coach>:not(.exerciseTracker)', source)
                self.assertIn('article.card[data-machine-occupied="true"]>.coach{position:relative;z-index:2!important}', source)
                self.assertIn(".exerciseTracker{position:relative;z-index:4!important;isolation:isolate", source)
                self.assertIn(".machinePendingToggle{position:relative;z-index:12!important", source)
                self.assertIn(".exerciseTracker> :not(.exerciseSetButtons)", source)
                self.assertIn(".exerciseSetButtons>:not(.machinePendingToggle)", source)
                self.assertIn("pointer-events:none!important", source)
                self.assertIn('name="viewport"', source)
                self.assertIn("viewport-fit=cover", source)
                self.assertIn("maximum-scale=1", source)
                self.assertIn("user-scalable=no", source)
                self.assertNotIn("pinch-zoom", source)
                self.assertIn("__warmupPerformance", source)
                self.assertIn("__warmupDraft", source)
                self.assertNotIn("item.warmupLoadExact", source)
                self.assertNotIn("performanceWarmupLoad", source)
                self.assertIn("Última serie normal registrada", source)
                self.assertIn("Peso de aproximación", source)
                self.assertIn("routineSectionStamp", source)
                self.assertIn("sessionCompletionCopy p#motivationMessage", source)
                self.assertIn('id="sessionRecap"', source)
                self.assertIn("const animateSummaryNumber = (node, nextValue) =>", source)
                self.assertEqual(source.count("const animateSummaryNumber = (node, nextValue) =>"), 1)
                self.assertIn("requestAnimationFrame(draw)", source)
                self.assertIn("prefers-reduced-motion: reduce", source)
                self.assertIn("node.setAttribute('aria-label', targetText)", source)
                for recap_id in ("sessionRecapSets", "sessionRecapExercises", "sessionRecapReps", "sessionRecapSkipped", "sessionRecapDuration", "sessionFunFact"):
                    self.assertEqual(source.count(f'id="{recap_id}"'), 1)
                self.assertIn("series confirmadas", source)
                self.assertIn("aproximaciones, cargas y repeticiones de calentamiento permanecen aparte", source)
                self.assertIn("Reintentar guardado", source)
                self.assertIn("const complete = rows.length > 0 && rows.every(row => row.complete && !row.skipped)", source)
                self.assertIn("item.seriesKeys.forEach", source)
                self.assertIn("updateSessionCompletion(true)", source)
                self.assertIn("GUARDADO AUTOMÁTICO", source)
                self.assertIn('Cerrar sesión parcial (opcional)', source)
                self.assertIn('Cada serie confirmada se guarda al instante', source)
                self.assertIn("root.sessionEndReason = Object.values(state.__skippedExercises || {}).some(Boolean) ? 'partial' : 'complete'", source)
                self.assertIn("root.sessionEndReason = 'partial'", source)
                self.assertIn("save(); updateTracker(item.tracker, exerciseItems.every(entry => snapshot(entry).complete || entry === item));", source)

    def test_each_canonical_day_has_its_own_shared_template_cover(self) -> None:
        cover_dir = ROOT / "assets" / "branding" / "routine-covers"
        for day, path in enumerate(sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")), start=1):
            source = path.read_text(encoding="utf-8")
            cover_ref = f"../../../assets/branding/routine-covers/day{day}.webp"
            with self.subTest(day=day, path=path.name):
                self.assertIn(f'data-routine-cover="day{day}"', source)
                self.assertIn(f'src="{cover_ref}"', source)
                self.assertEqual(source.count('class="routineDayCover"'), 1)
                self.assertIn('data-enhancement="routine-day-cover-v1"', source)
                self.assertIn('object-fit:contain', source)
                self.assertIn('width="1536" height="1024"', source)
                self.assertTrue((cover_dir / f"day{day}.webp").is_file())

    def test_all_routines_share_the_realistic_muscle_day_media_contract(self) -> None:
        expected_images = {
            "Rutina_Dia_1_Espalda_Biceps_V1.html": 6,
            "Rutina_Dia_2_Pierna_Gluteo_V1.html": 6,
            "Rutina_Dia_3_Pecho_Hombro_Triceps_V1.html": 3,
            "Rutina_Dia_4_Pierna_Equilibrio_V1.html": 6,
        }
        asset_root = ROOT / "data" / "rutinas_autocontenidas" / "medios_publicados"
        manifest = ROOT / "data" / "rutinas_autocontenidas" / "evidencia" / "muscle_day_visuals_manifest.json"
        self.assertTrue(manifest.is_file())
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            items = re.findall(r'<div class="muscleDayItem"[^>]*>', source)
            images = re.findall(
                r'<img class="muscleDayImage"[^>]+src="([^"]+)"[^>]+alt="([^"]+)"',
                source,
            )
            with self.subTest(path=path.name):
                self.assertEqual(len(items), expected_images[path.name])
                self.assertEqual(len(images), expected_images[path.name])
                self.assertIn('muscle-day-realistic-media-v1', source)
                self.assertIn('muscle-day-image-fallback-v1', source)
                for reference, alt in images:
                    self.assertTrue(alt.startswith("Referencia anatómica ilustrativa"))
                    self.assertTrue((path.parent / reference).is_file(), reference)
                self.assertTrue(all((asset_root / name).is_file() for name in (
                    "rutinas_autocontenidas/musculos_generados/upper_posterior_anatomy_v1.webp",
                    "rutinas_autocontenidas/musculos_generados/lower_posterior_anatomy_v1.webp",
                    "rutinas_autocontenidas/musculos_generados/lower_anterior_anatomy_v1.webp",
                    "rutinas_autocontenidas/musculos_generados/upper_anterior_anatomy_v1.webp",
                )))

    def test_all_routines_keep_specific_muscle_focus_and_valid_document_structure(self) -> None:
        expected = {
            "Rutina_Dia_1_Espalda_Biceps_V1.html": {
                "Dorsal ancho": ("latissimus", "posterior", "upper-posterior"),
                "Romboides": ("rhomboids", "posterior", "upper-posterior"),
                "Trapecio medio": ("middle-trapezius", "posterior", "upper-posterior"),
                "Deltoides posterior": ("rear-deltoid", "posterior", "upper-posterior"),
                "Bíceps braquial": ("biceps", "anterior", "upper-anterior"),
                "Pectoral mayor": ("pectoralis-major", "anterior", "upper-anterior"),
            },
            "Rutina_Dia_2_Pierna_Gluteo_V1.html": {
                "Cuádriceps": ("quadriceps", "anterior", "lower-anterior"),
                "Glúteo mayor": ("gluteus-maximus", "posterior", "lower-posterior"),
                "Isquiosurales": ("hamstrings", "posterior", "lower-posterior"),
                "Aductores": ("adductors", "anterior", "lower-anterior"),
                "Gastrocnemio": ("gastrocnemius", "posterior", "lower-posterior"),
                "Sóleo": ("soleus", "posterior", "lower-posterior"),
            },
            "Rutina_Dia_3_Pecho_Hombro_Triceps_V1.html": {
                "Pectoral mayor": ("pectoralis-major", "anterior", "upper-anterior"),
                "Deltoides": ("deltoid", "anterior", "upper-anterior"),
                "Tríceps": ("triceps", "posterior", "upper-posterior"),
            },
            "Rutina_Dia_4_Pierna_Equilibrio_V1.html": {
                "Cuádriceps": ("quadriceps", "anterior", "lower-anterior"),
                "Glúteo mayor": ("gluteus-maximus", "posterior", "lower-posterior"),
                "Isquiosurales": ("hamstrings", "posterior", "lower-posterior"),
                "Abductores": ("abductors", "posterior", "lower-posterior"),
                "Aductores": ("adductors", "anterior", "lower-anterior"),
                "Gastrocnemio": ("gastrocnemius", "posterior", "lower-posterior"),
            },
        }
        item_pattern = re.compile(
            r'<div class="muscleDayItem"[^>]*data-muscle-focus="([^"]+)"'
            r'[^>]*data-muscle-view="([^"]+)"[^>]*data-muscle-visual="([^"]+)"'
            r'[^>]*>.*?<span class="muscleName">([^<]+)</span>',
            re.S,
        )
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            observed = {
                name: (focus, view, visual)
                for focus, view, visual, name in item_pattern.findall(source)
            }
            with self.subTest(path=path.name):
                self.assertIn("</head>", source)
                self.assertIn("<body>", source)
                self.assertIn('<header class="hero">', source)
                self.assertIn('data-fix="muscle-specific-focus-v1"', source)
                self.assertEqual(observed, expected[path.name])
                if path.name == "Rutina_Dia_3_Pecho_Hombro_Triceps_V1.html":
                    self.assertIn(
                        'data-muscle-focus="triceps" data-muscle-view="posterior" '
                        'data-muscle-visual="upper-posterior"',
                        source,
                    )

    def test_all_routines_keep_explicit_anatomical_focus_markers(self) -> None:
        bilateral = {
            "Dorsal ancho",
            "Romboides",
            "Trapecio medio",
            "Deltoides posterior",
            "Bíceps braquial",
            "Pectoral mayor",
            "Cuádriceps",
            "Glúteo mayor",
            "Isquiosurales",
            "Aductores",
            "Abductores",
            "Gastrocnemio",
            "Sóleo",
            "Deltoides",
            "Tríceps",
        }
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            items = re.findall(r'<div class="muscleDayItem"[^>]*>.*?</div>', source, flags=re.S)
            for item in items:
                name_match = re.search(r'<span class="muscleName">([^<]+)</span>', item)
                self.assertIsNotNone(name_match, f"Tarjeta sin nombre: {path.name}")
                name = name_match.group(1)
                marker_count = len(re.findall(r'class="muscleFocusMarker"', item))
                with self.subTest(path=path.name, muscle=name):
                    self.assertEqual(marker_count, 2 if name in bilateral else 1)
                    self.assertIn('data-enhancement="muscle-marker-precision-v2"', source)
                    self.assertIn('data-enhancement="mobile-first-muscle-grid-v1"', source)
                    self.assertIn("--marker-x:", item)
                    self.assertIn("--marker-y:", item)

    def test_all_routines_keep_phase_media_readable_on_dark_ui(self) -> None:
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            with self.subTest(path=path.name):
                self.assertIn('data-fix="phase-media-clarity-v5"', source)
                self.assertIn("article.card .phaseRow .photo img.realphoto{", source)
                self.assertIn("background:transparent!important;", source)
                self.assertIn("mix-blend-mode:normal!important;", source)
                self.assertIn('data-fix="day1-rowing-phase-pair-v1"', source)
                self.assertIn("1350-7I6LNUG.jpg", source)
                self.assertIn("1350-7I6LNUG-final.png", source)
                if path.name == "Rutina_Dia_1_Espalda_Biceps_V1.html":
                    self.assertIn(
                        "panatta-super-high-row-unilateral-start.webp",
                        source,
                    )
                    self.assertIn(
                        "panatta-super-high-row-unilateral-final.webp",
                        source,
                    )
                self.assertIn('data-enhancement="warmup-motion-zoom-v2"', source)
                self.assertIn("object-fit:contain!important}", source)

    def test_null_or_empty_repetitions_are_never_rendered_as_history_or_timer_text(self) -> None:
        home = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn("Number.isInteger(reps) && reps >= 1 && reps <= 100", home)
        self.assertIn("record.exerciseId || 'sin identificar'", home)
        for path in sorted(CANONICAL.glob("Rutina_Dia_*_V1.html")):
            source = path.read_text(encoding="utf-8")
            with self.subTest(routine=path.name):
                self.assertIn("Number.isInteger(reps) && reps >= 1 && reps <= 100", source)
                self.assertIn("Number.isInteger(recordReps) && recordReps >= 1 && recordReps <= 100", source)
        builder = (ROOT / "scripts" / "standardize_muscle_visuals.py").read_text(encoding="utf-8")
        self.assertIn("Number.isInteger(recordReps) && recordReps >= 1 && recordReps <= 100", builder)


if __name__ == "__main__":
    unittest.main()
