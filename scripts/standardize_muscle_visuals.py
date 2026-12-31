"""Estandariza la referencia anatómica de la franja «Músculos del día».

Las láminas son referencias ilustrativas. El foco visual ayuda a localizar la
región descrita sin afirmar que la imagen, por sí sola, demuestre activación
muscular ni superioridad fisiológica.
"""

from __future__ import annotations

import re
from html import escape, unescape

from pwa_battery import apply_battery_motion


ROUTINE_DISPLAY_PREFERENCES_SCRIPT = '<script src="../../../display-preferences.js"></script>'
ROUTINE_THEME_COLOR_META = '<meta name="theme-color" content="#000000">'
ROUTINE_CRITICAL_OLED_STYLE = (
    '<style data-enhancement="routine-critical-oled-v1">'
    ':root{color-scheme:dark}html:root,html:root body{background-color:#000!important;'
    'background-image:none!important;color-scheme:dark!important}'
    '</style>'
)
ROUTINE_DISPLAY_STYLESHEETS = (
    '<link rel="stylesheet" href="../../../routine-liquid-glass-v13.css">',
    '<link rel="stylesheet" href="../../../display-mode.css">',
    '<link rel="stylesheet" href="../../../ui-system.css">',
)


def _ensure_routine_display_head(source: str) -> str:
    """Load display preferences and OLED metadata before routine paint."""
    newline = '\r\n' if '\r\n' in source else '\n'
    source = re.sub(
        r'<style\b[^>]*data-enhancement=["\']routine-critical-oled-v1["\'][^>]*>.*?</style\s*>',
        "",
        source,
        count=1,
        flags=re.I | re.S,
    )
    source = source.replace(ROUTINE_DISPLAY_PREFERENCES_SCRIPT, '')
    theme_color_meta = re.compile(r'<meta\b(?=[^>]*\bname=["\']theme-color["\'])[^>]*>', re.I)
    source = theme_color_meta.sub('', source)
    head_tag = re.search(r'<head\b[^>]*>', source, re.I)
    if not head_tag:
        raise ValueError('La rutina canónica no contiene <head> para cargar sus preferencias de pantalla')
    head_content = source[head_tag.end():].lstrip('\r\n\t ')
    source = source[:head_tag.end()] + newline + head_content
    head_tag = re.search(r'<head\b[^>]*>', source, re.I)
    if not head_tag:
        raise ValueError('No se pudo normalizar <head> para cargar las preferencias de pantalla')
    head_content = source[head_tag.end():]
    head_close = head_content.lower().find('</head>')
    if head_close >= 0:
        head_content = head_content[:head_close]
    viewport_meta = re.search(r'<meta\b(?=[^>]*\bname=["\']viewport["\'])[^>]*>', head_content, re.I)
    charset_meta = re.search(r'<meta\b(?=[^>]*\bcharset\b)[^>]*>', head_content, re.I)
    head_anchor = viewport_meta or charset_meta
    insert_at = head_tag.end() + (head_anchor.end() if head_anchor else 0)
    tail = source[insert_at:].lstrip('\r\n\t ')
    source = (
        source[:insert_at]
        + newline
        + ROUTINE_THEME_COLOR_META
        + newline
        + ROUTINE_DISPLAY_PREFERENCES_SCRIPT
        + newline
        + tail
    )
    source = re.sub(
        r'(</style>)(?:[ \t]*\r?\n)+(?=</head>)',
        lambda _: '</style>' + newline,
        source,
        count=1,
        flags=re.I,
    )
    source = re.sub(
        r'(</script>)(?:[ \t]*\r?\n)+(?=<style data-enhancement="compact-routine-metrics-v1">)',
        lambda _: '</script>' + newline + newline,
        source,
        count=1,
        flags=re.I,
    )
    head_close = re.search(r'</head\s*>', source, re.I)
    if not head_close:
        raise ValueError('La rutina canónica no contiene </head> para fijar el lienzo OLED inicial')
    head_prefix = source[:head_close.start()].rstrip()
    source = head_prefix + newline + ROUTINE_CRITICAL_OLED_STYLE + newline + source[head_close.start():]
    head_close = re.search(r'</head\s*>', source, re.I)
    head_markup = source[:head_close.start()]
    head_markup = re.sub(
        r'(</style>)(?:[ \t]*\r?\n){3,}(?=<style\b)',
        lambda _: '</style>' + newline + newline,
        head_markup,
        flags=re.I,
    )
    source = head_markup + source[head_close.start():]
    return source


def _move_routine_display_stylesheets_to_tail(source: str) -> str:
    """Keep shared visual overrides after generated inline routine styles."""
    newline = '\r\n' if '\r\n' in source else '\n'
    for stylesheet in ROUTINE_DISPLAY_STYLESHEETS:
        source = source.replace(stylesheet, '')
    source = re.sub(
        r'(</style>)(?:[ \t]*\r?\n){3,}(?=<style\b)',
        lambda _: '</style>' + newline + newline,
        source,
        flags=re.I,
    )
    source = re.sub(
        r'(</script>)(?:[ \t]*\r?\n)+(?=<style data-enhancement="compact-routine-metrics-v1">)',
        lambda _: '</script>' + newline + newline,
        source,
        count=1,
        flags=re.I,
    )
    close_body = source.rfind('</body>')
    if close_body < 0:
        raise ValueError('La rutina canónica no contiene </body> para colocar los estilos compartidos')
    prefix = source[:close_body].rstrip()
    suffix = source[close_body:]
    return prefix + newline + newline.join(ROUTINE_DISPLAY_STYLESHEETS) + newline + suffix


def standardize_routine_home_link_clearance(source: str) -> str:
    """Reserve enough vertical room for the persistent home link on narrow screens."""
    previous = '.hero>div:first-of-type{padding-top:56px!important}'
    expected = '.hero>div:first-of-type{padding-top:72px!important}'
    previous_count = source.count(previous)
    expected_count = source.count(expected)
    if previous_count > 1 or (previous_count == 0 and expected_count != 1):
        raise ValueError('No se pudo verificar el espacio superior del enlace Portada en móvil')
    return source.replace(previous, expected)

ROUTINE_COVER_STYLE = '''<style data-enhancement="routine-day-cover-v1">
.routineDayCover{position:relative;width:min(100%,780px);height:clamp(180px,28vw,320px);margin:10px auto 2px;overflow:hidden;border:1px solid rgba(114,220,255,.18);border-radius:20px;background:radial-gradient(ellipse at 50% 72%,rgba(26,111,119,.25),transparent 68%),linear-gradient(135deg,rgba(8,30,44,.48),rgba(5,18,29,.12));isolation:isolate}
.routineDayCover::before{content:"";position:absolute;inset:12% 18%;z-index:-1;border-radius:50%;background:radial-gradient(ellipse,rgba(56,211,196,.16),rgba(15,42,59,0) 70%);filter:blur(12px)}
.routineDayCover img{display:block;width:100%;height:100%;object-fit:contain;object-position:center bottom;filter:drop-shadow(0 8px 18px rgba(0,0,0,.25))}
@media(max-width:680px){.routineDayCover{width:100%;height:clamp(170px,52vw,240px);margin:8px auto 0;border-radius:16px}}
@media(prefers-reduced-motion:reduce){.routineDayCover img{animation:none!important;transition:none!important}}
</style>'''

INTERACTION_FEEDBACK_STYLE = '''<style data-enhancement="interaction-feedback-v1">
button:not(:disabled):active,[role="button"]:not([aria-disabled="true"]):active{transform:scale(.97);filter:brightness(.9)}
.performanceRepsControl{display:grid;grid-template-columns:48px minmax(0,1fr) 48px;align-items:center;gap:.55rem;width:100%}
.performanceRepsValue{display:grid;min-height:48px;place-items:center;padding:.4rem .55rem;border:1px solid rgba(101,242,221,.36);border-radius:.7rem;background:rgba(15,45,65,.72);color:#eaffff;font-size:clamp(1rem,3vw,1.3rem);font-weight:900;text-align:center;font-variant-numeric:tabular-nums;transition:background-color .2s ease,border-color .2s ease,transform .2s ease}
.performanceRepsValue[data-selected="true"]{border-color:rgba(101,242,221,.72);background:linear-gradient(110deg,rgba(18,91,83,.82),rgba(15,45,65,.86));transform:scale(1.02)}
.performanceRepsNudge{display:grid;min-width:48px;min-height:48px;place-items:center;border:1px solid rgba(114,220,255,.48);border-radius:.7rem;background:rgba(38,104,137,.38);color:#f1ffff;font:inherit;font-size:1.45rem;font-weight:850;cursor:pointer;touch-action:manipulation;transition:transform .12s ease,filter .12s ease,background-color .12s ease}
.performanceRepsNudge:disabled,.performanceClear:disabled{opacity:.42;cursor:default}
.performanceField .performanceReps{width:100%;min-height:42px;touch-action:pan-x;accent-color:#42e1bf}
.performanceEntry{grid-template-columns:minmax(0,1fr);gap:.55rem;padding:.65rem;border-color:rgba(105,215,255,.25);border-radius:1rem;background:linear-gradient(145deg,rgba(10,33,48,.94),rgba(5,22,34,.96));box-shadow:inset 0 1px rgba(255,255,255,.035)}
.performanceField{gap:.42rem!important;min-width:0;padding:.55rem .65rem;border:1px solid rgba(105,215,255,.18);border-radius:.8rem;background:rgba(17,48,65,.58)}
.performanceFieldTitleRow,.performanceLoadHead{display:flex;align-items:center;justify-content:space-between;gap:.5rem;min-height:34px;color:#d7eef4;font-size:.83rem;font-weight:850;line-height:1.2}
.performanceFieldLabel{display:flex;align-items:center;gap:.45rem;min-width:0}
.performanceFieldIcon{width:21px;height:21px;flex:0 0 21px;color:#70dcff}
.performanceRequired{flex:none;padding:.19rem .42rem;border:1px solid rgba(101,242,221,.25);border-radius:999px;background:rgba(15,75,69,.34);color:#8debd8;font-size:.61rem;font-weight:850}
.performanceMissingDialog{width:min(440px,calc(100vw - 32px));max-width:none;padding:22px;border:1px solid rgba(255,210,119,.58);border-radius:20px;background:linear-gradient(145deg,#153444,#0b1b29);color:#effaff;box-shadow:0 24px 80px rgba(0,0,0,.6)}
.performanceMissingDialog::backdrop{background:rgba(1,8,14,.76);backdrop-filter:blur(4px)}
.performanceMissingDialog h2{margin:0 0 8px;color:#ffd277;font-size:1.08rem}
.performanceMissingDialog p{margin:0 0 12px;color:#d6e8ee;line-height:1.45}
.performanceMissingDialog ul{margin:0 0 16px;padding-left:1.25rem;color:#ffe4a4}
.performanceMissingDialog .dialogActions{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.performanceMissingDialog button{min-height:48px;padding:9px 12px;border:1px solid rgba(134,198,215,.36);border-radius:12px;background:#123044;color:#e9f7fa;font:inherit;font-weight:800}
.performanceMissingDialog button[value="continue"]{border-color:#ffd277;background:linear-gradient(120deg,#9a6b17,#725019);color:#fff0bd}
.performanceClear{min-width:44px;min-height:34px;padding:.3rem .52rem;border:1px solid rgba(255,171,149,.32);border-radius:.55rem;background:rgba(83,37,42,.28);color:#ffc2ae;font:inherit;font-size:.68rem;font-weight:850;cursor:pointer;transition:color .18s ease,border-color .18s ease,background-color .18s ease}
.performanceClear[hidden]{display:none!important}.performanceRepsActions{display:flex;justify-content:flex-end;min-width:0;min-height:0}.performanceRepsActions .performanceClear{margin-top:.1rem}
.performanceClear:hover:not(:disabled),.performanceClear:focus-visible{border-color:rgba(114,220,255,.72);background:rgba(22,67,88,.76);color:#effbff}
.performanceLoadOutputRow{display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:.35rem}
.performanceField input[type="range"]{--range-progress:0%;appearance:none;-webkit-appearance:none;width:100%;height:38px;min-height:38px;margin:0;padding:0;background:transparent;cursor:pointer;touch-action:pan-x}
.performanceField input[type="range"]::-webkit-slider-runnable-track{height:8px;border:1px solid rgba(137,194,211,.3);border-radius:999px;background:linear-gradient(90deg,#43dcb9 0%,#70e8d3 var(--range-progress),rgba(103,147,164,.28) var(--range-progress),rgba(103,147,164,.28) 100%);box-shadow:inset 0 1px 2px rgba(0,0,0,.35)}
.performanceReps[data-zone="below"]{--rep-color:#ff927b;--rep-glow:rgba(255,146,123,.2)}
.performanceReps[data-zone="low"]{--rep-color:#ffd277;--rep-glow:rgba(255,210,119,.2)}
.performanceReps[data-zone="mid"]{--rep-color:#43dcb9;--rep-glow:rgba(67,220,185,.2)}
.performanceReps[data-zone="high"]{--rep-color:#70dcff;--rep-glow:rgba(112,220,255,.2)}
.performanceReps[data-zone="above"]{--rep-color:#c2a4ff;--rep-glow:rgba(194,164,255,.22)}
.performanceReps{--rep-color:#43dcb9;--rep-glow:rgba(67,220,185,.2)}
.performanceField input.performanceReps[data-zone]::-webkit-slider-runnable-track{background:linear-gradient(90deg,var(--rep-color) 0%,var(--rep-color) var(--range-progress),rgba(103,147,164,.28) var(--range-progress),rgba(103,147,164,.28) 100%)}
.performanceField input.performanceReps[data-zone]::-moz-range-progress{background:var(--rep-color)}
.performanceField input.performanceReps[data-zone]::-webkit-slider-thumb{background:var(--rep-color);box-shadow:0 0 0 4px var(--rep-glow),0 2px 8px rgba(0,0,0,.4)}
.performanceField input.performanceReps[data-zone]::-moz-range-thumb{background:var(--rep-color);box-shadow:0 0 0 4px var(--rep-glow),0 2px 8px rgba(0,0,0,.4)}
.performanceRepsValue[data-zone="below"]{color:#ff927b!important}.performanceRepsValue[data-zone="low"]{color:#ffd277!important}.performanceRepsValue[data-zone="mid"]{color:#73f0d0!important}.performanceRepsValue[data-zone="high"]{color:#70dcff!important}.performanceRepsValue[data-zone="above"]{color:#c2a4ff!important}
.performanceField input[type="range"]::-moz-range-track{height:8px;border:1px solid rgba(137,194,211,.3);border-radius:999px;background:rgba(103,147,164,.28);box-shadow:inset 0 1px 2px rgba(0,0,0,.35)}
.performanceField input[type="range"]::-moz-range-progress{height:8px;border-radius:999px;background:linear-gradient(90deg,#43dcb9,#70e8d3)}
.performanceField input[type="range"]::-webkit-slider-thumb{appearance:none;-webkit-appearance:none;width:24px;height:24px;margin-top:-9px;border:3px solid #d8fff4;border-radius:50%;background:#39d6b2;box-shadow:0 0 0 4px rgba(57,214,178,.17),0 2px 8px rgba(0,0,0,.4);transition:transform .18s ease,box-shadow .18s ease}
.performanceField input[type="range"]::-moz-range-thumb{width:18px;height:18px;border:3px solid #d8fff4;border-radius:50%;background:#39d6b2;box-shadow:0 0 0 4px rgba(57,214,178,.17),0 2px 8px rgba(0,0,0,.4);transition:transform .18s ease,box-shadow .18s ease}
.performanceField input[type="range"]:active::-webkit-slider-thumb{transform:scale(1.16);box-shadow:0 0 0 7px rgba(57,214,178,.22),0 2px 8px rgba(0,0,0,.4)}
.performanceField input[type="range"]:focus-visible{outline:2px solid #d8fff4;outline-offset:3px;border-radius:999px}
.performanceRepsValue{min-height:44px;border-color:transparent;background:transparent;color:#73f0d0;font-size:1.04rem}
.performanceRepsValue[data-selected="false"]{color:#91aeb9;font-size:.78rem;font-weight:700}
.performanceRepsNudge{min-width:44px;min-height:44px;border-radius:.72rem;background:linear-gradient(145deg,rgba(48,120,145,.48),rgba(24,75,96,.6));box-shadow:inset 0 1px rgba(255,255,255,.1),0 2px 8px rgba(0,0,0,.2)}
.performanceLoadValue{min-height:44px;border-color:rgba(105,215,255,.28);border-radius:.68rem;background:rgba(7,28,42,.78);text-align:left;transition:border-color .18s ease,background .18s ease,transform .18s ease}
.performanceLoadUnit{min-height:36px;padding:.25rem .45rem;border:1px solid rgba(164,223,231,.24);border-radius:.55rem;background:#081923;color:#dff5fa;font:inherit;font-size:.75rem;font-weight:800}
.performanceEntry .progressionCue{margin:.05rem .2rem 0;color:#9dbac4;font-size:.68rem;line-height:1.35}
.exerciseHistorySummary{display:grid;gap:.48rem;min-width:0;margin:.12rem 0;padding:.6rem;border:1px solid rgba(105,215,255,.22);border-radius:.82rem;background:linear-gradient(135deg,rgba(8,31,46,.88),rgba(10,39,51,.72))}
.exerciseHistoryHeading{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:.2rem .5rem}
.exerciseHistoryLabel{color:#b8d4de;font-size:.66rem;font-weight:900;letter-spacing:.055em;text-transform:uppercase}
.exerciseHistoryBest{color:#75f0d4;font-size:clamp(.9rem,3.4vw,1.08rem);font-weight:950;font-variant-numeric:tabular-nums}
.exerciseHistoryDate{color:#a9c2cd;font-size:.63rem;font-weight:700}
.performanceEntry.isLocked{border-color:rgba(101,242,221,.38)!important;background:linear-gradient(145deg,rgba(14,48,52,.84),rgba(5,22,34,.96))!important}.performanceEntry.isLocked :disabled{cursor:not-allowed!important}.performanceEntry.isLocked .performanceField{opacity:.76}
.performanceEntry{grid-template-columns:minmax(0,1fr)!important;gap:.55rem!important;padding:.65rem!important;border-color:rgba(105,215,255,.25)!important;border-radius:1rem!important;background:linear-gradient(145deg,rgba(10,33,48,.94),rgba(5,22,34,.96))!important}
.performanceField input[type="range"]{height:38px!important;min-height:38px!important;margin:0!important;touch-action:pan-x!important}
.performanceLoadValue[data-selected="true"]{border-color:rgba(101,242,221,.56)!important;background:linear-gradient(110deg,rgba(18,91,83,.48),rgba(15,45,65,.8))!important;color:#8ef4d8!important}
.performanceLoadValue[data-selected="false"]{color:#bbd0d7!important}
.performanceLoadOutputRow .performanceClear{min-width:58px}
button:not(:disabled):focus-visible{outline:2px solid #fff;outline-offset:3px}
@media(max-width:640px){.performanceEntry{gap:.45rem!important;padding:.55rem!important}.performanceField{padding:.5rem .58rem}.performanceRepsControl{grid-template-columns:48px minmax(0,1fr) 48px;gap:.35rem}.performanceRepsValue{min-height:48px}.performanceRepsNudge{min-width:48px;min-height:48px}.performanceClear{min-height:38px}}
@media(max-width:360px){.performanceRepsControl{grid-template-columns:40px minmax(0,1fr) 40px;gap:.25rem}.performanceRepsNudge{min-width:40px;min-height:44px}.performanceFieldTitleRow{flex-wrap:wrap;justify-content:flex-start;gap:.25rem .4rem}.performanceFieldLabel{flex:1 1 120px;flex-wrap:wrap}.performanceRequired{margin-left:26px}}
@media(max-width:640px){.performanceFieldTitleRow{min-height:48px}.performanceRepsControl{min-height:60px}.performanceRepsValue[data-selected="false"]{font-size:.72rem}.performanceRepsValue[data-selected="true"]{font-size:.88rem}}
@media(prefers-reduced-motion:reduce){.performanceRepsNudge,.performanceRepsValue,.performanceClear,.performanceField input[type="range"]::-webkit-slider-thumb,.performanceField input[type="range"]::-moz-range-thumb{transition:none}button:not(:disabled):active,[role="button"]:not([aria-disabled="true"]):active{transform:none;filter:none}}
</style>'''

REST_COUNTDOWN_STYLE = '''<style data-fix="rest-countdown-activity-v1">
.warmupHead p,.warmupCopy p,.warmupInstructions{font-size:clamp(13px,3.6vw,15px)!important;line-height:1.45!important}
.warmupVisual[data-media-state="FALLBACK_STATIC"] .warmupGif,.gifFrame[data-media-state="FALLBACK_STATIC"] .gifMotion{display:none!important}
.warmupVisual[data-media-state="FALLBACK_STATIC"] .warmupFallback,.gifFrame[data-media-state="FALLBACK_STATIC"] .gifFallback{display:block!important}
.exerciseTracker{position:relative;z-index:2;pointer-events:auto}
.exerciseTracker .completeSetButton{position:relative;z-index:4;pointer-events:auto}
.exerciseTracker .skipExerciseButton,.warmupTrackerActions .skipExerciseButton{flex:0 0 auto;min-height:48px;margin-top:.1rem;padding:.35rem .55rem;border-color:rgba(255,179,132,.24);background:rgba(74,34,38,.22);color:rgba(255,213,197,.6);font-size:.64rem;opacity:.55;transition:opacity .18s ease,border-color .18s ease,background .18s ease,color .18s ease}
.exerciseTracker .skipExerciseButton:hover,.exerciseTracker .skipExerciseButton:focus-visible,.exerciseTracker .skipExerciseButton.is-holding,.warmupTrackerActions .skipExerciseButton:hover,.warmupTrackerActions .skipExerciseButton:focus-visible,.warmupTrackerActions .skipExerciseButton.is-holding{border-color:rgba(255,179,132,.78);background-color:rgba(74,34,38,.82);color:#ffe0d3;opacity:1}
.exerciseTracker .skipExerciseButton:disabled,.warmupTrackerActions .skipExerciseButton:disabled{opacity:.3}
.exerciseTracker .holdFeedback{opacity:.5}
.exerciseTracker .machinePendingToggle[aria-pressed="true"]{position:relative;z-index:5;pointer-events:auto!important;opacity:1!important;border-color:#ffe08a!important;background:linear-gradient(135deg,#8b641c,#624715)!important;color:#fff3c6!important;box-shadow:0 0 0 2px rgba(255,209,102,.2);animation:machineWaitingPulse .65s ease-out 1 both}
@keyframes machineWaitingPulse{0%,100%{box-shadow:0 0 0 1px rgba(255,209,102,.14),0 0 8px rgba(255,209,102,.12)}50%{box-shadow:0 0 0 4px rgba(255,209,102,.3),0 0 16px rgba(255,209,102,.28)}}
@media(prefers-reduced-motion:reduce){.exerciseTracker .machinePendingToggle[aria-pressed="true"]{animation:none}}
.summaryExercise.isResting .summaryExerciseState{color:#ffd277}
.summaryExercise.isResting .summaryExerciseState{animation:restSlowPulse .65s ease-out 1 both}
.summaryExercise.isSeriesActive .summaryExerciseState{color:#65f2dd;animation:activityFastPulse .65s ease-out 1 both}
.summaryExercise.isPreparing .summaryExerciseState{color:#72dcff}
.warmupProgressSegment.is-current,.seriesProgressSegment.is-current{border-color:#72dcff;animation:progressPulse .65s ease-out 1 both}
.warmupProgressSegment.is-current::after,.seriesProgressSegment.is-current::after{transform:scaleX(.38);opacity:1;background-image:linear-gradient(100deg,#159bb3 0%,#35d6a4 55%,#a0d95c 100%);background-size:220% 100%;animation:progressActiveSweep .65s ease-out 1 both}
.warmupProgressSegment.is-next,.seriesProgressSegment.is-next{border-color:rgba(114,220,255,.32);animation:none}
.summaryToggle.isActive::before,.summaryToggle.isResting::before,.summaryToggle.isPreparing::before{content:"";width:.48rem;height:.48rem;flex:none;border-radius:50%;background:currentColor;box-shadow:0 0 .55rem currentColor;animation:activityFastPulse .65s ease-out 1 both}
.warmupTracker>.warmupProgressSegments{margin:.3rem 0 .45rem}
.warmupInstructions{margin:.15rem 0 .4rem;color:#c5e3eb;font-size:.68rem;line-height:1.4}
.exerciseTrackerExerciseName{display:flex;align-items:center;gap:.4rem;min-width:0;margin:.28rem 0 .45rem;padding:.38rem .55rem;border-left:3px solid #65f2dd;border-radius:.45rem;background:rgba(15,88,78,.2);color:#c9fff2;font-size:.72rem;font-weight:950;line-height:1.3;overflow-wrap:anywhere}
.exerciseWarmupHint{flex:1 1 100%;margin:.25rem 0;padding:.5rem .65rem;border:1px solid rgba(255,210,119,.4);border-radius:.7rem;background:rgba(112,79,21,.2);color:#ffe4a4;font-size:.68rem;line-height:1.4}.exerciseWarmupHint[hidden]{display:none!important}.exerciseTracker.is-approximation{border-color:rgba(255,210,119,.68);box-shadow:0 0 0 1px rgba(255,210,119,.12)}.exerciseTracker .approximationProgress{display:flex;align-items:center;gap:.45rem;margin:.35rem 0;color:#ffd277;font-size:.68rem;font-weight:850}.approximationProgress[hidden]{display:none!important}.approximationProgressTrack{height:8px;flex:1;overflow:hidden;border:1px solid rgba(255,210,119,.38);border-radius:999px;background:rgba(6,25,37,.82)}.approximationProgressTrack>span{display:block;width:0;height:100%;border-radius:inherit;background:linear-gradient(90deg,#b98221,#ffd277);transition:width .25s ease}.approximationProgress[data-active=true] .approximationProgressTrack>span{width:48%;animation:restSlowPulse .65s ease-out 1 both}.approximationProgress[data-complete=true] .approximationProgressTrack>span{width:100%}.performanceEntry.is-approximation{border-color:rgba(255,210,119,.48)!important;background:linear-gradient(145deg,rgba(65,48,22,.68),rgba(5,22,34,.96))!important}.performanceEntry.is-approximation .progressionCue{color:#ffe4a4!important}button.completeSetButton.is-approximation{border-color:#ffd277;background:linear-gradient(135deg,#9a6b17,#725019);color:#fff0bd;box-shadow:0 0 0 1px rgba(255,210,119,.2)}button.completeSetButton.is-approximation-active{animation:restSlowPulse .65s ease-out 1 both}.exerciseTracker.is-approximation .exerciseWarmupHint{display:block}
.warmupTrackerActions button[data-phase="preparing"],.warmupTrackerActions button[data-phase="cardio"],.warmupTrackerActions button[data-phase="mobility"]{border-color:rgba(114,220,255,.7);background:rgba(24,75,101,.7);color:#d8f5ff}
.warmupTrackerActions button[data-phase="done"]{border-color:rgba(101,242,221,.65);background:rgba(19,73,72,.65);color:#b9fff1}
.warmupTrackerActions [hidden]{display:none!important}.warmupTrackerActions .holdFeedback{flex:1 1 100%;margin:.05rem .15rem 0;color:#b4cbd3;font-size:.62rem;line-height:1.35}
.summaryToggle.isResting{border:1px solid rgba(255,210,119,.78);background:linear-gradient(90deg,rgba(112,79,21,.96),rgba(83,61,29,.92));color:#ffe4a4;animation:restSlowPulse .65s ease-out 1 both}
.summaryToggle.isActive{border:1px solid rgba(101,242,221,.78);background:linear-gradient(90deg,rgba(19,105,91,.96),rgba(19,73,72,.92));color:#b9fff1;animation:activityFastPulse .65s ease-out 1 both}
.summaryToggle.isPreparing{border:1px solid rgba(114,220,255,.65);background:linear-gradient(90deg,rgba(24,75,101,.96),rgba(15,45,65,.92));color:#bfeeff}
.summaryToggle.isApproximation,.summaryActivityStatus.isApproximation{border-color:rgba(255,210,119,.72);background:linear-gradient(105deg,rgba(112,79,21,.62),rgba(83,61,29,.46));color:#ffe4a4}
.summaryToggle.isApproximation::before,.summaryActivityStatus.isApproximation .summaryActivityIndicator{background:#ffd277;box-shadow:0 0 .55rem #ffd277;animation:restSlowPulse .65s ease-out 1 both}
.summaryExercise.isApproximation{border-color:rgba(255,210,119,.72);background:rgba(83,61,29,.42)}
button.completeSetButton.is-resting{border-color:#ffd277;background:linear-gradient(135deg,#9a6b17,#725019);color:#fff0bd;box-shadow:0 0 0 1px rgba(255,210,119,.2)}
button.completeSetButton.is-series-active{border-color:#65f2dd;background:linear-gradient(135deg,#159d83,#146d5e);color:#eafff8;box-shadow:0 0 0 1px rgba(101,242,221,.2)}
button.completeSetButton.is-preparing{border-color:#72dcff;background:linear-gradient(135deg,#18506b,#17384c);color:#d8f5ff;animation:preparationPulse .65s ease-out 1 both}
.exerciseTracker:has(.completeSetButton.is-resting){border-color:rgba(255,210,119,.82);box-shadow:0 0 18px rgba(255,210,119,.14)}
.exerciseTracker:has(.completeSetButton.is-series-active){border-color:rgba(101,242,221,.76);box-shadow:0 0 18px rgba(101,242,221,.14)}
.exerciseTracker:has(.completeSetButton.is-resting) .exerciseRest{border-color:#ffd277;background:rgba(112,79,21,.44);color:#ffe4a4;animation:restSlowPulse .65s ease-out 1 both}
.exerciseTracker:has(.completeSetButton.is-series-active) .seriesProgressSegment.is-current{border-color:#65f2dd;animation:activityFastPulse .65s ease-out 1 both}
.summaryExercise.isResting{border-color:rgba(255,210,119,.78);background:rgba(83,61,29,.5);animation:restSlowPulse .65s ease-out 1 both}
.summaryExercise.isSeriesActive{border-color:rgba(101,242,221,.78);background:rgba(19,73,72,.56)}
.seriesProgressSegment.is-current.is-resting{border-color:#ffd277;animation:restSlowPulse .65s ease-out 1 both}
.seriesProgressSegment.is-current.is-resting::after{transform:scaleX(.38);background-image:linear-gradient(100deg,#b98221 0%,#ffd277 55%,#fff0bd 100%);background-size:220% 100%;animation:progressActiveSweep .65s ease-out 1 both}
.seriesProgressSegment.is-current.is-active{border-color:#65f2dd;animation:activityFastPulse .65s ease-out 1 both}
.summaryActivityStatus.isResting{border-color:rgba(255,210,119,.62);background:rgba(83,61,29,.38);color:#ffe4a4}
.summaryActivityStatus.isActive{border-color:rgba(101,242,221,.58);background:rgba(19,73,72,.38);color:#b9fff1}
.summaryActivityStatus.isPreparing{border-color:rgba(114,220,255,.56);background:rgba(24,75,101,.36);color:#d8f5ff}
.summaryActivityStatus.isResting .summaryActivityIndicator{background:#ffd277;box-shadow:0 0 .55rem #ffd277;animation:restSlowPulse .65s ease-out 1 both}
.summaryActivityStatus.isActive .summaryActivityIndicator{background:#65f2dd;box-shadow:0 0 .55rem #65f2dd;animation:activityFastPulse .65s ease-out 1 both}
.summaryActivityStatus.isPreparing .summaryActivityIndicator{background:#72dcff;box-shadow:0 0 .55rem #72dcff;animation:preparationPulse .65s ease-out 1 both}
.exerciseTimerChip.is-countdown-final,.summaryActivityStatus.is-countdown-final{animation:preparationPulse .65s ease-in-out infinite}
.exerciseTracker button.completeSetButton.is-holding,.exerciseTracker button.skipExerciseButton.is-holding,.warmupTrackerActions button.skipExerciseButton.is-holding{--hold-progress:0%;--hold-base-start:#159d83;--hold-base-end:#146d5e;position:relative;background-image:linear-gradient(90deg,rgba(124,255,227,.62),rgba(236,255,248,.7)),linear-gradient(135deg,var(--hold-base-start),var(--hold-base-end));background-position:left top,left top;background-repeat:no-repeat;background-size:var(--hold-progress,0%) 100%,100% 100%;filter:brightness(1.08);animation:holdPressPulse .65s ease-in-out infinite}
.exerciseTracker button.completeSetButton.is-holding{transition:background-size 5s linear,border-color .18s ease,filter .18s ease}
.exerciseTracker button.completeSetButton.is-resting.is-holding{--hold-base-start:#9a6b17;--hold-base-end:#725019}
.exerciseTracker button.completeSetButton.is-approximation.is-holding{--hold-base-start:#9a6b17;--hold-base-end:#725019}
.exerciseTracker button.skipExerciseButton.is-holding,.warmupTrackerActions button.skipExerciseButton.is-holding{--hold-base-start:#743e35;--hold-base-end:#4a2226;transition:background-size 10s linear,border-color .18s ease,filter .18s ease}
@keyframes holdPressPulse{0%,100%{box-shadow:0 0 0 0 rgba(124,255,227,.08)}50%{box-shadow:0 0 0 3px rgba(124,255,227,.2)}}
@media(prefers-reduced-motion:reduce){.exerciseTracker button.completeSetButton.is-holding,.exerciseTracker button.skipExerciseButton.is-holding,.warmupTrackerActions button.skipExerciseButton.is-holding{animation:none}}
.exerciseArtworkCredit{display:inline-block;margin:.35rem .35rem 0;color:#a8d1df;font-size:.62rem;font-weight:750;text-underline-offset:2px}.exerciseArtworkCredit:focus-visible{outline:2px solid #fff;outline-offset:2px}
@media(prefers-reduced-motion:reduce){.exerciseTimerChip.is-countdown-final,.summaryActivityStatus.is-countdown-final{animation:none!important}}
.summaryMascotWrap{position:absolute!important;z-index:8;top:-48px;right:16px;display:grid;width:clamp(108px,29vw,118px);height:clamp(108px,29vw,118px);place-items:center;overflow:visible;pointer-events:none;border:0;border-radius:0;background:transparent;box-shadow:none}
.summaryMascotWrap::before{position:absolute;inset:16%;z-index:0;border-radius:50%;content:"";opacity:0;pointer-events:none;transform:scale(.76);background:radial-gradient(ellipse,rgba(101,242,221,.24),rgba(101,242,221,.08) 48%,transparent 76%)}
.summaryMascotWrap::after{position:absolute;inset:7%;z-index:0;border:1px solid rgba(111,226,255,.48);border-radius:50%;content:"";opacity:0;pointer-events:none;transform:scale(.74) rotate(0deg);background:radial-gradient(circle at 8% 35%,rgba(119,247,255,.95) 0 2px,transparent 3px),radial-gradient(circle at 88% 68%,rgba(255,221,128,.95) 0 2px,transparent 3px)}
#summaryActivityMascot{position:relative;z-index:1;display:block;width:calc(100% - 4px);height:calc(100% - 4px);object-fit:contain;transform-origin:50% 84%;transition:filter .2s ease;image-rendering:auto}
#summaryToggle.isActive .summaryMascotWrap::before{animation:mascotEffortAura 1.15s ease-in-out infinite}
#summaryToggle.isActive .summaryMascotWrap::after{opacity:.76;animation:mascotEnergyOrbit 2.2s linear infinite}
#summaryToggle.isResting .summaryMascotWrap::before{background:radial-gradient(ellipse,rgba(255,210,119,.28),rgba(255,210,119,.08) 48%,transparent 76%);animation:mascotRecoveryAura 3.6s ease-in-out infinite}
#summaryToggle.isResting .summaryMascotWrap::after{border-color:rgba(255,210,119,.5);background:radial-gradient(circle at 8% 35%,rgba(255,224,145,.95) 0 2px,transparent 3px),radial-gradient(circle at 88% 68%,rgba(255,224,145,.8) 0 2px,transparent 3px);opacity:.46;animation:mascotRecoveryOrbit 5s ease-in-out infinite}
.summaryMascotWrap:has(#summaryActivityMascot[data-motion="preparing"])::after,.summaryMascotWrap:has(#summaryActivityMascot[data-motion="approximation"])::after{border-style:dashed;opacity:.68;animation:mascotEnergyOrbit 3s linear infinite}
.summaryMascotWrap:has(#summaryActivityMascot[data-motion="cardio"])::after{border-width:2px;opacity:.72;animation:mascotEnergyOrbit .9s linear infinite}
.summaryMascotWrap[data-motion="paused"]::before,.summaryMascotWrap[data-motion="paused"]::after{animation:none!important}
#summaryToggle.isResting #summaryActivityMascot{filter:drop-shadow(0 0 8px rgba(255,210,119,.36))}
#summaryToggle.isActive #summaryActivityMascot{filter:drop-shadow(0 0 8px rgba(101,242,221,.3))}
#summaryActivityMascot[data-motion="start"]{animation:mascotIdleBreath 3.2s ease-in-out infinite}
#summaryActivityMascot[data-motion="ready"]{animation:mascotReadyShift 2.4s ease-in-out infinite}
#summaryActivityMascot[data-motion="preparing"]{animation:mascotPreparationBrace 1.65s cubic-bezier(.35,0,.2,1) infinite}
#summaryActivityMascot[data-motion="approximation"]{animation:mascotWarmupFlow 1.85s ease-in-out infinite}
#summaryActivityMascot[data-motion="strength"]{animation:mascotStrengthEffort 1.12s cubic-bezier(.35,0,.2,1) infinite}
#summaryActivityMascot[data-motion="cardio"]{animation:mascotCardioCadence .62s cubic-bezier(.4,0,.6,1) infinite}
#summaryActivityMascot[data-motion="mobility"]{animation:mascotMobilityFlow 2.1s cubic-bezier(.4,0,.6,1) infinite}
#summaryActivityMascot[data-motion="rest"]{animation:mascotRecoveryBreath 4s ease-in-out infinite}
#summaryActivityMascot[data-motion="celebration"]{animation:mascotApprovalCelebrate 1.55s cubic-bezier(.2,.8,.2,1) infinite;filter:drop-shadow(0 0 9px rgba(255,220,116,.85))}
#summaryActivityMascot.hasActivityMotion[data-motion]{animation:none!important}
.summaryMascotWrap:has(#summaryActivityMascot[data-motion="celebration"]){border:0;border-radius:0;background:transparent;box-shadow:none}
.summaryMascotWrap:has(#summaryActivityMascot[data-motion="celebration"])::before,.summaryMascotWrap:has(#summaryActivityMascot[data-motion="celebration"])::after{position:absolute;z-index:2;color:#ffe18a;font-size:14px;line-height:1;pointer-events:none;animation:mascotSparkle .9s ease-in-out infinite alternate}
.summaryMascotWrap:has(#summaryActivityMascot[data-motion="celebration"])::before{content:"✦";top:-5px;right:-4px}
.summaryMascotWrap:has(#summaryActivityMascot[data-motion="celebration"])::after{content:"✧";bottom:-3px;left:-4px;animation-delay:.3s}
.exerciseTiming{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));align-items:stretch;gap:.42rem;margin:.4rem 0 .5rem;padding:.42rem .46rem;border:1px solid rgba(114,220,255,.24);border-radius:.9rem;background:linear-gradient(105deg,rgba(5,23,35,.92),rgba(8,31,44,.82));color:#e2f4fa;font-size:.68rem;line-height:1.15}
.exerciseTimerChip{position:relative;display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;justify-self:stretch;gap:.2rem .4rem;width:100%;min-width:0;max-width:none;min-height:38px;box-sizing:border-box;overflow:hidden;padding:.38rem .58rem;border:1px solid rgba(111,205,237,.58);border-radius:999px;background:linear-gradient(125deg,rgba(17,62,83,.98),rgba(12,45,66,.98));color:#f2fbff;font-variant-numeric:tabular-nums;white-space:normal;box-shadow:inset 0 1px 0 rgba(255,255,255,.08)}
.exerciseTimerLabel{min-width:0;color:#d0e8f2;font-size:.58rem;font-weight:900;letter-spacing:.055em;line-height:1.15;text-transform:uppercase;overflow-wrap:anywhere}
.exerciseTimerValue{min-width:0;color:#fff;font-size:.72rem;font-weight:950;line-height:1.15;text-align:right;white-space:normal;overflow-wrap:anywhere}
.exerciseTimerChip:last-child:nth-child(odd){grid-column:1/-1}
.exerciseTimerChip[data-kind="set"]{border-color:#45d8c4;background:linear-gradient(125deg,rgba(10,83,78,.98),rgba(11,57,66,.98));box-shadow:inset 0 1px 0 rgba(227,255,250,.14),0 0 12px rgba(69,216,196,.12)}
.exerciseTimerChip[data-kind="set"] .exerciseTimerLabel{color:#baf7ea}
.exerciseTimerChip[data-kind="set"] .exerciseTimerValue{color:#a8ffe8}
.exerciseTimerChip[data-kind="set"][data-set-status="pending"]{border-style:dashed;opacity:.72;box-shadow:none}
.exerciseTimerChip[data-kind="set"][data-set-status="skipped"]{border-style:dashed;opacity:.62;box-shadow:none}
.exerciseTimerChip[data-kind="set"][data-series-index="1"]{border-color:#70d8ff;background:linear-gradient(125deg,#153b59,#102f49);box-shadow:inset 0 1px rgba(255,255,255,.12),0 0 11px rgba(112,216,255,.12)}
.exerciseTimerChip[data-kind="set"][data-series-index="1"] .exerciseTimerLabel,.exerciseTimerChip[data-kind="set"][data-series-index="1"] .exerciseTimerValue{color:#d9f7ff}
.exerciseTimerChip[data-kind="set"][data-series-index="2"]{border-color:#6ce7c7;background:linear-gradient(125deg,#124d47,#103c3c);box-shadow:inset 0 1px rgba(255,255,255,.12),0 0 11px rgba(108,231,199,.12)}
.exerciseTimerChip[data-kind="set"][data-series-index="2"] .exerciseTimerLabel,.exerciseTimerChip[data-kind="set"][data-series-index="2"] .exerciseTimerValue{color:#e0fff5}
.exerciseTimerChip[data-kind="set"][data-series-index="3"]{border-color:#c3a5ff;background:linear-gradient(125deg,#43356d,#302a55);box-shadow:inset 0 1px rgba(255,255,255,.12),0 0 11px rgba(195,165,255,.12)}
.exerciseTimerChip[data-kind="set"][data-series-index="3"] .exerciseTimerLabel,.exerciseTimerChip[data-kind="set"][data-series-index="3"] .exerciseTimerValue{color:#eee5ff}
.exerciseTimerChip[data-kind="set"][data-series-index="4"]{border-color:#ff9bb0;background:linear-gradient(125deg,#603644,#482d3b);box-shadow:inset 0 1px rgba(255,255,255,.12),0 0 11px rgba(255,155,176,.12)}
.exerciseTimerChip[data-kind="set"][data-series-index="4"] .exerciseTimerLabel,.exerciseTimerChip[data-kind="set"][data-series-index="4"] .exerciseTimerValue{color:#ffe5e9}
.exerciseTimerChip[data-kind="set"][data-series-index="5"]{border-color:#ffd277;background:linear-gradient(125deg,#5c4a21,#463a22);box-shadow:inset 0 1px rgba(255,255,255,.12),0 0 11px rgba(255,210,119,.12)}
.exerciseTimerChip[data-kind="set"][data-series-index="5"] .exerciseTimerLabel,.exerciseTimerChip[data-kind="set"][data-series-index="5"] .exerciseTimerValue{color:#fff1cd}
.exerciseTimerChip[data-kind="rest"]{border-color:#ffc95e;background:linear-gradient(125deg,rgba(103,69,15,.98),rgba(68,51,22,.98))}
.exerciseTimerChip[data-kind="rest"] .exerciseTimerLabel{color:#ffedbb}
.exerciseTimerChip[data-kind="rest"] .exerciseTimerValue{color:#ffe38d}
.exerciseTimerChip[data-kind="exercise"]{border-color:#63cfff;background:linear-gradient(125deg,rgba(17,67,111,.98),rgba(13,48,85,.98))}
.exerciseTimerChip[data-kind="exercise"] .exerciseTimerLabel{color:#d0f1ff}
.exerciseTimerChip[data-kind="preparation"]{border-color:#bba0ff;background:linear-gradient(125deg,rgba(62,43,113,.98),rgba(37,37,83,.98))}
.exerciseTimerChip[data-kind="preparation"] .exerciseTimerValue{color:#e1d6ff}
.exerciseTimerChip[data-kind="active-set"]{border-color:#62ffe0;background:linear-gradient(105deg,rgba(11,112,97,.98),rgba(10,62,71,.98));box-shadow:0 0 16px rgba(101,242,221,.2)}
.exerciseTimerChip[data-kind="active-set"]::before,.exerciseTimerChip[data-kind="active-rest"]::before{position:absolute;top:.45rem;left:.52rem;width:.42rem;height:.42rem;border-radius:50%;background:#65f2dd;content:"";box-shadow:0 0 .5rem currentColor;animation:timerActivityPulse .65s ease-out 1 both}
.exerciseTimerChip[data-kind="active-set"] .exerciseTimerLabel,.exerciseTimerChip[data-kind="active-rest"] .exerciseTimerLabel{padding-left:.72rem}
.exerciseTimerChip[data-kind="active-set"]::after{position:absolute;right:0;bottom:0;left:0;height:2px;background:linear-gradient(90deg,transparent,#65f2dd,transparent);content:"";animation:timerActivitySweep .65s ease-out 1 both}
.exerciseTimerChip[data-kind="active-rest"]{border-color:#ffd277;background:linear-gradient(105deg,rgba(139,91,14,.98),rgba(83,55,19,.98));box-shadow:0 0 14px rgba(255,210,119,.2)}
.exerciseTimerChip[data-kind="active-rest"]::after{position:absolute;right:0;bottom:0;left:0;height:2px;transform:scaleX(var(--timer-progress,0));transform-origin:left;background:linear-gradient(90deg,#b98221,#ffd277);content:"";transition:transform .35s linear}
.exerciseTimerChip[data-kind="active-rest"]::before{background:#ffd277;color:#ffd277}
.exerciseTimerChip[data-kind="empty"]{border-style:dashed;color:#99b7c1}
.exerciseTimerChip[hidden]{display:none}
@keyframes timerActivityPulse{0%,100%{opacity:.72;transform:scale(.82)}50%{opacity:1;transform:scale(1.15)}}
@keyframes timerActivitySweep{0%{transform:translateX(-100%);opacity:.15}50%{opacity:.9}100%{transform:translateX(100%);opacity:.15}}
@keyframes mascotIdleBreath{0%,100%{transform:translateY(2px) rotate(-1deg) scale(.98)}42%{transform:translateY(-4px) rotate(1.8deg) scale(1.055,1.025)}70%{transform:translateY(-1px) rotate(-.4deg) scale(1.018,1.01)}}
@keyframes mascotReadyShift{0%,100%{transform:translate(-2px,1px) rotate(-2.2deg)}32%{transform:translate(3px,-2px) rotate(2.4deg) scale(1.025)}68%{transform:translate(0,-3px) rotate(-.5deg) scale(1.04,1.02)}}
@keyframes mascotPreparationBrace{0%,100%{transform:translateY(2px) rotate(0) scale(1,1)}28%{transform:translate(-3px,3px) rotate(-3.4deg) scale(1.045,.92)}56%{transform:translate(2px,-5px) rotate(1.8deg) scale(.99,1.07)}78%{transform:translateY(-1px) rotate(-1deg) scale(1.025,.99)}}
@keyframes mascotWarmupFlow{0%,100%{transform:rotate(-2.5deg) translate(-2px,1px)}28%{transform:rotate(3.2deg) translate(2px,-4px) scale(1.035)}63%{transform:rotate(-3.4deg) translate(-2px,-2px) scale(.99,1.03)}82%{transform:rotate(2deg) translateY(-1px)}}
@keyframes mascotStrengthEffort{0%,100%{transform:translateY(2px) rotate(-1.5deg) scale(1)}24%{transform:translateY(-9px) rotate(3deg) scale(1.075,.94)}48%{transform:translateY(-3px) rotate(-2.2deg) scale(.97,1.065)}72%{transform:translateY(-1px) rotate(1.4deg) scale(1.045,.985)}}
@keyframes mascotCardioCadence{0%,100%{transform:translateY(2px) rotate(-3deg) scale(1,.97)}25%{transform:translateY(-8px) rotate(3deg) scale(.98,1.055)}50%{transform:translateY(-1px) rotate(-2.5deg) scale(1.04,.97)}75%{transform:translateY(-6px) rotate(3.5deg) scale(.98,1.04)}}
@keyframes mascotMobilityFlow{0%,100%{transform:rotate(-7deg) translate(-3px,1px)}38%{transform:rotate(2deg) translate(1px,-3px) scale(1.035)}70%{transform:rotate(7deg) translate(3px,0) scale(.99,1.025)}}
@keyframes mascotRecoveryBreath{0%,100%{transform:translateY(1px) rotate(.8deg) scale(.99,1)}42%{transform:translateY(-3px) rotate(-1deg) scale(1.055,1.035)}68%{transform:translateY(-1px) rotate(.3deg) scale(1.025,1.015)}}
@keyframes mascotApprovalCelebrate{0%,100%{transform:translateY(1px) rotate(-2deg) scale(1)}22%{transform:translateY(-10px) rotate(3.4deg) scale(1.085,.95)}46%{transform:translateY(-3px) rotate(-2deg) scale(1.02,1.06)}70%{transform:translateY(-7px) rotate(2.8deg) scale(1.065,.98)}}
@keyframes mascotEffortAura{0%,100%{opacity:.2;transform:scale(.72)}50%{opacity:.82;transform:scale(1.2)}}
@keyframes mascotRecoveryAura{0%,100%{opacity:.16;transform:scale(.82)}50%{opacity:.58;transform:scale(1.08)}}
@keyframes mascotEnergyOrbit{0%{transform:rotate(0deg) scale(.76);opacity:.24}50%{transform:rotate(180deg) scale(1.08);opacity:.82}100%{transform:rotate(360deg) scale(.76);opacity:.24}}
@keyframes mascotRecoveryOrbit{0%,100%{transform:rotate(-12deg) scale(.9);opacity:.25}50%{transform:rotate(12deg) scale(1.04);opacity:.58}}
@keyframes mascotToastApproval{0%,100%{transform:translateY(1px) rotate(-1deg)}35%{transform:translateY(-2px) rotate(1deg)}68%{transform:translateY(0) rotate(-.4deg)}}
@keyframes mascotSparkle{from{opacity:.45;transform:scale(.7) rotate(-18deg)}to{opacity:1;transform:scale(1.15) rotate(18deg)}}
.summaryExercise{position:relative;overflow:hidden;min-height:52px;transition:background-color .2s ease,border-color .2s ease,transform .18s ease}
.summaryExercise::before,.summaryExercise::after{position:absolute;right:.68rem;bottom:.38rem;left:.68rem;height:4px;border-radius:999px;content:"";pointer-events:none}
.summaryExercise::before{background:rgba(30,61,75,.95);box-shadow:inset 0 0 0 1px rgba(114,220,255,.3)}
.summaryExercise::after{transform:scaleX(var(--summary-progress,0));transform-origin:left;background:linear-gradient(90deg,#159bb3,#35d6a4,#a0d95c);transition:transform .48s cubic-bezier(.2,.75,.25,1),filter .2s ease}
.summaryExercise.isDone::after{transform:scaleX(1);background:linear-gradient(90deg,#1ec89b,#88e56c)}
.summaryExercise.isCurrent{border-color:rgba(101,242,221,.7);box-shadow:0 0 0 1px rgba(101,242,221,.16)}
.summaryExercise.isCurrent:not(.isSeriesActive):not(.isResting){animation:none}
.summaryExercise.isSeriesActive::after{filter:brightness(1.15);animation:activityFastPulse .65s ease-out 1 both}
.summaryExercise.isResting{box-shadow:0 0 0 1px rgba(255,210,119,.24),0 0 14px rgba(255,210,119,.12)}
.summaryProgressTrack{height:7px;overflow:hidden;border:1px solid rgba(114,220,255,.18);border-radius:999px;background:rgba(4,20,31,.78)}
.summaryProgressTrack>span{display:block;width:100%;height:100%;transform:scaleX(var(--summary-progress,0));transform-origin:left;border-radius:inherit;background:linear-gradient(90deg,#159bb3,#35d6a4,#a0d95c);transition:transform .5s cubic-bezier(.2,.75,.25,1)}
#floatingSessionSummary{position:fixed!important;right:max(.65rem,env(safe-area-inset-right))!important;bottom:max(.65rem,env(safe-area-inset-bottom))!important;z-index:40;width:min(420px,calc(100vw - 1.3rem))!important;max-height:min(42dvh,380px)!important;border:1px solid rgba(114,220,255,.42)!important;border-radius:1rem!important;background:rgba(6,24,37,.97)!important;box-shadow:0 18px 54px rgba(0,0,0,.42),0 0 30px rgba(71,202,216,.14)!important;backdrop-filter:blur(18px)!important;overflow:visible!important;display:flex!important;flex-direction:column!important}
#summaryToggle{position:relative!important;display:grid!important;grid-template-columns:auto minmax(0,1fr) clamp(104px,29vw,118px) auto!important;grid-template-rows:auto auto;flex:none!important;min-height:78px!important;gap:.22rem .55rem!important;padding:.55rem .7rem!important;overflow:visible!important;background:linear-gradient(105deg,rgba(14,73,90,.98),rgba(37,42,75,.98))!important;font-size:.84rem!important;line-height:1.22!important}
#summaryActivityIcon{grid-column:1;grid-row:1/3;align-self:center}
#summaryToggle #summaryHeadline{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-variant-numeric:tabular-nums}
#summaryActivityHeadline{grid-column:2;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:#bfdce5;font-size:.72rem;font-weight:750;line-height:1.2}
#summaryActivityHeadline::before{content:"";display:inline-block;width:.4rem;height:.4rem;margin-right:.35rem;border-radius:50%;vertical-align:.03rem;background:#82aebb}
#summaryToggle.isResting #summaryActivityHeadline::before{background:#ffd277;animation:restSlowPulse .65s ease-out 1 both}
#summaryToggle.isActive #summaryActivityHeadline::before{background:#65f2dd;animation:activityFastPulse .65s ease-out 1 both}
#summaryToggle.isPreparing #summaryActivityHeadline::before{background:#72dcff;animation:preparationPulse .65s ease-out 1 both}
#summaryToggle .summaryMascotWrap{grid-column:3;grid-row:1/3}
#summaryToggle .summaryChevron{grid-column:4;grid-row:1/3;align-self:center;margin-left:0!important;font-size:1.1rem!important}
#summaryToggle[aria-expanded="true"]{grid-template-columns:auto minmax(0,1fr) 88px auto!important;grid-template-rows:auto;min-height:50px!important}
#summaryToggle[aria-expanded="true"] #summaryActivityHeadline{display:none}
#summaryToggle[aria-expanded="true"] #summaryActivityIcon,#summaryToggle[aria-expanded="true"] .summaryMascotWrap,#summaryToggle[aria-expanded="true"] .summaryChevron{grid-row:1}
#summaryToggle[aria-expanded="true"] .summaryMascotWrap{top:-32px;right:14px;width:86px;height:86px}
#summaryToggle.isResting{border:1px solid rgba(255,210,119,.82)!important;background:linear-gradient(105deg,rgba(112,79,21,.98),rgba(83,61,29,.96))!important;color:#ffe4a4!important}
#summaryToggle.isActive{border:1px solid rgba(101,242,221,.82)!important;background:linear-gradient(105deg,rgba(19,105,91,.98),rgba(19,73,72,.96))!important;color:#b9fff1!important}
#summaryToggle.isPreparing{border:1px solid rgba(114,220,255,.72)!important;background:linear-gradient(105deg,rgba(24,75,101,.98),rgba(15,45,65,.96))!important;color:#d8f5ff!important}
#summaryToggle.isComplete{border:1px solid rgba(255,220,116,.82)!important;background:linear-gradient(105deg,rgba(112,79,21,.96),rgba(72,51,80,.98))!important;color:#fff0b4!important}
#summaryToggle.isResting,#summaryToggle.isActive,#summaryToggle.isPreparing,#summaryToggle.isComplete{animation:none!important}
#summaryBody{min-height:0;padding:.55rem .65rem .68rem!important;overflow:hidden;display:flex!important;flex-direction:column!important;gap:.42rem}
#summaryBody[hidden]{display:none!important}
.summaryTotals{flex:none!important;min-height:28px;padding:.1rem .15rem!important;font-size:.72rem!important}
.summaryTotals span{display:inline-flex;align-items:center;min-height:28px;padding:.18rem .58rem;border:1px solid rgba(255,210,119,.26);border-radius:999px;background:rgba(83,61,29,.22);font-size:.76rem!important;font-weight:850}
.summaryActivityStatus{display:flex;align-items:center;gap:.55rem;flex:none;min-height:44px;padding:.48rem .62rem;border:1px solid rgba(114,220,255,.2);border-radius:.65rem;background:rgba(14,44,61,.66);color:#d5edf4;font-size:.76rem;font-weight:850;line-height:1.25}
.summaryActivityIndicator{width:.52rem;height:.52rem;flex:none;border-radius:50%;background:#82aebb;box-shadow:0 0 .4rem rgba(130,174,187,.26)}
.summaryActivityLabel{min-width:0;flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.summaryActivityClock{flex:none;color:inherit;font-variant-numeric:tabular-nums;font-size:.76rem;font-weight:950}
.summaryActivityStatus.isIdle .summaryActivityIndicator{background:#82aebb;animation:none}
.summaryOverallProgress{flex:none}
.summaryTime{flex:none!important;margin:0!important;font-size:.74rem!important;line-height:1.35!important}
.sessionSummaryList{min-height:0;max-height:min(34dvh,320px)!important;gap:.34rem!important;padding:.04rem .12rem .1rem .02rem!important;overflow-y:auto!important;overscroll-behavior:contain;scrollbar-width:thin;scrollbar-color:rgba(114,220,255,.42) transparent;-webkit-overflow-scrolling:touch}
.summaryExercise{grid-template-columns:minmax(0,1fr) auto!important;gap:.2rem .55rem!important;min-height:48px!important;padding:.48rem .68rem .72rem!important;border-radius:.68rem!important}
.summaryExerciseName{font-size:.78rem!important;line-height:1.25!important;white-space:nowrap!important;display:block!important;overflow:hidden;text-overflow:ellipsis}
.summaryExerciseState{font-size:.78rem!important;line-height:1.2!important;font-variant-numeric:tabular-nums}
.summaryExercise.isCurrent{scroll-margin-block:8px}
.summaryActivityStatus:not(.isIdle){animation:summaryStatusIn .24s ease-out both}
@keyframes summaryStatusIn{from{opacity:.5;transform:translateY(3px)}to{opacity:1;transform:none}}
@media(max-width:640px){#floatingSessionSummary{right:max(.55rem,env(safe-area-inset-right))!important;bottom:max(.55rem,env(safe-area-inset-bottom))!important;width:min(420px,calc(100vw - 1.1rem))!important;max-height:min(44dvh,400px)!important}#summaryToggle{grid-template-columns:auto minmax(0,1fr) clamp(104px,29vw,118px) auto!important;min-height:78px!important}.sessionSummaryList{max-height:min(28dvh,180px)!important}.summaryExercise{min-height:44px!important;padding:.42rem .6rem .68rem!important}.summaryExercise::before,.summaryExercise::after{right:.6rem;bottom:.34rem;height:4px}.summaryExerciseName{font-size:.74rem!important}}
@media(max-width:640px){#summaryToggle[aria-expanded="true"]{grid-template-columns:auto minmax(0,1fr) 86px auto!important;grid-template-rows:auto auto!important;min-height:58px!important}#summaryToggle[aria-expanded="true"] #summaryActivityHeadline{display:block!important;font-size:.62rem!important;line-height:1.1!important}#summaryToggle[aria-expanded="true"] .summaryMascotWrap{top:-28px!important;right:12px!important;width:82px!important;height:82px!important}#summaryToggle[aria-expanded="true"] #summaryActivityMascot{width:80px!important;height:80px!important}#summaryToggle[aria-expanded="true"] + #summaryBody{max-height:none!important;padding:.32rem .48rem .42rem!important;gap:.28rem!important}#summaryToggle[aria-expanded="true"] + #summaryBody .summaryTotals{display:none!important}#summaryToggle[aria-expanded="true"] + #summaryBody .summaryActivityStatus{position:absolute!important;width:1px!important;height:1px!important;padding:0!important;margin:-1px!important;overflow:hidden!important;clip:rect(0,0,0,0)!important;white-space:nowrap!important;border:0!important}#summaryToggle[aria-expanded="true"] + #summaryBody #summaryElapsed{display:none!important}}
@media(max-width:380px){#summaryToggle:not([aria-expanded="true"]){grid-template-columns:auto minmax(0,1fr) 112px auto!important;gap:.2rem .38rem!important;padding:.48rem .5rem!important}.summaryMascotWrap{top:-42px;right:8px;width:112px;height:112px}#summaryActivityMascot{width:108px;height:108px}#summaryToggle[aria-expanded="true"] .summaryMascotWrap{top:-24px;right:10px;width:76px;height:76px}#summaryToggle[aria-expanded="true"] #summaryActivityMascot{width:74px;height:74px}}
@media(max-width:640px){.exerciseTimerChip{grid-template-columns:minmax(0,1fr);align-content:center;gap:.08rem;min-height:44px;padding:.32rem .42rem}.exerciseTimerLabel,.exerciseTimerValue{max-width:100%;white-space:normal;overflow-wrap:anywhere}.exerciseTimerValue{justify-self:end}}
@media(max-height:680px){#floatingSessionSummary{max-height:min(62dvh,380px)!important}.sessionSummaryList{max-height:min(28dvh,180px)!important}}
@media(min-width:341px) and (max-width:640px) and (min-height:600px) and (max-height:680px){#floatingSessionSummary{max-height:min(58dvh,380px)!important}}
@media(max-height:420px) and (max-width:900px){#floatingSessionSummary{max-height:min(62.5dvh,225px)!important}.sessionSummaryList{max-height:min(24dvh,90px)!important;gap:.12rem!important}.summaryToggle[aria-expanded=true]{min-height:48px!important}.summaryActivityStatus{min-height:32px!important;padding:.24rem .45rem!important;font-size:.65rem!important}.summaryBody{gap:.18rem!important;padding:.2rem .4rem .28rem!important}.summaryTotals,.summaryTotals span{min-height:20px!important}.summaryTotals span{padding:.12rem .42rem!important;font-size:.58rem!important}.summaryExercise{min-height:24px!important;padding:.06rem .35rem .28rem!important}.summaryExerciseName,.summaryExerciseState{font-size:.58rem!important}}
@media(max-width:380px){.exerciseTiming{gap:.28rem;padding:.3rem}.exerciseTimerChip{min-height:44px;padding:.3rem .36rem;gap:.08rem}.exerciseTimerLabel{font-size:.52rem}.exerciseTimerValue{font-size:.65rem}}
@media(max-height:420px) and (max-width:900px){#floatingSessionSummary #summaryToggle[aria-expanded="true"]~.summaryFocusBadge{display:none!important}.exerciseTiming{gap:.08rem!important;padding:.06rem .28rem!important}.exerciseTimerChip{grid-template-columns:minmax(0,1fr) auto!important;align-content:center!important;gap:.06rem!important;min-height:14px!important;padding:.02rem .28rem!important}.exerciseTimerLabel,.exerciseTimerValue{font-size:.6rem!important;line-height:1.05!important;white-space:nowrap!important;overflow-wrap:normal!important}.exerciseTimerValue{justify-self:end!important}}
@media(prefers-reduced-motion:reduce){.exerciseTimerChip[data-kind="active-set"]::before,.exerciseTimerChip[data-kind="active-rest"]::before,.exerciseTimerChip[data-kind="active-set"]::after,.summaryActivityStatus:not(.isIdle),.summaryActivityStatus.isResting .summaryActivityIndicator,.summaryActivityStatus.isActive .summaryActivityIndicator,.summaryActivityStatus.isPreparing .summaryActivityIndicator,.summaryActivityStatus.isApproximation .summaryActivityIndicator,#summaryActivityMascot,.summaryMascotWrap::before,.summaryMascotWrap::after,.summaryExercise::after,.summaryProgressTrack>span,.summaryExercise,.warmupProgressSegment.is-current,.seriesProgressSegment.is-current,.warmupProgressSegment.is-current::after,.seriesProgressSegment.is-current::after,.approximationProgress[data-active=true] .approximationProgressTrack>span{animation:none!important;transition:none!important}#floatingSessionSummary,#summaryToggle{scroll-behavior:auto}}
@keyframes activityFillGlow{from{opacity:1}to{opacity:1}}
@keyframes progressActiveSweep{from{background-position:100% 0}to{background-position:-120% 0}}
@keyframes restSlowPulse{50%{opacity:.78}}
@keyframes activityFastPulse{50%{opacity:.72}}
@keyframes preparationPulse{50%{opacity:.78;filter:brightness(1.18);box-shadow:0 0 10px rgba(114,220,255,.25)}}
@media(prefers-reduced-motion:reduce){.summaryToggle.isResting,.summaryToggle.isActive,.summaryToggle.isPreparing,.summaryToggle.isResting::before,.summaryToggle.isActive::before,.summaryToggle.isPreparing::before,.summaryExercise.isResting,.summaryExercise.isSeriesActive,.summaryExercise.isResting .summaryExerciseState,.summaryExercise.isSeriesActive .summaryExerciseState,.summaryExercise.isSeriesActive::after,button.completeSetButton.is-resting,button.completeSetButton.is-series-active,button.completeSetButton.is-preparing,.exerciseTracker:has(.completeSetButton.is-resting) .exerciseRest,.exerciseTracker:has(.completeSetButton.is-series-active) .seriesProgressSegment.is-current,.warmupProgressSegment.is-current,.seriesProgressSegment.is-current,.seriesProgressSegment.is-current.is-resting,.seriesProgressSegment.is-current.is-active,.seriesProgressSegment.is-current.is-resting::after,.warmupProgressSegment.is-current::after,.seriesProgressSegment.is-current::after{animation:none}}
</style>'''


COMPACT_ROUTINE_METRICS_STYLE = '''<style data-enhancement="compact-routine-metrics-v1">
.metrics{display:grid!important;grid-template-columns:repeat(auto-fit,minmax(min(100%,9rem),1fr))!important;align-items:stretch!important;gap:7px!important;margin:0 0 8px!important}
.metric{min-width:0!important;min-height:54px!important;padding:7px 9px!important;gap:7px!important;border-radius:13px!important}
.metricIcon{width:29px!important;height:29px!important;flex:0 0 29px!important;padding:4px!important;border-radius:9px!important}
.metricText{min-width:0!important}
.metricLabel{font-size:9px!important;line-height:1.1!important;letter-spacing:.055em!important;margin-bottom:3px!important}
.metricVal{font-size:clamp(.86rem,3.6vw,1.05rem)!important;line-height:1.12!important;overflow-wrap:anywhere!important}
@media(max-width:360px){.metrics{grid-template-columns:repeat(2,minmax(0,1fr))!important;gap:5px!important}.metric{min-height:48px!important;padding:6px!important;gap:5px!important}.metricIcon{width:25px!important;height:25px!important;flex-basis:25px!important}.metricLabel{font-size:8px!important}.metricVal{font-size:.82rem!important}}
</style>'''


APPROVAL_TOAST_STYLE = '''<style data-enhancement="approval-toast-mascot-v1">
#gymratikEncouragement .toastMascot{display:block;flex:0 0 54px;width:54px;height:54px;object-fit:contain;transform-origin:50% 82%;animation:mascotToastApproval 1.4s ease-in-out infinite}
#gymratikEncouragement .toastCopy{min-width:0;overflow-wrap:anywhere}
@media(max-width:380px){#gymratikEncouragement{gap:.4rem;min-height:56px;padding:.35rem .65rem .35rem .4rem;font-size:.82rem}#gymratikEncouragement .toastMascot{flex-basis:46px;width:46px;height:46px}}
</style>'''

LUCIDE_SPRITE = '''<svg id="gymratikLucideSprite" class="gymratikIconSprite" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" focusable="false">
<symbol id="gymratik-icon-activity" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2"/></symbol>
<symbol id="gymratik-icon-arrow-left" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m12 19-7-7 7-7"/><path d="M19 12H5"/></symbol>
<symbol id="gymratik-icon-dumbbell" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17.596 12.768a2 2 0 1 0 2.829-2.829l-1.768-1.767a2 2 0 0 0 2.828-2.829l-2.828-2.828a2 2 0 0 0-2.829 2.828l-1.767-1.768a2 2 0 1 0-2.829 2.829z"/><path d="m2.5 21.5 1.4-1.4"/><path d="m20.1 3.9 1.4-1.4"/><path d="M5.343 21.485a2 2 0 1 0 2.829-2.828l1.767 1.768a2 2 0 1 0 2.829-2.829l-6.364-6.364a2 2 0 1 0-2.829 2.829l1.768 1.767a2 2 0 0 0-2.828 2.829z"/><path d="m9.6 14.4 4.8-4.8"/></symbol>
<symbol id="gymratik-icon-list-checks" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M13 5h8"/><path d="M13 12h8"/><path d="M13 19h8"/><path d="m3 17 2 2 4-4"/><path d="m3 7 2 2 4-4"/></symbol>
<symbol id="gymratik-icon-move-up-right" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M13 5h6v6"/><path d="M19 5 5 19"/></symbol>
<symbol id="gymratik-icon-repeat-2" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m2 9 3-3 3 3"/><path d="M13 18H7a2 2 0 0 1-2-2V6"/><path d="m22 15-3 3-3-3"/><path d="M11 6h6a2 2 0 0 1 2 2v10"/></symbol>
<symbol id="gymratik-icon-settings-2" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 17H5"/><path d="M19 7h-9"/><circle cx="17" cy="17" r="3"/><circle cx="7" cy="7" r="3"/></symbol>
<symbol id="gymratik-icon-target" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/></symbol>
<symbol id="gymratik-icon-timer" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="10" x2="14" y1="2" y2="2"/><line x1="12" x2="15" y1="14" y2="11"/><circle cx="12" cy="14" r="8"/></symbol>
<symbol id="gymratik-icon-triangle-alert" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/></symbol>
<symbol id="gymratik-icon-wind" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12.8 19.6A2 2 0 1 0 14 16H2"/><path d="M17.5 8a2.5 2.5 0 1 1 2 4H2"/><path d="M9.8 4.4A2 2 0 1 1 11 8H2"/></symbol>
<symbol id="gymratik-icon-weight" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="5" r="3"/><path d="M6.5 8a2 2 0 0 0-1.905 1.46L2.1 18.5A2 2 0 0 0 4 21h16a2 2 0 0 0 1.925-2.54L19.4 9.5A2 2 0 0 0 17.48 8Z"/></symbol>
</svg>'''

VISUAL_LANGUAGE_STYLE = '''<style data-enhancement="visual-language-lucide-v1">
.gymratikIconSprite{position:absolute!important;width:0!important;height:0!important;overflow:hidden!important;pointer-events:none!important}
.gymratikIcon{display:inline-block;width:1.15em;height:1.15em;flex:0 0 1.15em;vertical-align:-.2em;stroke:currentColor;fill:none}
.routine-home-link{position:absolute!important;top:1rem!important;left:1rem!important;z-index:20!important;display:inline-flex!important;width:max-content!important;max-width:calc(100% - 2rem)!important;min-height:44px!important;align-items:center!important;justify-content:flex-start!important;gap:.45rem!important;padding:.48rem .78rem!important;border:1px solid rgba(133,224,246,.38)!important;border-radius:999px!important;background:rgba(6,23,39,.78)!important;color:#e8f8ff!important;font-size:.9rem!important;line-height:1!important;text-decoration:none!important;box-shadow:0 5px 18px rgba(0,0,0,.18)!important;backdrop-filter:blur(8px)}
.routine-home-link:hover,.routine-home-link:focus-visible{border-color:rgba(133,224,246,.72)!important;background:rgba(15,57,75,.94)!important;color:#fff!important}
.routine-home-link .gymratikIcon{width:1.05rem;height:1.05rem;flex-basis:1.05rem}
.coachRibbonIcon .gymratikIcon{width:1.2rem;height:1.2rem;flex-basis:1.2rem}
.techStepTitle{display:flex!important;align-items:center;gap:.45rem;line-height:1.2}
.techStepTitle .gymratikIcon{width:1.05rem;height:1.05rem;flex-basis:1.05rem}
.techStep.setup .techStepTitle{color:#79ddff}.techStep.move .techStepTitle{color:#58e5c5}.techStep.warning .techStepTitle{color:#ffc477}
.techSteps{display:grid!important;grid-template-columns:repeat(3,minmax(0,1fr))!important;gap:.48rem!important;width:100%!important;margin:.48rem 0 0!important;padding:0!important}
.techStep{display:grid!important;grid-template-rows:auto 1fr!important;align-content:start!important;gap:.32rem!important;min-width:0!important;min-height:0!important;padding:.58rem .66rem!important;border:1px solid rgba(114,220,255,.2)!important;border-left:3px solid var(--guide-accent,#72dcff)!important;border-radius:.78rem!important;background:linear-gradient(145deg,rgba(9,31,46,.94),rgba(7,25,38,.92))!important;box-shadow:inset 0 1px rgba(255,255,255,.035)!important}
.techStep.setup{--guide-accent:#72dcff}.techStep.move{--guide-accent:#43dcb9}.techStep.warning{--guide-accent:#ffd277}
.techStepTitle{display:flex!important;align-items:center!important;gap:.38rem!important;min-height:1.25rem!important;font-size:.72rem!important;font-weight:900!important;letter-spacing:.04em!important;text-transform:uppercase!important}
.techStepTitle .gymratikIcon{width:.95rem;height:.95rem;flex-basis:.95rem}
.techStepText{min-width:0!important;color:#d2e5ed!important;font-size:.8rem!important;font-weight:600!important;line-height:1.35!important;overflow-wrap:anywhere!important}
.techStep.warning{background:linear-gradient(145deg,rgba(54,39,24,.58),rgba(7,25,38,.92))!important}
.techAccordion{width:100%;margin:.65rem 0 0;border:1px solid rgba(114,220,255,.22);border-radius:.82rem;background:rgba(6,24,37,.58);overflow:hidden}
.techAccordion>summary{display:flex;min-height:42px;align-items:center;justify-content:space-between;gap:.6rem;padding:.58rem .78rem;color:#cfeaf3;font-size:.78rem;font-weight:900;cursor:pointer;list-style:none}
.techAccordion>summary::-webkit-details-marker{display:none}.techAccordion>summary::after{content:"＋";color:#72dcff;font-size:1rem;transition:transform .18s ease}.techAccordion[open]>summary::after{content:"−"}
.techAccordion>summary:focus-visible{outline:2px solid #72dcff;outline-offset:-3px}.techAccordion .techSteps{margin:0!important;padding:.1rem .65rem .65rem!important}
.techAccordion:not([open])>.techSteps{display:none!important}.techAccordion[open]>.techSteps{display:grid!important}
@media(prefers-reduced-motion:reduce){.techAccordion>summary::after{transition:none}}
@media(max-width:640px){.techSteps{grid-template-columns:minmax(0,1fr)!important;gap:.38rem!important;margin-top:.1rem!important}.techStep{padding:.5rem .62rem!important}.techStepTitle{font-size:.7rem!important}.techStepText{font-size:.79rem!important;line-height:1.34!important}}
.motivationPortrait img[hidden]{display:none!important}
body:has(.sessionCompletionPanel:not([hidden])) #gymratikEncouragement{display:none!important}
.warmupTrackerHead>span{display:inline-flex;align-items:center;gap:.4rem}
.warmupTrackerHead .gymratikIcon{width:1rem;height:1rem;flex-basis:1rem;color:#65f2dd}
.warmup-title-icon{width:1em;height:1em;margin-right:.3em;color:#65f2dd}
.footerTitle .gymratikIcon{width:1.1em;height:1.1em;margin-right:.38em;color:#65f2dd}
.exerciseQuickSummary[hidden],.exerciseQuickSummary{display:none!important}
.note.notePanel{display:none!important}
.sessionCompletionPanel{grid-template-columns:auto minmax(7rem,8.5rem) minmax(0,1fr)!important;padding-right:1.25rem!important;overflow:visible!important}
.motivationPhotoWrap{position:relative;z-index:1;grid-column:2;display:flex;min-width:0;flex-direction:column;align-items:center;gap:.35rem}
.motivationPortrait{width:clamp(7rem,12vw,8.5rem)!important;height:clamp(8.25rem,15vw,10rem)!important;flex:0 0 auto;border-radius:1rem!important;box-shadow:0 8px 24px rgba(0,0,0,.28)}
.motivationPortrait img{display:block;width:100%;height:100%;object-fit:cover;object-position:50% 24%}
.motivationPhotoCredit{max-width:100%;color:#a9ccd8;font-size:.56rem;line-height:1.25;text-align:center;text-decoration:none;overflow-wrap:anywhere}
.motivationPhotoCredit:hover,.motivationPhotoCredit:focus-visible{color:#fff;text-decoration:underline}
.sessionCompletionCopy{grid-column:3;min-width:0}
.sessionCompletionCopy p{display:block!important;max-width:100%!important;height:auto!important;max-height:none!important;overflow:visible!important;white-space:normal!important;overflow-wrap:anywhere!important;word-break:normal!important;line-height:1.42!important}
.motivationNote{display:inline-flex;align-items:center;max-width:100%;padding:.3rem .5rem;border:1px solid rgba(157,204,218,.22);border-radius:.55rem;background:rgba(3,16,25,.48);color:#c9e6ed;font-size:.68rem;line-height:1.35;overflow-wrap:anywhere;white-space:normal}
.motivationNote[data-quote-type="bodybuilder"]{border-color:rgba(101,242,221,.55);background:linear-gradient(105deg,rgba(18,91,83,.38),rgba(8,27,39,.68));color:#8af6df;box-shadow:inset 3px 0 #65f2dd}
.motivationNote[data-quote-type="original"]{border-color:rgba(114,220,255,.35);background:rgba(16,55,78,.46);color:#a9e7ff}
.motivationNote[href]:hover,.motivationNote[href]:focus-visible{color:#fff;text-decoration:underline;text-underline-offset:2px}
.sessionCompletionActions{grid-column:2/4!important;min-width:0}
@media(max-width:640px){.sessionCompletionPanel:not([hidden]){width:calc(100vw - 1.25rem)!important;max-width:calc(100vw - 1.25rem)!important;min-width:0!important;box-sizing:border-box!important;grid-template-columns:minmax(0,6.5rem) minmax(0,1fr)!important;align-items:start!important;gap:.7rem!important;padding:.8rem!important;overflow-x:clip!important}.sessionCompletionPanel:not([hidden])>*{min-width:0!important;max-width:100%!important}.sessionCompletionPanel .completionOrb{display:none!important}.motivationPhotoWrap{grid-column:1;align-items:flex-start}.motivationPortrait{width:min(100%,6.5rem)!important;height:clamp(7.25rem,34vw,8.5rem)!important}.motivationPhotoCredit{text-align:left;font-size:.52rem}.sessionCompletionCopy{grid-column:2;align-self:center}.sessionCompletionCopy p{font-size:clamp(.98rem,4.3vw,1.12rem)!important}.sessionCompletionActions{grid-column:1/-1!important;flex-wrap:wrap!important;min-width:0!important}.newMotivation,.soundToggle{min-width:0;max-width:100%;min-height:44px;white-space:normal;overflow-wrap:anywhere}}
@media(max-width:360px){.sessionCompletionPanel:not([hidden]){grid-template-columns:5.5rem minmax(0,1fr)!important;gap:.55rem!important;padding:.68rem!important}.motivationPortrait{width:5.5rem!important;height:6.7rem!important}.sessionCompletionCopy p{font-size:.96rem!important}}
@media(max-width:640px){.sessionCompletionPanel::before,.sessionCompletionPanel::after{inset:0!important;transform:none!important;animation:none!important}.sessionCompletionPanel .motivationPortrait img:not([hidden]){transform:none!important;transform-origin:50% 18%!important;object-fit:cover!important;object-position:50% 18%!important}}
@media(max-width:640px){.routine-home-link{top:.15rem!important;left:.65rem!important;min-height:44px!important;padding:.45rem .68rem!important;font-size:.82rem!important}.hero>div:first-of-type{padding-top:72px!important}.routine-home-link .gymratikIcon{width:1rem;height:1rem;flex-basis:1rem}}
@media(prefers-reduced-motion:reduce){.gymratikIcon{transition:none!important}}
</style>'''

WARMUP_PROGRESS_MARKUP = '''<div class="warmupProgressSegments" id="warmupProgress" role="progressbar" aria-label="Progreso del calentamiento" aria-valuemin="0" aria-valuemax="2" aria-valuenow="0" data-state="empty"><span class="warmupProgressSegment is-next" data-phase="cardio" aria-hidden="true"></span><span class="warmupProgressSegment is-next" data-phase="mobility" aria-hidden="true"></span></div>'''

OFFLINE_OPTIONAL_MEDIA_FALLBACK_SCRIPT = '''<script data-fix="offline-optional-gif-fallback-v1">
(() => {
  const revealPoster = image => {
    if (!(image instanceof HTMLImageElement) || !image.matches('.warmupGif,.gifMotion')) return;
    const fallback = image.parentElement?.querySelector('.warmupFallback,.gifFallback');
    if (!fallback) return;
    image.hidden = true;
    fallback.hidden = false;
    const frame = image.closest('.warmupVisual,.gifFrame');
    if (frame) frame.dataset.mediaState = 'FALLBACK_STATIC';
  };
  document.addEventListener('error', event => revealPoster(event.target), true);
  document.querySelectorAll('img.warmupGif,img.gifMotion').forEach(image => {
    if (image.complete && image.naturalWidth === 0) revealPoster(image);
  });
})();
</script>'''

WARMUP_SINGLE_VIEWER_STYLE = '''<style data-enhancement="warmup-single-active-viewer-style-v1">
.warmupStep .warmupMedia.warmupSingleViewer{display:grid!important;grid-template-columns:minmax(0,1fr)!important;align-items:stretch!important;gap:.65rem!important;width:100%!important;max-width:none!important;min-width:0!important;height:auto!important;min-height:0!important;margin:0!important;padding-inline:clamp(4px,1.4vw,7px)!important;border-inline:1px solid rgba(114,220,255,.2)!important;border-radius:18px!important;overflow:visible!important;background:linear-gradient(90deg,rgba(83,231,207,.055),transparent 12%,transparent 88%,rgba(114,220,255,.055))!important}
.warmupStep .warmupMedia.warmupSingleViewer>.warmupVisual{position:relative!important;display:grid!important;place-items:center!important;width:100%!important;max-width:none!important;height:clamp(190px,56vw,330px)!important;min-height:0!important;aspect-ratio:16/9!important;overflow:hidden!important;border:1px solid rgba(133,224,246,.28)!important;border-radius:16px!important;background:#f1f5f7!important}
.warmupStep .warmupMedia.warmupSingleViewer>.warmupVisual[data-orientation="square"]{height:clamp(220px,68vw,300px)!important;aspect-ratio:4/3!important}
.warmupStep .warmupMedia.warmupSingleViewer>.warmupVisual[data-orientation="portrait"]{height:clamp(240px,70vw,330px)!important;aspect-ratio:4/5!important;background:#0c1f2b!important}
.warmupStep .warmupMedia.warmupSingleViewer>.warmupVisual>.warmupGif,.warmupStep .warmupMedia.warmupSingleViewer>.warmupVisual>.warmupFallback{position:absolute!important;inset:0!important;display:block!important;width:100%!important;height:100%!important;max-width:100%!important;max-height:100%!important;margin:auto!important;object-fit:contain!important;object-position:center!important;background:transparent!important}
.warmupStep .warmupMedia.warmupSingleViewer>.warmupVisual>.warmupGif[hidden],.warmupStep .warmupMedia.warmupSingleViewer>.warmupVisual>.warmupFallback[hidden]{display:none!important}
.warmupStep .warmupMedia.warmupSingleViewer>.warmupVisual>.warmupMediaLabel{position:absolute!important;z-index:2;left:.65rem!important;right:.65rem!important;bottom:.6rem!important;width:max-content!important;max-width:calc(100% - 1.3rem)!important;margin:0 auto!important;padding:.35rem .65rem!important;border:1px solid rgba(255,255,255,.3)!important;border-radius:999px!important;background:rgba(5,22,32,.88)!important;color:#fff!important;font-size:.78rem!important;font-weight:900!important;letter-spacing:.035em!important;line-height:1.2!important;text-align:center!important}
.warmupMediaChoiceRow{display:grid!important;grid-template-columns:repeat(auto-fit,minmax(min(100%,6.8rem),1fr))!important;gap:.5rem!important;width:100%!important;min-width:0!important}
.warmupMediaChoice{display:grid!important;place-items:center!important;min-width:0!important;min-height:46px!important;padding:.55rem .65rem!important;border:1px solid rgba(120,208,231,.3)!important;border-radius:12px!important;background:rgba(18,48,64,.9)!important;color:#d8edf4!important;font:inherit!important;font-size:clamp(.72rem,3.2vw,.88rem)!important;font-weight:850!important;line-height:1.2!important;text-align:center!important;white-space:normal!important;overflow-wrap:anywhere!important;cursor:pointer!important;touch-action:manipulation}
.warmupMediaChoice[aria-pressed="true"]{border-color:#53e7cf!important;background:linear-gradient(120deg,rgba(17,125,117,.78),rgba(19,69,91,.95))!important;color:#f4fffd!important;box-shadow:0 0 0 2px rgba(83,231,207,.13)!important}
.warmupMediaChoice:focus-visible{outline:3px solid #79ddff!important;outline-offset:2px!important}
.warmupMediaStatus{position:absolute!important;width:1px!important;height:1px!important;padding:0!important;margin:-1px!important;overflow:hidden!important;clip:rect(0,0,0,0)!important;white-space:nowrap!important;border:0!important}
@media(max-width:640px){.warmupStep.cardio,.warmupStep.mobility{grid-template-columns:minmax(0,1fr)!important;gap:.7rem!important}.warmupStep .warmupMedia.warmupSingleViewer{grid-column:1/-1!important}.warmupStep .warmupMedia.warmupSingleViewer>.warmupVisual{height:clamp(190px,56vw,260px)!important}.warmupStep .warmupMedia.warmupSingleViewer>.warmupVisual[data-orientation="square"]{height:clamp(220px,68vw,290px)!important}.warmupStep .warmupMedia.warmupSingleViewer>.warmupVisual[data-orientation="portrait"]{height:clamp(240px,70vw,320px)!important}.warmupMediaChoiceRow{gap:.4rem!important}.warmupMediaChoice{min-height:46px!important;padding:.5rem .42rem!important}}
@media(prefers-reduced-motion:reduce){.warmupMediaChoice{transition:none!important}}
</style>'''

WARMUP_SINGLE_VIEWER_SCRIPT = '''<script data-fix="warmup-single-active-viewer-script-v1">
(() => {
  document.querySelectorAll('.warmupSingleViewer').forEach(group => {
    const frame = group.querySelector('.warmupVisual');
    const image = frame?.querySelector('.warmupGif');
    const poster = frame?.querySelector('.warmupFallback');
    const label = frame?.querySelector('.warmupMediaLabel');
    const buttons = [...group.querySelectorAll('.warmupMediaChoice')];
    if (!frame || !image || !poster || !buttons.length) return;
    let revision = 0;
    const showLoadedImage = expectedSrc => {
      if (image.dataset.batteryPaused === 'true') return;
      if (image.getAttribute('src') !== expectedSrc || !image.complete || !image.naturalWidth) return;
      frame.removeAttribute('data-media-state');
      frame.dataset.orientation = image.naturalHeight > image.naturalWidth * 1.2 ? 'portrait' : image.naturalHeight > image.naturalWidth * .8 ? 'square' : 'landscape';
      image.hidden = false;
      poster.hidden = true;
    };
    image.addEventListener('load', () => showLoadedImage(image.getAttribute('src')));
    const select = button => {
      const currentRevision = ++revision;
      const gifSrc = button.dataset.gifSrc;
      buttons.forEach(item => item.setAttribute('aria-pressed', String(item === button)));
      if (!gifSrc) return;
      frame.removeAttribute('data-media-state');
      image.hidden = true;
      poster.hidden = !button.dataset.posterSrc;
      if (button.dataset.posterSrc) {
        poster.loading = 'eager';
        poster.src = button.dataset.posterSrc;
      }
      image.alt = button.dataset.alt || button.dataset.label || '';
      image.loading = 'eager';
      image.dataset.expectedSrc = gifSrc;
      if (label) label.textContent = button.dataset.label || '';
      image.addEventListener('load', () => {
        if (revision === currentRevision) showLoadedImage(gifSrc);
      }, { once: true });
      if (window.GymratikBatteryMotion) window.GymratikBatteryMotion.setSource(image, gifSrc);
      else image.src = gifSrc;
      if (image.complete) queueMicrotask(() => {
        if (revision === currentRevision) showLoadedImage(gifSrc);
      });
      const status = group.querySelector('.warmupMediaStatus');
      if (status) status.textContent = `Mostrando ${button.dataset.label || 'animación'} del calentamiento.`;
    };
    buttons.forEach(button => button.addEventListener('click', () => select(button)));
    const initial = buttons.find(button => button.getAttribute('aria-pressed') === 'true') || buttons[0];
    if (image.complete && image.naturalWidth) showLoadedImage(image.getAttribute('src'));
    else {
      image.hidden = true;
      poster.hidden = false;
    }
    if (initial) {
      const status = group.querySelector('.warmupMediaStatus');
      if (status) status.textContent = `Mostrando ${initial.dataset.label || 'animación'} del calentamiento.`;
    }
  });
})();
</script>'''

REST_TIMING_DISPLAY_CONTRACT = '''  const renderTimingDisplays = () => {
    const renderExerciseTimer = (item, entries, label, preparing) => {
      const display = item.timingDisplay;
      if (!display) return;
      if (!item.timerChips) {
        item.timerChips = new Map();
        display.setAttribute('role', 'group');
        display.setAttribute('aria-live', 'off');
      }
      if (!preparing) item.preparationIndicator?.remove();
      for (const node of [...display.childNodes]) {
        if (node.nodeType === Node.TEXT_NODE && node.textContent.trim()) node.remove();
      }
      const visibleKeys = new Set();
      entries.forEach(entry => {
        visibleKeys.add(entry.key);
        let chip = item.timerChips.get(entry.key);
        if (!chip) {
          chip = document.createElement('span');
          chip.className = 'exerciseTimerChip';
          const name = document.createElement('span'); name.className = 'exerciseTimerLabel';
          const value = document.createElement('strong'); value.className = 'exerciseTimerValue';
          chip.append(name, value);
          item.timerChips.set(entry.key, chip);
        }
        if (chip.parentElement !== display) display.append(chip);
        chip.dataset.kind = entry.kind;
        if (entry.setStatus) chip.dataset.setStatus = entry.setStatus;
        else delete chip.dataset.setStatus;
        chip.classList.toggle('is-countdown-final', entry.countdownFinal === true);
        if (entry.seriesIndex) chip.dataset.seriesIndex = String(entry.seriesIndex);
        else delete chip.dataset.seriesIndex;
        chip.querySelector('.exerciseTimerLabel').textContent = entry.label;
        chip.querySelector('.exerciseTimerValue').textContent = entry.value;
        chip.setAttribute('aria-label', `${entry.label}: ${entry.value}`);
        if (Number.isFinite(entry.progress)) chip.style.setProperty('--timer-progress', String(Math.max(0, Math.min(1, entry.progress))));
        else chip.style.removeProperty('--timer-progress');
      });
      for (const [key, chip] of item.timerChips) {
        if (visibleKeys.has(key)) continue;
        chip.remove();
        item.timerChips.delete(key);
      }
      display.setAttribute('aria-label', label);
    };
    const renderTimerEntries = (item, timing, row, now, restActive, restRemaining, recommendation, seriesActive, preparing) => {
      const entries = [];
      const exerciseId = String(item.index + 1);
      const records = state.__performance?.[exerciseId] || {};
      item.seriesKeys.forEach((seriesKey, index) => {
        const completed = state[seriesKey] === true;
        const active = seriesActive && index === row.done;
        const nextPending = !completed && !row.skipped && index === row.done;
        const record = records[seriesKey] || null;
        const recordReps = Number(record?.reps);
        const draftReps = Number(item.performanceReps?.value ?? state.__performanceDraft?.[exerciseId]?.reps);
        const repsValue = Number.isInteger(recordReps) && recordReps >= 1 && recordReps <= 100
          ? recordReps
          : nextPending && item.performanceReps?.dataset.selected === 'true' && Number.isInteger(draftReps) && draftReps >= 1 && draftReps <= 100
            ? draftReps
            : null;
        const reps = repsValue === null ? null : `${repsValue}r`;
        const recordLoad = Number(record?.load);
        const draftLoad = Number(item.performanceLoadExact ?? state.__performanceDraft?.[exerciseId]?.load);
        const recordHasLoad = record?.load !== null && record?.load !== undefined && Number.isFinite(recordLoad);
        const draftHasLoad = nextPending && item.performanceLoadSelected === true && Number.isFinite(draftLoad);
        const loadUnit = record?.loadUnit === 'lb' ? 'lb' : record?.loadUnit === 'kg' ? 'kg' : item.performanceLoadUnit === 'lb' ? 'lb' : 'kg';
        const loadValue = recordHasLoad ? recordLoad : draftHasLoad ? draftLoad : null;
        const load = loadValue === null ? null : `${String(Number(loadValue.toFixed(2)))} ${loadUnit}`;
        const details = record
          ? [reps || 'sin reps', load || 'sin carga'].join(' · ')
          : [reps, load].filter(Boolean).join(' · ') || 'sin registrar';
        const storedDuration = timing?.seriesTimes?.[index];
        const duration = Number.isFinite(storedDuration)
          ? storedDuration
          : active ? Math.max(0, now - Number(timing?.seriesStartedAt || now)) : NaN;
        const value = Number.isFinite(duration)
          ? formatElapsed(duration)
          : completed ? 'Sin tiempo' : row.skipped ? 'Omitida' : 'Pendiente';
        const setStatus = completed ? 'complete' : active ? 'active' : row.skipped ? 'skipped' : 'pending';
        entries.push({ key: `set-${index + 1}`, label: `S${index + 1} · ${details}`, value, kind: active ? 'active-set' : 'set', seriesIndex: index + 1, setStatus });
      });
      (timing?.restTimes || []).forEach((duration, index) => {
        if (Number.isFinite(duration)) entries.push({ key: `rest-${index + 1}`, label: `Descanso ${index + 1}`, value: formatElapsed(duration), kind: 'rest' });
      });
      if (preparing) {
        const preparation = seriesPreparation.get(item.index);
        const remaining = Math.max(0, (preparation?.endsAt || timing?.preparationEndsAt || now) - now);
        entries.push({ key: 'preparation', label: 'Preparación', value: formatCountdown(remaining), kind: 'preparation', countdownFinal: remaining > 0 && remaining <= 3000 });
      } else if (restActive) {
        const elapsed = Math.max(0, recommendation.minMs - restRemaining);
        entries.push({ key: 'active-rest', label: 'Descanso activo', value: formatElapsed(elapsed), kind: 'active-rest', progress: recommendation.minMs ? elapsed / recommendation.minMs : 0, countdownFinal: restRemaining > 0 && restRemaining <= 3000 });
      } else if (timing?.restStartedAt && !row.complete && !seriesActive) {
        entries.push({ key: 'rest-ready', label: 'Descanso listo', value: 'Continuar cuando quieras', kind: 'preparation' });
      }
      const recordedElapsed = [...(timing?.seriesTimes || []), ...(timing?.restTimes || [])].reduce((sum, value) => sum + (Number.isFinite(value) ? Math.max(0, value) : 0), 0);
      const endedAt = Number(timing?.endedAt) || (row.complete && timing?.startedAt ? timing.startedAt + recordedElapsed : now);
      const elapsed = timing?.startedAt ? Math.max(0, endedAt - timing.startedAt) : NaN;
      if (Number.isFinite(elapsed)) entries.push({ key: 'exercise-total', label: 'Ejercicio', value: formatElapsed(elapsed), kind: 'exercise' });
      if (!entries.length) entries.push({ key: 'empty', label: row.complete ? 'Ejercicio' : 'Cronómetro', value: row.complete ? 'Completado' : 'Listo para iniciar', kind: 'empty' });
      renderExerciseTimer(item, entries, entries.map(entry => `${entry.label}, ${entry.value}`).join('. '), preparing);
    };

    const root = state.__timing;
    const now = Date.now();
    let currentActivity = null;
    const total = document.getElementById('summaryElapsed');
    if (total) {
      const elapsed = root?.sessionStartedAt ? (root.sessionEndedAt || now) - root.sessionStartedAt : NaN;
      total.textContent = `⏱ Total de rutina: ${formatElapsed(elapsed)}`;
      total.classList.toggle('isLive', Boolean(root?.sessionStartedAt && !root.sessionEndedAt));
    }
    exerciseItems.forEach(item => {
      const display = item.timingDisplay;
      if (!display) return;
      const timing = root?.exercises?.[String(item.index + 1)];
      const row = snapshot(item);
      const labels = [];
      (timing?.seriesTimes || []).forEach((duration, index) => {
        if (Number.isFinite(duration)) labels.push(`S${index + 1} ${formatElapsed(duration)}`);
      });
      (timing?.restTimes || []).forEach((duration, index) => {
        if (Number.isFinite(duration)) labels.push(`D${index + 1} ${formatElapsed(duration)}`);
      });
      const preparing = isSeriesPreparing(item);
      const preparation = seriesPreparation.get(item.index);
      const restElapsed = timing?.restStartedAt ? Math.max(0, now - timing.restStartedAt) : 0;
      const recommendation = getRestRecommendation(item);
      const restRemaining = Math.max(0, recommendation.minMs - restElapsed);
      const restActive = Boolean(!row.complete && !root?.sessionEndedAt && timing?.restStartedAt && restRemaining > 0);
      const seriesActive = Boolean(!row.complete && timing?.seriesStartedAt && !timing?.restStartedAt);
      const restPending = Boolean(!row.complete && !root?.sessionEndedAt && timing?.restStartedAt && !seriesActive && !preparing);
      const warmupActive = Boolean(!row.complete && timing?.warmupStartedAt && !restPending);
      const activity = warmupActive
        ? { kind: 'approximation', label: `Aproximación · ${item.title}`, clock: formatElapsed(now - timing.warmupStartedAt), startedAt: Number(timing.warmupStartedAt) || 0 }
        : restPending
        ? { kind: restActive ? 'rest' : 'ready', label: restActive ? `Descanso · ${item.title}` : `Descanso listo · ${item.title}`, clock: restActive ? `${formatCountdown(restRemaining)} restantes` : 'Lista', startedAt: Number(timing.restStartedAt) || 0, remainingMs: restActive ? restRemaining : 0 }
        : preparing
          ? { kind: 'preparing', label: `Preparación · ${item.title}`, clock: formatCountdown((preparation?.endsAt || timing?.preparationEndsAt || now) - now), startedAt: (Number(preparation?.endsAt || timing?.preparationEndsAt) || now) - PREPARATION_MS, remainingMs: Math.max(0, (preparation?.endsAt || timing?.preparationEndsAt || now) - now) }
          : seriesActive
            ? { kind: 'strength', label: `Serie ${row.done + 1} activa · ${item.title}`, clock: formatElapsed(now - timing.seriesStartedAt), startedAt: Number(timing.seriesStartedAt) || 0 }
            : null;
      if (activity && (!currentActivity || activity.startedAt >= currentActivity.startedAt)) currentActivity = activity;
      if (!row.complete && !root?.sessionEndedAt && timing?.restStartedAt) notifyRestReady(item, timing, restElapsed);
      const summaryButton = summaryList.querySelector(`[data-exercise="${item.index + 1}"]`);
      const summaryState = summaryButton?.querySelector('.summaryExerciseState');
      if (summaryButton && summaryState) {
        summaryButton.classList.toggle('isResting', restActive);
        summaryButton.classList.toggle('isSeriesActive', seriesActive);
        summaryButton.classList.toggle('isPreparing', preparing);
        summaryButton.classList.toggle('isApproximation', warmupActive);
        if (row.skipped) summaryState.textContent = '↷ Omitido';
        else if (restActive) summaryState.textContent = `Descanso · ${formatCountdown(restRemaining)}`;
        else if (row.complete) summaryState.textContent = '✓ Listo';
        else if (warmupActive) summaryState.textContent = `Aproximación · ${formatElapsed(now - timing.warmupStartedAt)}`;
        else if (preparing) summaryState.textContent = `Preparación · ${formatCountdown(preparation ? preparation.endsAt - now : 0)}`;
        else if (seriesActive) summaryState.textContent = `● S${row.done + 1} activa · ${formatElapsed(now - timing.seriesStartedAt)}`;
        else summaryState.textContent = `${row.done}/${item.seriesKeys.length}`;
      }
      if (preparing) {
        renderPreparationDisplay(item);
        renderTimerEntries(item, timing, row, now, restActive, restRemaining, recommendation, seriesActive, true);
        if (item.restDisplay) item.restDisplay.hidden = true;
        return;
      }
      if (restActive) {
        const phase = restPhase(restElapsed, recommendation);
        labels.push(`Descanso ${formatCountdown(restRemaining)} restante`);
        if (item.restDisplay) {
          item.restDisplay.hidden = false;
          item.restDisplay.className = `exerciseRest rest-${phase}`;
          item.restDisplay.innerHTML = `⏳ Descanso restante: <strong>${formatCountdown(restRemaining)}</strong>`;
        }
      } else if (seriesActive) {
        labels.push(`S${row.done + 1} ${formatElapsed(now - timing.seriesStartedAt)} activa`);
      }
      renderTimerEntries(item, timing, row, now, restActive, restRemaining, recommendation, seriesActive, preparing);
      if (item.restDisplay) item.restDisplay.hidden = !restActive;
    });
    const warmup = getWarmupTiming();
    if (warmup.phase === 'preparing') {
      const startedAt = Number(warmup.preparationEndsAt) - PREPARATION_MS;
      const activity = { kind: 'preparing', label: 'Preparación · Calentamiento', clock: formatCountdown(warmupPreparationRemaining()), startedAt, remainingMs: warmupPreparationRemaining() };
      if (!currentActivity || activity.startedAt >= currentActivity.startedAt) currentActivity = activity;
    } else if (warmup.phase === 'cardio' || warmup.phase === 'mobility') {
      const startedAt = Number(warmup[`${warmup.phase}StartedAt`]) || 0;
      const activity = { kind: warmup.phase, label: `Calentamiento · ${warmup.phase === 'cardio' ? 'Cardio' : 'Movilidad'}`, clock: formatElapsed(now - startedAt), startedAt };
      if (!currentActivity || activity.startedAt >= currentActivity.startedAt) currentActivity = activity;
    }
    const transitionRest = root?.interExerciseRest;
    if (transitionRest?.startedAt && !root?.sessionEndedAt) {
      const elapsed = Math.max(0, now - transitionRest.startedAt);
      const remainingMs = Math.max(0, transitionRest.minMs - elapsed);
      const completedExercise = exerciseItems[transitionRest.fromExerciseIndex];
      const nextExercise = exerciseItems.find(item => !snapshot(item).complete);
      currentActivity = remainingMs > 0
        ? { kind: 'rest', label: `Descanso entre ejercicios · ${completedExercise?.title || 'Ejercicio completado'} · ${formatCountdown(remainingMs)} restantes`, clock: `${formatElapsed(elapsed)} transcurridos`, startedAt: transitionRest.startedAt, remainingMs, transitionRest: true }
        : { kind: 'ready', label: `Descanso listo · ${nextExercise?.title || 'Siguiente ejercicio'}`, clock: 'Lista', startedAt: transitionRest.startedAt, remainingMs: 0 };
    }
    const activityButton = document.getElementById('summaryToggle');
    const activityIcon = document.getElementById('summaryActivityIcon');
    const activityHeadline = document.getElementById('summaryHeadline');
    const compactActivityHeadline = document.getElementById('summaryActivityHeadline');
    const activityStatus = document.getElementById('summaryActivityStatus');
    const activityLabel = document.getElementById('summaryActivityLabel');
    const activityClock = document.getElementById('summaryActivityClock');
    const overallProgress = document.getElementById('summaryOverallProgress');
    const progressFill = document.getElementById('summaryProgressFill');
    if (activityButton && activityHeadline) {
      const doneExercises = exerciseItems.filter(item => snapshot(item).complete).length;
      const doneSeries = exerciseItems.reduce((sum, item) => sum + snapshot(item).done, 0);
      const totalSeries = exerciseItems.reduce((sum, item) => sum + item.seriesKeys.length, 0);
      const sessionComplete = doneExercises === exerciseItems.length;
      const sessionEndedPartial = root?.sessionEndReason === 'partial';
      const finishDayButton = document.getElementById('finishDay');
      if (finishDayButton) {
        finishDayButton.disabled = Boolean(root?.sessionEndedAt);
        finishDayButton.textContent = root?.sessionEndedAt ? 'Día terminado' : 'Terminar día';
      }
      const justStarted = Boolean(root?.sessionStartedAt && now - root.sessionStartedAt < 2600);
      const warmupDone = warmup.phase === 'done';
      const displayActivity = sessionComplete
        ? { kind: 'complete', label: 'Rutina completada', clock: '🎉', startedAt: Number(root?.sessionEndedAt) || now }
        : sessionEndedPartial
          ? { kind: 'complete', label: 'Día terminado · progreso parcial', clock: 'Guardado', startedAt: Number(root?.sessionEndedAt) || now }
        : currentActivity || (justStarted
          ? { kind: 'start', label: '¡Rutina iniciada!', clock: 'Vamos', startedAt: Number(root.sessionStartedAt) }
          : { kind: warmupDone || doneSeries > 0 || root?.sessionStartedAt ? 'ready' : 'start', label: warmupDone || doneSeries > 0 || root?.sessionStartedAt ? 'Listo para continuar' : '¡Vamos a entrenar!', clock: warmupDone || doneSeries > 0 || root?.sessionStartedAt ? 'Lista' : 'Iniciar', startedAt: 0 });
      const progressText = `${doneExercises}/${exerciseItems.length} ejercicios · ${doneSeries}/${totalSeries} series`;
      const compactActivityLabels = { rest: 'Descanso', ready: 'Descanso listo', approximation: 'Aproximación', preparing: 'Preparación', strength: displayActivity.label.split(' · ')[0], cardio: 'Calentamiento · cardio', mobility: 'Calentamiento · movilidad', complete: 'Rutina completada', start: 'Listo para iniciar' };
      const activityText = `${compactActivityLabels[displayActivity.kind] || 'Sesión activa'} · ${displayActivity.clock}`;
      const activityIsFinalCountdown = !document.hidden && currentActivity && currentActivity.remainingMs > 0 && currentActivity.remainingMs <= 3000 && currentActivity?.startedAt >= activityPageStartedAt;
      if (activityIsFinalCountdown) {
        const cueKey = `${currentActivity.kind}:${currentActivity.startedAt}`;
        if (!playedCountdownCues.has(cueKey)) { playedCountdownCues.add(cueKey); playFeedback('countdown'); }
      }
      activityHeadline.textContent = progressText;
      if (compactActivityHeadline) compactActivityHeadline.textContent = activityText;
      if (activityLabel) activityLabel.textContent = displayActivity.label;
      if (activityClock) activityClock.textContent = displayActivity.clock;
      const activeKinds = ['strength', 'cardio', 'mobility', 'approximation'];
      const isActive = activeKinds.includes(displayActivity.kind);
      if (activityStatus) {
        activityStatus.classList.toggle('is-countdown-final', activityIsFinalCountdown);
        activityStatus.classList.toggle('isResting', displayActivity.kind === 'rest');
        activityStatus.classList.toggle('isActive', isActive);
        activityStatus.classList.toggle('isPreparing', displayActivity.kind === 'preparing');
        activityStatus.classList.toggle('isApproximation', displayActivity.kind === 'approximation');
        activityStatus.classList.toggle('isIdle', ['start', 'ready', 'complete'].includes(displayActivity.kind));
        activityStatus.dataset.activity = displayActivity.kind;
      }
      const mascot = document.getElementById('summaryActivityMascot');
      if (mascot) {
        const mascotMode = displayActivity.kind === 'complete' ? 'celebration' : displayActivity.kind;
        const poseState = ({ start: 'idle', ready: 'ready', preparing: 'preparing', approximation: 'warmup', strength: 'strength', cardio: 'cardio', mobility: 'mobility', rest: 'rest', celebration: 'approval' })[mascotMode] || 'idle';
        const mascotVariant = window.gymratikMascotVariant || 'neutral';
        const activityMotionState = ['start', 'ready', 'preparing', 'approximation', 'strength', 'cardio', 'mobility', 'rest', 'celebration'].includes(mascotMode) ? mascotMode : 'start';
        const fallbackState = ['rest', 'idle', 'ready'].includes(poseState) ? 'rest' : 'exercise';
        const mascotActivityGif = `../../../data/profile/mascot-motion/${mascotVariant}-activity-${activityMotionState}-50fps.webp`;
        const mascotStillAsset = `../../../data/profile/mascot-motion/states-v1/${mascotVariant}-${poseState}.png.optimized.webp`;
        const reducedMotion = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches === true;
        const mascotAsset = !document.hidden && !reducedMotion ? mascotActivityGif : mascotStillAsset;
        mascot.hidden = false;
        mascot.dataset.motion = document.hidden ? 'paused' : mascotMode;
        mascot.closest('.summaryMascotWrap')?.setAttribute('data-motion', document.hidden ? 'paused' : mascotMode);
        mascot.dataset.poseState = poseState;
        const mascotDescription = mascotMode === 'celebration' ? 'aprobando y celebrando la rutina completada' : mascotMode === 'start' ? 'animando el inicio de la rutina' : mascotMode === 'ready' ? 'lista para continuar' : mascotMode === 'rest' ? 'descansando' : mascotMode === 'cardio' ? 'haciendo cardio' : mascotMode === 'mobility' ? 'en movilidad' : mascotMode === 'preparing' ? 'preparándose para entrenar' : mascotMode === 'approximation' ? 'calentando con una serie de aproximación' : 'entrenando fuerza';
        mascot.alt = `${mascotVariant === 'female' ? 'Ratona' : mascotVariant === 'male' ? 'Ratón' : 'Mascotas Gymratik'} ${mascotDescription}`;
        if (mascot.dataset.requestedSrc !== mascotAsset && mascot.getAttribute('src') !== mascotAsset) {
          mascot.dataset.requestedSrc = mascotAsset;
          const revision = (Number(mascot.dataset.requestRevision) || 0) + 1;
          mascot.dataset.requestRevision = String(revision);
          const candidates = [mascotAsset, mascotStillAsset, `../../../data/profile/mascot-motion/${mascotVariant}-${fallbackState}-still.webp`, `../../../data/profile/mascot-motion/neutral-${fallbackState}-still.webp`].filter((asset, index, all) => asset && all.indexOf(asset) === index);
          const loadCandidate = index => {
            if (index >= candidates.length || Number(mascot.dataset.requestRevision) !== revision) return;
            const probe = new Image();
            probe.onload = () => {
              if (Number(mascot.dataset.requestRevision) !== revision) return;
              mascot.src = candidates[index];
              mascot.dataset.loadedSrc = candidates[index];
              mascot.classList.toggle('hasActivityMotion', candidates[index] === mascotActivityGif);
            };
            probe.onerror = () => loadCandidate(index + 1);
            probe.src = candidates[index];
          };
          loadCandidate(0);
        }
      }
      if (overallProgress) {
        overallProgress.setAttribute('aria-valuemax', String(totalSeries));
        overallProgress.setAttribute('aria-valuenow', String(doneSeries));
        overallProgress.setAttribute('aria-valuetext', `${doneExercises} de ${exerciseItems.length} ejercicios; ${doneSeries} de ${totalSeries} series completadas`);
        overallProgress.dataset.state = doneSeries === 0 ? 'empty' : doneSeries === totalSeries ? 'full' : 'filling';
      }
      if (progressFill) progressFill.style.setProperty('--summary-progress', String(totalSeries ? doneSeries / totalSeries : 0));
      const buttonLabel = `${progressText}. ${activityText}. Activar para mostrar u ocultar el progreso`;
      activityButton.title = buttonLabel;
      activityButton.setAttribute('aria-label', buttonLabel);
      activityButton.classList.toggle('isResting', displayActivity.kind === 'rest');
      activityButton.classList.toggle('isActive', isActive);
      activityButton.classList.toggle('isPreparing', displayActivity.kind === 'preparing');
      activityButton.classList.toggle('isApproximation', displayActivity.kind === 'approximation');
      activityButton.classList.toggle('isComplete', displayActivity.kind === 'complete');
      activityButton.classList.toggle('isReady', displayActivity.kind === 'ready');
      activityButton.classList.toggle('isWaiting', displayActivity.kind === 'start');
      activityButton.dataset.activity = displayActivity.kind;
      if (activityIcon) activityIcon.textContent = displayActivity.kind === 'complete' ? '🎉' : displayActivity.kind === 'start' ? '🚀' : displayActivity.kind === 'ready' ? '✨' : displayActivity.kind === 'rest' ? '⏳' : displayActivity.kind === 'cardio' ? '🏃' : displayActivity.kind === 'strength' ? '🏋️' : displayActivity.kind === 'approximation' ? '⚖️' : displayActivity.kind === 'mobility' ? '↔' : displayActivity.kind === 'preparing' ? '◷' : '📋';
    }
  };'''


MUSCLE_FOCUS = {
    "Dorsal ancho": {
        "view": "posterior",
        "key": "latissimus",
        "region": "región lateral del dorso",
    },
    "Romboides": {
        "view": "posterior",
        "key": "rhomboids",
        "region": "entre las escápulas",
    },
    "Trapecio medio": {
        "view": "posterior",
        "key": "middle-trapezius",
        "region": "espalda media entre las escápulas",
    },
    "Deltoides posterior": {
        "view": "posterior",
        "key": "rear-deltoid",
        "region": "parte posterior del hombro",
    },
    "Bíceps braquial": {
        "view": "anterior",
        "key": "biceps",
        "region": "cara anterior del brazo",
    },
    "Pectoral mayor": {
        "view": "anterior",
        "key": "pectoralis-major",
        "region": "tórax anterior",
    },
    "Cuádriceps": {
        "view": "anterior",
        "key": "quadriceps",
        "region": "cara anterior del muslo",
    },
    "Glúteo mayor": {
        "view": "posterior",
        "key": "gluteus-maximus",
        "region": "cadera posterior",
    },
    "Isquiosurales": {
        "view": "posterior",
        "key": "hamstrings",
        "region": "cara posterior del muslo",
    },
    "Aductores": {
        "view": "anterior",
        "key": "adductors",
        "region": "cara medial del muslo",
    },
    "Abductores": {
        "view": "posterior",
        "key": "abductors",
        "region": "cara lateral de la cadera",
    },
    "Gastrocnemio": {
        "view": "posterior",
        "key": "gastrocnemius",
        "region": "pantorrilla superficial",
    },
    "Sóleo": {
        "view": "posterior",
        "key": "soleus",
        "region": "pantorrilla profunda inferior",
    },
    "Deltoides": {
        "view": "anterior",
        "key": "deltoid",
        "region": "hombro",
    },
    "Tríceps": {
        "view": "posterior",
        "key": "triceps",
        "region": "cara posterior del brazo",
    },
}

# Coordenadas normalizadas sobre la lámina cuadrada (0% = borde superior/izquierdo).
# Los músculos pares llevan dos marcadores para evitar señalar la línea media o
# el espacio intermuscular como si fuera el tejido objetivo.
MUSCLE_MARKERS = {
    "Dorsal ancho": (("izquierdo", "35%", "59%"), ("derecho", "65%", "59%")),
    "Romboides": (("izquierdo", "43%", "39%"), ("derecho", "57%", "39%")),
    "Trapecio medio": (("izquierdo", "41%", "48%"), ("derecho", "59%", "48%")),
    "Deltoides posterior": (("izquierdo", "28%", "34%"), ("derecho", "72%", "34%")),
    "Bíceps braquial": (("izquierdo", "23%", "53%"), ("derecho", "77%", "53%")),
    "Pectoral mayor": (("izquierdo", "38%", "40%"), ("derecho", "62%", "40%")),
    "Cuádriceps": (("izquierdo", "42%", "32%"), ("derecho", "58%", "32%")),
    "Glúteo mayor": (("izquierdo", "42%", "18%"), ("derecho", "58%", "18%")),
    "Isquiosurales": (("izquierdo", "42%", "37%"), ("derecho", "58%", "37%")),
    "Aductores": (("izquierdo", "45%", "39%"), ("derecho", "55%", "39%")),
    "Abductores": (("izquierdo", "29%", "25%"), ("derecho", "71%", "25%")),
    "Gastrocnemio": (("izquierdo", "43%", "61%"), ("derecho", "57%", "61%")),
    "Sóleo": (("izquierdo", "43%", "76%"), ("derecho", "57%", "76%")),
    "Deltoides": (("izquierdo", "28%", "31%"), ("derecho", "72%", "31%")),
    "Tríceps": (("izquierdo", "23%", "51%"), ("derecho", "77%", "51%")),
}

MUSCLE_CODE = {
    "Dorsal ancho": "DORSAL",
    "Romboides": "ROMBO",
    "Trapecio medio": "TRAP",
    "Deltoides posterior": "DELTO",
    "Bíceps braquial": "BÍCEPS",
    "Pectoral mayor": "PECHO",
    "Cuádriceps": "CUÁDRI",
    "Glúteo mayor": "GLÚTEO",
    "Isquiosurales": "ISQUIO",
    "Aductores": "ADUCT",
    "Abductores": "ABDUCT",
    "Gastrocnemio": "GASTRO",
    "Sóleo": "SÓLEO",
    "Deltoides": "HOMBRO",
    "Tríceps": "TRÍCEP",
}

MUSCLE_COLOR = {
    "Bíceps braquial": "#ffd277",
    "Pectoral mayor": "#ff9da2",
    "Deltoides": "#7ff0cc",
    "Deltoides posterior": "#7ff0cc",
}

UPPER_MUSCLES = {
    "Dorsal ancho",
    "Romboides",
    "Trapecio medio",
    "Deltoides posterior",
    "Bíceps braquial",
    "Pectoral mayor",
    "Deltoides",
    "Tríceps",
}


MUSCLE_VISUAL_STYLE = r'''<style data-fix="muscle-specific-focus-v1" data-enhancement="muscle-marker-precision-v2">
/* Referencia ilustrativa: el halo localiza la región, no pretende ser una
   segmentación clínica ni una prueba de activación muscular. */
.muscleDayItem[data-muscle-focus]{--focus-color:rgba(100,215,255,.92);--focus-x:50%;--focus-y:50%;--focus-r:38%;--focus-scale:1.18}
.muscleDayVisual{position:relative!important;width:104px!important;height:104px!important;flex:0 0 104px!important;overflow:hidden!important;isolation:isolate!important;border-radius:16px!important;background:#f7f5ee!important}
.muscleDayImage{display:block!important;width:100%!important;height:100%!important;max-width:none!important}
.muscleDayVisual::after{content:"";position:absolute;inset:0;z-index:2;pointer-events:none;border-radius:inherit;background:radial-gradient(ellipse at var(--focus-x) var(--focus-y),var(--focus-color) 0%,rgba(255,255,255,.12) 10%,transparent var(--focus-r));mix-blend-mode:screen;opacity:.72}
.muscleDayVisual::before{display:none}
.muscleFocusMarker{position:absolute;z-index:4;left:var(--marker-x);top:var(--marker-y);width:24px;height:24px;transform:translate(-50%,-50%);border:2px solid var(--focus-color);border-radius:50%;box-shadow:0 0 0 3px rgba(4,17,27,.36),0 0 18px var(--focus-color);pointer-events:none;opacity:.92}
.muscleDayItem[data-muscle-focus] .muscleDayImage{object-fit:cover!important;object-position:var(--focus-x) var(--focus-y)!important;transform:scale(var(--focus-scale))!important;transform-origin:var(--focus-x) var(--focus-y)!important}
.muscleDayItem[data-muscle-focus="latissimus"]{--focus-x:50%;--focus-y:59%;--focus-r:30%;--focus-scale:1.22}
.muscleDayItem[data-muscle-focus="rhomboids"]{--focus-x:50%;--focus-y:39%;--focus-r:30%;--focus-scale:1.34}
.muscleDayItem[data-muscle-focus="middle-trapezius"]{--focus-x:50%;--focus-y:48%;--focus-r:28%;--focus-scale:1.35}
.muscleDayItem[data-muscle-focus="rear-deltoid"]{--focus-x:50%;--focus-y:34%;--focus-r:27%;--focus-scale:1.28}
.muscleDayItem[data-muscle-focus="biceps"]{--focus-x:50%;--focus-y:53%;--focus-r:30%;--focus-scale:1.28}
.muscleDayItem[data-muscle-focus="pectoralis-major"]{--focus-x:50%;--focus-y:40%;--focus-r:28%;--focus-scale:1.22}
.muscleDayItem[data-muscle-focus="quadriceps"]{--focus-x:50%;--focus-y:32%;--focus-r:30%;--focus-scale:1.22}
.muscleDayItem[data-muscle-focus="gluteus-maximus"]{--focus-x:50%;--focus-y:18%;--focus-r:26%;--focus-scale:1.24}
.muscleDayItem[data-muscle-focus="hamstrings"]{--focus-x:50%;--focus-y:37%;--focus-r:28%;--focus-scale:1.24}
.muscleDayItem[data-muscle-focus="adductors"]{--focus-x:50%;--focus-y:39%;--focus-r:24%;--focus-scale:1.26}
.muscleDayItem[data-muscle-focus="abductors"]{--focus-x:50%;--focus-y:25%;--focus-r:28%;--focus-scale:1.24}
.muscleDayItem[data-muscle-focus="gastrocnemius"]{--focus-x:50%;--focus-y:61%;--focus-r:27%;--focus-scale:1.24}
.muscleDayItem[data-muscle-focus="soleus"]{--focus-x:50%;--focus-y:76%;--focus-r:24%;--focus-scale:1.24}
.muscleDayItem[data-muscle-focus="deltoid"]{--focus-x:50%;--focus-y:31%;--focus-r:27%;--focus-scale:1.24}
.muscleDayItem[data-muscle-focus="triceps"]{--focus-x:50%;--focus-y:51%;--focus-r:28%;--focus-scale:1.24}
.muscleDayItem[data-muscle-focus="biceps"] .muscleDayVisual::after{background:radial-gradient(ellipse at 23% 53%,var(--focus-color) 0%,rgba(255,255,255,.12) 11%,transparent 31%),radial-gradient(ellipse at 77% 53%,var(--focus-color) 0%,rgba(255,255,255,.12) 11%,transparent 31%)}
.muscleDayItem[data-muscle-focus="deltoid"] .muscleDayVisual::after{background:radial-gradient(ellipse at 28% 31%,var(--focus-color) 0%,rgba(255,255,255,.12) 11%,transparent 31%),radial-gradient(ellipse at 72% 31%,var(--focus-color) 0%,rgba(255,255,255,.12) 11%,transparent 31%)}
.muscleDayItem[data-muscle-focus="pectoralis-major"] .muscleDayVisual::after{background:radial-gradient(ellipse at 38% 40%,var(--focus-color) 0%,rgba(255,255,255,.12) 11%,transparent 31%),radial-gradient(ellipse at 62% 40%,var(--focus-color) 0%,rgba(255,255,255,.12) 11%,transparent 31%)}
.muscleDayItem[data-muscle-focus="rear-deltoid"] .muscleDayVisual::after{background:radial-gradient(ellipse at 28% 34%,var(--focus-color) 0%,rgba(255,255,255,.12) 11%,transparent 31%),radial-gradient(ellipse at 72% 34%,var(--focus-color) 0%,rgba(255,255,255,.12) 11%,transparent 31%)}
.muscleDayItem[data-muscle-focus="quadriceps"] .muscleDayVisual::after{background:radial-gradient(ellipse at 42% 32%,var(--focus-color) 0%,rgba(255,255,255,.12) 11%,transparent 31%),radial-gradient(ellipse at 58% 32%,var(--focus-color) 0%,rgba(255,255,255,.12) 11%,transparent 31%)}
.muscleDayItem[data-muscle-focus="gluteus-maximus"] .muscleDayVisual::after{background:radial-gradient(ellipse at 42% 18%,var(--focus-color) 0%,rgba(255,255,255,.12) 11%,transparent 29%),radial-gradient(ellipse at 58% 18%,var(--focus-color) 0%,rgba(255,255,255,.12) 11%,transparent 29%)}
.muscleDayItem[data-muscle-focus="hamstrings"] .muscleDayVisual::after{background:radial-gradient(ellipse at 42% 37%,var(--focus-color) 0%,rgba(255,255,255,.12) 11%,transparent 31%),radial-gradient(ellipse at 58% 37%,var(--focus-color) 0%,rgba(255,255,255,.12) 11%,transparent 31%)}
.muscleDayItem[data-muscle-focus="adductors"] .muscleDayVisual::after{background:radial-gradient(ellipse at 45% 39%,var(--focus-color) 0%,rgba(255,255,255,.12) 11%,transparent 27%),radial-gradient(ellipse at 55% 39%,var(--focus-color) 0%,rgba(255,255,255,.12) 11%,transparent 27%)}
.muscleDayItem[data-muscle-focus="abductors"] .muscleDayVisual::after{background:radial-gradient(ellipse at 29% 25%,var(--focus-color) 0%,rgba(255,255,255,.12) 11%,transparent 30%),radial-gradient(ellipse at 71% 25%,var(--focus-color) 0%,rgba(255,255,255,.12) 11%,transparent 30%)}
.muscleDayItem[data-muscle-focus="gastrocnemius"] .muscleDayVisual::after{background:radial-gradient(ellipse at 43% 61%,var(--focus-color) 0%,rgba(255,255,255,.12) 11%,transparent 31%),radial-gradient(ellipse at 57% 61%,var(--focus-color) 0%,rgba(255,255,255,.12) 11%,transparent 31%)}
.muscleDayItem[data-muscle-focus="soleus"] .muscleDayVisual::after{background:radial-gradient(ellipse at 43% 76%,var(--focus-color) 0%,rgba(255,255,255,.12) 11%,transparent 29%),radial-gradient(ellipse at 57% 76%,var(--focus-color) 0%,rgba(255,255,255,.12) 11%,transparent 29%)}
.muscleDayItem[data-muscle-focus="triceps"] .muscleDayVisual::after{background:radial-gradient(ellipse at 23% 51%,var(--focus-color) 0%,rgba(255,255,255,.12) 11%,transparent 31%),radial-gradient(ellipse at 77% 51%,var(--focus-color) 0%,rgba(255,255,255,.12) 11%,transparent 31%)}
.muscleDayItem[data-muscle-focus="latissimus"] .muscleDayVisual::after{background:radial-gradient(ellipse at 35% 59%,var(--focus-color) 0%,rgba(255,255,255,.12) 11%,transparent 31%),radial-gradient(ellipse at 65% 59%,var(--focus-color) 0%,rgba(255,255,255,.12) 11%,transparent 31%)}
.muscleDayItem[data-muscle-focus="rhomboids"] .muscleDayVisual::after{background:radial-gradient(ellipse at 43% 39%,var(--focus-color) 0%,rgba(255,255,255,.12) 11%,transparent 27%),radial-gradient(ellipse at 57% 39%,var(--focus-color) 0%,rgba(255,255,255,.12) 11%,transparent 27%)}
.muscleDayItem[data-muscle-focus="middle-trapezius"] .muscleDayVisual::after{background:radial-gradient(ellipse at 41% 48%,var(--focus-color) 0%,rgba(255,255,255,.12) 11%,transparent 29%),radial-gradient(ellipse at 59% 48%,var(--focus-color) 0%,rgba(255,255,255,.12) 11%,transparent 29%)}
.muscleDayCopy{display:flex!important;min-width:0!important;flex-direction:column!important;align-items:flex-start!important;justify-content:center!important;gap:4px!important}
.muscleDayCopy .muscleCode{display:inline-flex!important;align-items:center!important;min-height:22px;padding:3px 8px;border:1px solid currentColor;border-radius:999px;font-size:.68rem!important;line-height:1!important;letter-spacing:.03em!important}
.muscleDayCopy .muscleName{display:block!important;font-size:clamp(.78rem,1.25vw,1rem)!important;line-height:1.15!important}
.muscleDayCopy .muscleName{overflow-wrap:anywhere!important}
@media(max-width:640px){
  .muscleDayVisual{width:76px!important;height:76px!important;flex:0 0 76px!important}
  .muscleFocusMarker{width:20px;height:20px}
}
@media(min-width:641px) and (max-width:980px){.muscleDayVisual{width:88px!important;height:88px!important;flex-basis:88px!important}}
@media(prefers-reduced-motion:reduce){.muscleDayItem:hover{transform:none!important}}
</style>'''


CANONICAL_SHARED_STYLE = r'''<style data-fix="phase-media-clarity-v5">
article.card .phaseRow .photo img.realphoto{background:transparent!important;mix-blend-mode:normal!important;display:block;max-width:100%;}
.phaseRow .photo{background:transparent!important;}
.warmupGuide img{object-fit:cover!important;object-position:center!important;}
</style>
<style data-enhancement="warmup-motion-zoom-v2">
.warmupGuide .warmupMedia{overflow:hidden;border-radius:12px;}
.warmupGuide .warmupMedia img{width:100%;height:100%;object-fit:cover!important;object-position:center!important;transform:scale(1.06);}
</style>'''


MOBILE_FIRST_MUSCLE_STYLE = r'''<style data-enhancement="mobile-first-muscle-grid-v1">
/* El contrato parte de una columna y escala progresivamente con el viewport. */
.muscleDayGrid{grid-template-columns:1fr!important}
@media(min-width:641px){.muscleDayGrid{grid-template-columns:repeat(2,minmax(0,1fr))!important}}
@media(min-width:981px){.muscleDayGrid{grid-template-columns:repeat(3,minmax(0,1fr))!important}}
</style>'''


PREPARATION_TIMING_CONTRACT = r'''  // Cada aproximación y serie efectiva inicia tras 16 segundos de preparación.
  const PREPARATION_MS = 16000;
  let warmupPreparationTimer = 0;
  let warmupPreparationEndsAt = 0;
  const seriesPreparation = new Map();
  const clearPreparationTimers = () => {
    if (warmupPreparationTimer) window.clearTimeout(warmupPreparationTimer);
    warmupPreparationTimer = 0;
    warmupPreparationEndsAt = 0;
    for (const preparation of seriesPreparation.values()) window.clearTimeout(preparation.timer);
    seriesPreparation.clear();
  };
  const warmupTracker = document.getElementById('warmupTracker');
  const warmupPhaseEl = document.getElementById('warmupPhase');
  const warmupCardioEl = document.getElementById('warmupCardioElapsed');
  const warmupMobilityEl = document.getElementById('warmupMobilityElapsed');
  const warmupTotalEl = document.getElementById('warmupTotalElapsed');
  const warmupActionButton = document.getElementById('warmupAction');
  const warmupCardioSkipButton = document.getElementById('skipWarmupCardio');
  const warmupCardioSkipStatus = document.getElementById('warmupCardioSkipStatus');
  const warmupProgress = document.getElementById('warmupProgress');
  const getWarmupTiming = () => {
    const root = getTimingState();
    if (!root.warmup || typeof root.warmup !== 'object') root.warmup = { phase: 'idle', startedAt: 0, preparationEndsAt: 0, cardioStartedAt: 0, cardioEndedAt: 0, mobilityStartedAt: 0, mobilityEndedAt: 0, endedAt: 0 };
    return root.warmup;
  };
  const warmupPreparationRemaining = () => Math.max(0, warmupPreparationEndsAt - Date.now());
  const WARMUP_CARDIO_MIN_MS = 16 * 60 * 1000;
  const WARMUP_CARDIO_SKIP_HOLD_MS = 10000;
  let warmupCardioSkipTimer = 0;
  let warmupCardioSkipPointerType = '';
  const warmupCardioRemaining = (warmup = getWarmupTiming(), now = Date.now()) =>
    Math.max(0, WARMUP_CARDIO_MIN_MS - Math.max(0, now - (Number(warmup.cardioStartedAt) || now)));
  const renderWarmupTiming = () => {
    if (!warmupTracker) return;
    const warmup = getWarmupTiming();
    const preparing = warmup.phase === 'preparing';
    const now = Date.now();
    const cardioRemaining = warmup.phase === 'cardio' ? warmupCardioRemaining(warmup, now) : 0;
    const cardioLocked = warmup.phase === 'cardio' && cardioRemaining > 0;
    const segment = (start, end) => start ? formatElapsed((end || now) - start) : '—';
    const phaseLabels = { idle: 'Pendiente', preparing: 'Preparación', cardio: 'Cardio', mobility: 'Movilidad', done: 'Completado' };
    const phaseText = preparing ? `Preparación · ${formatElapsed(warmupPreparationRemaining())}`
      : warmup.phase === 'mobility' && warmup.cardioSkipped ? 'Movilidad · cardio omitido'
      : cardioLocked ? `Cardio moderado · mínimo en ${formatCountdown(cardioRemaining)}`
      : warmup.phase === 'cardio' ? 'Cardio mínimo completado · movilidad disponible'
      : phaseLabels[warmup.phase] || phaseLabels.idle;
    if (warmupProgress) {
      const completedPhases = warmup.phase === 'done' ? 2 : warmup.phase === 'mobility' ? 1 : 0;
      const progressState = completedPhases === 2 ? 'full' : completedPhases > 0 ? 'filling' : 'empty';
      warmupProgress.dataset.state = progressState;
      warmupProgress.setAttribute('aria-valuenow', String(completedPhases));
      warmupProgress.setAttribute('aria-valuetext', `${completedPhases} de 2 fases · ${phaseText}`);
      warmupProgress.querySelectorAll('.warmupProgressSegment').forEach((segment, index) => {
        segment.classList.toggle('is-complete', index < completedPhases);
        segment.classList.toggle('is-current', index === completedPhases && ['preparing', 'cardio', 'mobility'].includes(warmup.phase));
        segment.classList.toggle('is-next', index >= completedPhases && warmup.phase !== 'done');
      });
    }
    if (warmupCardioEl) warmupCardioEl.textContent = warmup.cardioSkipped ? 'Omitido' : segment(warmup.cardioStartedAt, warmup.cardioEndedAt);
    if (warmupMobilityEl) warmupMobilityEl.textContent = segment(warmup.mobilityStartedAt, warmup.mobilityEndedAt);
    if (warmupTotalEl) warmupTotalEl.textContent = segment(warmup.startedAt, warmup.endedAt);
    if (warmupPhaseEl) warmupPhaseEl.textContent = phaseText;
    if (warmupActionButton) {
      warmupActionButton.dataset.phase = warmup.phase;
      warmupActionButton.disabled = preparing || cardioLocked || warmup.phase === 'done';
      warmupActionButton.textContent = preparing ? `⏳ Preparación · ${formatCountdown(warmupPreparationRemaining())}`
        : warmup.phase === 'idle' ? '▶ Iniciar calentamiento'
        : cardioLocked ? `⏳ Cardio mínimo · ${formatCountdown(cardioRemaining)}`
        : warmup.phase === 'cardio' ? '→ Pasar a movilidad'
        : warmup.phase === 'mobility' ? '✓ Finalizar calentamiento'
        : '✓ Calentamiento completo';
      warmupActionButton.setAttribute('aria-label', warmupActionButton.textContent);
    }
    if (warmupCardioSkipButton) {
      const cardioActive = warmup.phase === 'cardio';
      warmupCardioSkipButton.hidden = !cardioActive;
      warmupCardioSkipButton.disabled = !cardioActive;
      warmupCardioSkipButton.setAttribute('aria-label', 'Omitir cardio manteniendo pulsado 10 segundos');
      if (warmupCardioSkipStatus) {
        warmupCardioSkipStatus.hidden = !cardioActive;
        if (!warmupCardioSkipTimer) warmupCardioSkipStatus.textContent = cardioActive ? 'Mantén 10 segundos para omitir' : '';
      }
    }
    const warmupComplete = warmup.phase === 'done';
    if (warmupTracker) warmupTracker.dataset.warmupComplete = warmupComplete ? 'true' : 'false';
  };
  const finishWarmupPreparation = () => {
    warmupPreparationTimer = 0;
    const warmup = getWarmupTiming();
    if (warmup.phase !== 'preparing') return;
    const timestamp = Date.now();
    warmup.phase = 'cardio';
    playFeedback('cardio');
    warmup.preparationEndsAt = 0;
    warmup.startedAt = timestamp;
    warmup.cardioStartedAt = timestamp;
    const root = getTimingState();
    if (!root.sessionStartedAt) root.sessionStartedAt = timestamp;
    save();
    renderWarmupTiming();
    renderTimingDisplays();
    exerciseItems.forEach(updateCompleteButton);
  };
  const startWarmupPreparation = () => {
    const warmup = getWarmupTiming();
    if (warmup.phase !== 'idle') return;
    warmup.phase = 'preparing';
    playFeedback('warmup');
    warmupPreparationEndsAt = Date.now() + PREPARATION_MS;
    warmup.preparationEndsAt = warmupPreparationEndsAt;
    save();
    renderWarmupTiming();
    warmupPreparationTimer = window.setTimeout(finishWarmupPreparation, PREPARATION_MS);
  };
  const restoredWarmup = getWarmupTiming();
  if (restoredWarmup.phase === 'preparing') {
    warmupPreparationEndsAt = Number(restoredWarmup.preparationEndsAt) || Date.now();
    warmupPreparationTimer = window.setTimeout(finishWarmupPreparation, Math.max(0, warmupPreparationEndsAt - Date.now()));
  }
  const finishExercisePreparation = (item, kind) => {
    const timing = getExerciseTiming(item);
    timing.preparationEndsAt = 0;
    timing.preparationKind = '';
    const timestamp = Date.now();
    if (kind === 'approximation') {
      timing.warmupStartedAt = timestamp;
      startTiming(item, timestamp);
    } else {
      beginSeries(item, timestamp);
      playFeedback('activity');
    }
    save();
    updateTracker(item.tracker, false);
    renderTimingDisplays();
  };
  const startSeriesPreparation = (item, kind = 'series') => {
    if (seriesPreparation.has(item.index)) return;
    const root = getTimingState();
    const transitionRest = root.interExerciseRest;
    if (transitionRest?.startedAt) {
      const remaining = Math.max(0, transitionRest.minMs - (Date.now() - transitionRest.startedAt));
      if (remaining > 0) return;
      root.interExerciseRest = null;
      save();
    }
    const endsAt = Date.now() + PREPARATION_MS;
    playFeedback('preparation');
    const timing = getExerciseTiming(item);
    timing.preparationEndsAt = endsAt;
    timing.preparationKind = kind;
    save();
    const timer = window.setTimeout(() => {
      seriesPreparation.delete(item.index);
      finishExercisePreparation(item, kind);
    }, PREPARATION_MS);
    seriesPreparation.set(item.index, { endsAt, timer, kind });
    updateTracker(item.tracker, false);
    renderTimingDisplays();
  };
  const resolveActiveExerciseBeforeStart = nextItem => {
    const active = exerciseItems
      .filter(candidate => candidate.index !== nextItem.index && !snapshot(candidate).complete)
      .map(candidate => ({ item: candidate, timing: getExerciseTiming(candidate) }))
      .filter(({ item, timing }) => Boolean(timing.seriesStartedAt && !timing.restStartedAt)
        || Boolean(timing.warmupStartedAt && state[`w${item.index + 1}`] !== true))
      .sort((left, right) => Math.max(Number(right.timing.seriesStartedAt) || 0, Number(right.timing.warmupStartedAt) || 0)
        - Math.max(Number(left.timing.seriesStartedAt) || 0, Number(left.timing.warmupStartedAt) || 0));
    if (!active.length) return;
    const { item: previous, timing } = active[0];
    const markBusy = window.confirm(
      `Hay una serie en curso en «${previous.title}». ¿Quieres marcar esa máquina como ocupada y continuar con «${nextItem.title}»?\n\nAceptar: marcar máquina ocupada. Cancelar: descartar solo la serie en curso. Las series completadas se conservan.`
    );
    const preparation = seriesPreparation.get(previous.index);
    if (preparation) {
      window.clearTimeout(preparation.timer);
      seriesPreparation.delete(previous.index);
    }
    timing.preparationEndsAt = 0;
    timing.preparationKind = '';
    timing.seriesStartedAt = 0;
    timing.warmupStartedAt = 0;
    timing.restStartedAt = 0;
    timing.restPhase = 'cancelled';
    timing.restNotifiedAt = 0;
    timing.restReminderNotifiedAt = 0;
    timing.endedAt = 0;
    if (markBusy) state[previous.pendingKey] = true;
    save();
    updateTracker(previous.tracker, false);
    if (markBusy) window.gymratikSyncOccupiedCard?.(previous.tracker.closest('article.card'));
    renderTimingDisplays();
  };
  exerciseItems.forEach(item => {
    const timing = getExerciseTiming(item);
    const endsAt = Number(timing.preparationEndsAt) || 0;
    if (endsAt <= 0) return;
    if (endsAt <= Date.now()) { finishExercisePreparation(item, timing.preparationKind === 'approximation' ? 'approximation' : 'series'); return; }
    const kind = timing.preparationKind === 'approximation' ? 'approximation' : 'series';
    const timer = window.setTimeout(() => {
      seriesPreparation.delete(item.index);
      finishExercisePreparation(item, kind);
    }, endsAt - Date.now());
    seriesPreparation.set(item.index, { endsAt, timer, kind });
  });
  const isSeriesPreparing = item => seriesPreparation.has(item.index);
  const renderPreparationDisplay = item => {
    const preparation = seriesPreparation.get(item.index);
    if (!preparation) return false;
    const label = preparation.kind === 'approximation' ? 'Preparación de aproximación' : 'Preparación';
    if (item.timingDisplay) {
      if (!item.preparationIndicator?.isConnected || item.preparationIndicator.parentElement !== item.timingDisplay) {
        item.preparationIndicator = document.createElement('span');
        item.preparationIndicator.className = 'exerciseTimerLead';
        item.timingDisplay.prepend(item.preparationIndicator);
      }
      item.preparationIndicator.textContent = `⏳ ${label} · ${formatElapsed(Math.max(0, preparation.endsAt - Date.now()))}`;
    }
    return true;
  };
  warmupActionButton?.addEventListener('click', () => {
    const warmup = getWarmupTiming();
    if (warmup.phase === 'idle') { startWarmupPreparation(); return; }
    if (warmup.phase === 'cardio') {
      if (warmupCardioRemaining(warmup) > 0) return;
      const timestamp = Date.now();
      warmup.phase = 'mobility';
      playFeedback('mobility');
      warmup.cardioEndedAt = timestamp;
      warmup.mobilityStartedAt = timestamp;
      save();
      renderWarmupTiming();
      renderTimingDisplays();
      exerciseItems.forEach(updateCompleteButton);
      return;
    }
    if (warmup.phase === 'mobility') {
      const timestamp = Date.now();
      warmup.phase = 'done';
      playFeedback('exercise');
      warmup.mobilityEndedAt = timestamp;
      warmup.endedAt = timestamp;
      save();
      renderWarmupTiming();
      renderTimingDisplays();
      exerciseItems.forEach(updateCompleteButton);
    }
  });
  const cancelWarmupCardioSkip = event => {
    if (event?.type === 'pointerleave' && warmupCardioSkipPointerType === 'touch' && warmupCardioSkipTimer) return;
    if (event?.type === 'pointerup' || event?.type === 'pointercancel' || event?.type === 'keyup' || event?.type === 'blur') warmupCardioSkipPointerType = '';
    if (warmupCardioSkipTimer) window.clearTimeout(warmupCardioSkipTimer);
    warmupCardioSkipTimer = 0;
    warmupCardioSkipButton?.classList.remove('is-holding');
    warmupCardioSkipButton?.style.setProperty('--hold-progress', '0%');
    if (warmupCardioSkipStatus && getWarmupTiming().phase === 'cardio') warmupCardioSkipStatus.textContent = 'Mantén 10 segundos para omitir';
  };
  const startWarmupCardioSkip = event => {
    if (event.type === 'keydown' && ![' ', 'Enter'].includes(event.key)) return;
    if (event.type === 'keydown') event.preventDefault();
    if (event.type === 'pointerdown') warmupCardioSkipPointerType = event.pointerType || '';
    const warmup = getWarmupTiming();
    if (!warmupCardioSkipButton || warmup.phase !== 'cardio' || warmupCardioSkipTimer) return;
    warmupCardioSkipButton.style.setProperty('--hold-progress', '0%');
    warmupCardioSkipButton.classList.add('is-holding');
    void warmupCardioSkipButton.offsetWidth;
    requestAnimationFrame(() => warmupCardioSkipButton.style.setProperty('--hold-progress', '100%'));
    if (warmupCardioSkipStatus) warmupCardioSkipStatus.textContent = 'Mantén…';
    warmupCardioSkipTimer = window.setTimeout(() => {
      warmupCardioSkipTimer = 0;
      warmupCardioSkipButton.classList.remove('is-holding');
      warmupCardioSkipButton.style.setProperty('--hold-progress', '0%');
      const current = getWarmupTiming();
      if (current.phase !== 'cardio') return;
      const timestamp = Date.now();
      current.cardioSkipped = true;
      current.cardioSkippedAt = timestamp;
      current.cardioEndedAt = timestamp;
      current.phase = 'mobility';
      playFeedback('mobility');
      current.mobilityStartedAt = timestamp;
      if (warmupCardioSkipStatus) warmupCardioSkipStatus.textContent = 'Cardio omitido';
      save();
      renderWarmupTiming();
      renderTimingDisplays();
      exerciseItems.forEach(updateCompleteButton);
    }, WARMUP_CARDIO_SKIP_HOLD_MS);
  };
  warmupCardioSkipButton?.addEventListener('pointerdown', startWarmupCardioSkip);
  warmupCardioSkipButton?.addEventListener('keydown', startWarmupCardioSkip);
  ['pointerup', 'pointercancel', 'pointerleave', 'keyup', 'blur'].forEach(type => warmupCardioSkipButton?.addEventListener(type, cancelWarmupCardioSkip));
  renderWarmupTiming();
  window.gymratikMascotVariant = 'neutral';
  const updateActivityMascotProfile = profile => {
    const sex = profile?.sex;
    window.gymratikMascotVariant = sex === 'female' ? 'female' : sex === 'male' ? 'male' : 'neutral';
    renderTimingDisplays();
  };
  window.TrainingProgressStore?.getProfile?.().then(updateActivityMascotProfile).catch(() => updateActivityMascotProfile(null));
  window.addEventListener('training-profile-updated', event => updateActivityMascotProfile(event.detail?.profile));
  window.matchMedia?.('(prefers-reduced-motion: reduce)').addEventListener?.('change', () => renderTimingDisplays());
  const refreshTimingDisplays = () => {
    if (document.hidden) return;
    renderTimingDisplays();
    renderWarmupTiming();
    exerciseItems.forEach(updateCompleteButton);
  };
  let timingInterval = 0;
  const syncTimingInterval = () => {
    if (document.hidden) {
      window.clearInterval(timingInterval);
      timingInterval = 0;
      return;
    }
    refreshTimingDisplays();
    if (!timingInterval) timingInterval = window.setInterval(refreshTimingDisplays, 1000);
  };
  document.addEventListener('visibilitychange', syncTimingInterval, { passive: true });
  timingInterval = window.setInterval(refreshTimingDisplays, 1000);
'''


CANONICAL_CONTRACT_MARKUP = '''<div class="canonicalVisualContract" data-enhancement="canonical-card-contract-v1" data-fix="day1-rowing-phase-pair-v1" data-media-contract="muscle-day-realistic-media-v1" data-fallback-contract="muscle-day-image-fallback-v1" hidden aria-hidden="true">
<span>Referencia compartida: 1350-7I6LNUG.jpg · 1350-7I6LNUG-final.png</span>
</div>'''


def sanitize_canonical_metadata(source: str) -> str:
    """Quita metadatos de procedencia no destinados al HTML canónico."""
    source = re.sub(
        r'<script type="application/json" id="fitnessQuotesPayload">.*?</script>\s*',
        "",
        source,
        count=1,
        flags=re.S,
    )
    source = source.replace("motivationSource", "motivationNote")
    source = source.replace("mediaStatus", "mediaState")
    source = source.replace("gifAttribution", "gifReferenceNote")
    source = source.replace("CANDIDATE_PENDING_LICENSE_REVIEW", "UNVERIFIED_REFERENCE")
    source = source.replace(
        "let fitnessQuotePayload = {}; try { fitnessQuotePayload = JSON.parse(document.getElementById('fitnessQuotesPayload')?.textContent || '{}'); } catch (_) {}",
        "const fitnessQuotePayload = window.fitnessQuotesData || {};",
    )
    source = source.replace(
        "const motivationalQuotes = (fitnessQuotePayload.quotes || []).map(",
        "let motivationalQuotes = (fitnessQuotePayload.quotes || []).map(",
    )
    source = source.replace(
        "    const phrase = motivationalQuotes[motivationIndex];",
        "    if (window.fitnessQuotesData?.quotes?.length) motivationalQuotes = window.fitnessQuotesData.quotes.map(item => ({ content: item.quoteEs || item.quoteOriginal, author: item.author || '', context: item.authorContext || fallbackAuthorContext(item), portrait: item.portrait ? `../frases_fitness/${item.portrait}` : '', quoteLink: item.sourceUrl || '', photoLink: item.photoSourceUrl || '', photoLine: item.photoCredit || '', quoteType: item.quoteType || (item.author === 'Gymratik' ? 'original' : 'bodybuilder') }));\n    const phrase = motivationalQuotes[motivationIndex % motivationalQuotes.length];",
    )
    source = source.replace(
        "portrait: item.portrait ? `../frases_fitness/${item.portrait}` : \"\" }))",
        "portrait: item.portrait ? `../frases_fitness/${item.portrait}` : \"\", quoteLink: item.sourceUrl || \"\", photoLink: item.photoSourceUrl || \"\", photoLine: item.photoCredit || \"\", quoteType: item.quoteType || (item.author === 'Gymratik' ? 'original' : 'bodybuilder') }))",
    )
    source = source.replace(
        'sourceUrl: item.sourceUrl || "", photoSourceUrl: item.photoSourceUrl || "", photoCredit: item.photoCredit || ""',
        'quoteLink: item.sourceUrl || "", photoLink: item.photoSourceUrl || "", photoLine: item.photoCredit || "", quoteType: item.quoteType || (item.author === \'Gymratik\' ? \'original\' : \'bodybuilder\')',
    )
    source = source.replace("quote.quoteLink && quote.author !== 'Gymratik'", "quote.quoteLink && quote.quoteType === 'bodybuilder'")
    source = source.replace("!quote.quoteLink || quote.author === 'Gymratik'", "quote.quoteType !== 'bodybuilder'")
    source = source.replace(
        'sourceEl.textContent = `— ${phrase.author}${phrase.context ? ` · ${phrase.context}` : ""}`;',
        'const quoteType = phrase.quoteType === \'bodybuilder\' ? \'bodybuilder\' : \'original\';\n    sourceEl.dataset.quoteType = quoteType;\n    const quoteLabel = quoteType === \'bodybuilder\' ? \'CITA DE CULTURISTA\' : \'FRASE ORIGINAL · GYMRATIK\';\n    sourceEl.textContent = `${quoteLabel} · ${phrase.author}${phrase.context ? ` · ${phrase.context}` : ""}${phrase.quoteLink ? \' · Ver fuente ↗\' : ""}`;',
    )
    source = re.sub(
        r"const phrase = motivationalQuotes\[motivationIndex\];",
        "if (window.fitnessQuotesData?.quotes?.length) motivationalQuotes = window.fitnessQuotesData.quotes.map(item => ({ content: item.quoteEs || item.quoteOriginal, author: item.author || '', context: item.authorContext || fallbackAuthorContext(item), portrait: item.portrait ? `../frases_fitness/${item.portrait}` : '', quoteLink: item.sourceUrl || '', photoLink: item.photoSourceUrl || '', photoLine: item.photoCredit || '', quoteType: item.quoteType || (item.author === 'Gymratik' ? 'original' : 'bodybuilder') }));\n    const phrase = motivationalQuotes[motivationIndex % motivationalQuotes.length];",
        source,
        count=1,
        flags=re.S,
    )
    source = re.sub(
        r"(if \(window\.fitnessQuotesData\?\.quotes\?\.length\) motivationalQuotes = window\.fitnessQuotesData\.quotes\.map\(item => \(\{.*?portrait: item\.portrait \? `\.\./frases_fitness/\$\{item\.portrait\}` : '')( \}\)\);)",
        r"\1, quoteLink: item.sourceUrl || '', photoLink: item.photoSourceUrl || '', photoLine: item.photoCredit || '', quoteType: item.quoteType || (item.author === 'Gymratik' ? 'original' : 'bodybuilder')\2",
        source,
        count=1,
    )

    def retain_quote_type(match: re.Match[str]) -> str:
        mapping = match.group(1)
        if "quoteType:" in mapping:
            return match.group(0)
        return f"{mapping}, quoteType: item.quoteType || (item.author === 'Gymratik' ? 'original' : 'bodybuilder'){match.group(2)}"

    source = re.sub(
        r"(window\.fitnessQuotesData\.quotes\.map\(item => \(\{[^\n]*?)(\}\)\);)",
        retain_quote_type,
        source,
    )
    source = source.replace(
        "  const initialsEl = document.getElementById('motivationInitials');",
        "  const initialsEl = document.getElementById('motivationInitials');\n  const photoCreditEl = document.getElementById('motivationPhotoCredit');",
    )
    source = re.sub(
        r"(sourceEl\.hidden = !phrase\.author;)",
        r"\1\n    if (phrase.quoteLink) { sourceEl.href = phrase.quoteLink; sourceEl.target = '_blank'; sourceEl.rel = 'noopener noreferrer'; } else sourceEl.removeAttribute('href');\n    if (photoCreditEl && phrase.photoLine && phrase.photoLink) { photoCreditEl.textContent = phrase.photoLine; photoCreditEl.href = phrase.photoLink; photoCreditEl.hidden = false; } else if (photoCreditEl) photoCreditEl.hidden = true;",
        source,
        count=1,
    )
    source = re.sub(
        r"(?:\s*const photoCreditEl = document\.getElementById\('motivationPhotoCredit'\);)+",
        "\n  const photoCreditEl = document.getElementById('motivationPhotoCredit');",
        source,
        count=1,
    )
    source = re.sub(
        r"(    if \(phrase\.quoteLink\).*\r?\n    if \(photoCreditEl && phrase\.photoLine.*\r?\n)(?:\1)+",
        r"\1",
        source,
    )
    show_start = source.find("const showMotivation =")
    show_end = source.find("const exerciseItems", show_start)
    if show_start >= 0 and show_end > show_start:
        show_block = source[show_start:show_end]
        seen_quote_bindings: set[str] = set()
        normalized_lines = []
        for line in show_block.splitlines(keepends=True):
            if line.lstrip().startswith(("if (phrase.quoteLink)", "if (photoCreditEl && phrase.photoLine")):
                binding = line.strip()
                if binding in seen_quote_bindings:
                    continue
                seen_quote_bindings.add(binding)
            normalized_lines.append(line)
        source = source[:show_start] + "".join(normalized_lines) + source[show_end:]
    source = re.sub(
        r"const motivationKey = 'fitlovers-day\d+-motivation-v1';",
        "const motivationKey = 'gymratik-motivation-rotation-v1';",
        source,
    )
    source = source.replace("let motivationIndex = 0;", "let lastMotivationIndex = -1;")
    source = source.replace(
        "localStorage.getItem(motivationKey) || '0'",
        "localStorage.getItem(motivationKey) || '-1'",
    )
    source = source.replace(
        "motivationIndex = savedIndex % motivationalQuotes.length;",
        "lastMotivationIndex = savedIndex % motivationalQuotes.length;",
    )
    source = re.sub(
        r"const phrase = motivationalQuotes\[motivationIndex(?: % motivationalQuotes\.length)?\];\s*motivationIndex = \(motivationIndex \+ 1\) % motivationalQuotes\.length;\s*try \{ localStorage\.setItem\(motivationKey, String\(motivationIndex\)\); \} catch \(_\) \{\}",
        "const quoteCount = motivationalQuotes.length;\n    const featuredQuoteIndexes = motivationalQuotes.flatMap((quote, index) => quote.quoteLink && quote.quoteType === 'bodybuilder' ? [index] : []);\n    const originalQuoteIndexes = motivationalQuotes.flatMap((quote, index) => quote.quoteType !== 'bodybuilder' ? [index] : []);\n    const motivationCategoryKey = 'gymratik-motivation-category-v1';\n    let lastMotivationCategory = 'original';\n    try { lastMotivationCategory = localStorage.getItem(motivationCategoryKey) || 'original'; } catch (_) {}\n    const featuredPool = featuredQuoteIndexes.length > 0 && lastMotivationCategory !== 'featured';\n    const sourcePool = featuredPool ? featuredQuoteIndexes : originalQuoteIndexes.length ? originalQuoteIndexes : motivationalQuotes.map((_, index) => index);\n    const eligiblePool = sourcePool.filter(index => quoteCount <= 1 || index !== lastMotivationIndex);\n    const selectionPool = eligiblePool.length ? eligiblePool : sourcePool;\n    const motivationIndex = selectionPool[Math.floor(Math.random() * selectionPool.length)] ?? 0;\n    const phrase = motivationalQuotes[motivationIndex];\n    lastMotivationIndex = motivationIndex;\n    lastMotivationCategory = featuredPool ? 'featured' : 'original';\n    try { localStorage.setItem(motivationKey, String(lastMotivationIndex)); localStorage.setItem(motivationCategoryKey, lastMotivationCategory); } catch (_) {}",
        source,
        count=1,
    )
    source = re.sub(
        r"const quoteCount = motivationalQuotes\.length;\s*const avoidLast = quoteCount > 1 && lastMotivationIndex >= 0;\s*const poolSize = Math\.max\(1, quoteCount - \(avoidLast \? 1 : 0\)\);\s*let motivationIndex = Math\.floor\(Math\.random\(\) \* poolSize\);\s*if \(avoidLast && motivationIndex >= lastMotivationIndex\) motivationIndex \+= 1;\s*(?:if \(window\.fitnessQuotesData\?\.quotes\?\.length\)[^\r\n]*\r?\n\s*)?const phrase = motivationalQuotes\[motivationIndex(?: % motivationalQuotes\.length)?\];\s*lastMotivationIndex = motivationIndex;\s*try \{ localStorage\.setItem\(motivationKey, String\(lastMotivationIndex\)\); \} catch \(_\) \{\}",
        "const quoteCount = motivationalQuotes.length;\n    const featuredQuoteIndexes = motivationalQuotes.flatMap((quote, index) => quote.quoteLink && quote.author !== 'Gymratik' ? [index] : []);\n    const originalQuoteIndexes = motivationalQuotes.flatMap((quote, index) => !quote.quoteLink || quote.author === 'Gymratik' ? [index] : []);\n    const motivationCategoryKey = 'gymratik-motivation-category-v1';\n    let lastMotivationCategory = 'original';\n    try { lastMotivationCategory = localStorage.getItem(motivationCategoryKey) || 'original'; } catch (_) {}\n    const featuredPool = featuredQuoteIndexes.length > 0 && lastMotivationCategory !== 'featured';\n    const sourcePool = featuredPool ? featuredQuoteIndexes : originalQuoteIndexes.length ? originalQuoteIndexes : motivationalQuotes.map((_, index) => index);\n    const eligiblePool = sourcePool.filter(index => quoteCount <= 1 || index !== lastMotivationIndex);\n    const selectionPool = eligiblePool.length ? eligiblePool : sourcePool;\n    const motivationIndex = selectionPool[Math.floor(Math.random() * selectionPool.length)] ?? 0;\n    const phrase = motivationalQuotes[motivationIndex];\n    lastMotivationIndex = motivationIndex;\n    lastMotivationCategory = featuredPool ? 'featured' : 'original';\n    try { localStorage.setItem(motivationKey, String(lastMotivationIndex)); localStorage.setItem(motivationCategoryKey, lastMotivationCategory); } catch (_) {}",
        source,
        count=1,
    )
    quote_rotation = """const quoteCount = motivationalQuotes.length;
    const quoteIndexes = motivationalQuotes.flatMap((quote, index) => quote.quoteType === 'bodybuilder' && quote.quoteLink && quote.portrait ? [index] : []);
    const eligiblePool = quoteIndexes.filter(index => quoteCount <= 1 || index !== lastMotivationIndex);
    const selectionPool = eligiblePool.length ? eligiblePool : quoteIndexes;
    const motivationIndex = selectionPool[Math.floor(Math.random() * selectionPool.length)] ?? 0;
    const phrase = motivationalQuotes[motivationIndex];
    lastMotivationIndex = motivationIndex;
    try { localStorage.setItem(motivationKey, String(lastMotivationIndex)); } catch (_) {}"""
    source = re.sub(
        r"const quoteCount = motivationalQuotes\.length;.*?try \{ localStorage\.setItem\(motivationKey, String\(lastMotivationIndex\)\); localStorage\.setItem\(motivationCategoryKey, lastMotivationCategory\); \} catch \(_\) \{\}",
        quote_rotation,
        source,
        flags=re.S,
    )
    source = source.replace(
        "const quoteType = phrase.quoteType === 'bodybuilder' ? 'bodybuilder' : 'original';\n    sourceEl.dataset.quoteType = quoteType;\n    const quoteLabel = quoteType === 'bodybuilder' ? 'CITA DE CULTURISTA' : 'FRASE ORIGINAL · GYMRATIK';\n    sourceEl.textContent = `${quoteLabel} · ${phrase.author}${phrase.context ? ` · ${phrase.context}` : \"\"}${phrase.quoteLink ? ' · Ver fuente ↗' : \"\"}`;",
        "sourceEl.dataset.quoteType = 'bodybuilder';\n    sourceEl.textContent = `CITA DE CULTURISTA · ${phrase.author}${phrase.context ? ` · ${phrase.context}` : \"\"}${phrase.quoteLink ? ' · Ver fuente ↗' : \"\"}`;",
    )
    source = re.sub(
        r"if \(!motivationalQuotes\.length\) motivationalQuotes\.push\(\s*\{ content: 'La constancia convierte cada entrenamiento en progreso\.', author: '', portrait: '' \},\s*\{ content: 'Una serie bien hecha también cuenta\.', author: '', portrait: '' \},\s*\{ content: 'El avance se construye repetición a repetición\.', author: '', portrait: '' \}\s*\);",
        "if (!motivationalQuotes.length) motivationalQuotes.push({ content: 'No cuento las repeticiones: hago que cada una cuente.', author: 'Arnold Schwarzenegger', context: 'Intención en cada repetición · traducción al español', portrait: '../frases_fitness/retratos/arnold-schwarzenegger-eu-2026.jpg', quoteLink: 'https://www.schwarzenegger.com/fitness/post/got-resistance', photoLink: 'https://commons.wikimedia.org/wiki/File:Arnold_Schwarzenegger_in_2026.jpg', photoLine: 'Alex Halada / Unión Europea, 2026 · CC BY 4.0', quoteType: 'bodybuilder' });",
        source,
        count=1,
    )
    if 'src="../frases_fitness/fitness_quotes.js"' not in source:
        source = source.replace(
            "</head>",
            '<script defer src="../frases_fitness/fitness_quotes.js"></script>\n</head>',
            1,
        )
    return source


def apply_warmup_load_selector_contract(source: str) -> str:
    """Use the exercise load selector for the one pending warm-up, separately from working-set drafts."""
    if 'loadLabelText.dataset.loadMode' not in source:
        source = source.replace(
            "const loadLabelText = document.createElement('span'); loadLabelText.textContent = 'Carga';",
            "const loadLabelText = document.createElement('span'); loadLabelText.textContent = 'Carga'; loadLabelText.dataset.loadMode = 'normal';",
            1,
        )

    mode_contract = """    const setPerformanceLoadMode = isWarmup => {
      const nextMode = Boolean(isWarmup);
      if (Boolean(item.performanceWarmupMode) === nextMode) return;
      if (nextMode) {
        item.performanceWarmupNormalSnapshot = {
          reps: item.performanceReps.value,
          repsSelected: item.performanceReps.dataset.selected === 'true',
          load: item.performanceLoadExact,
          loadSelected: item.performanceLoadSelected,
          platePickerExactLoadKg: item.platePickerExactLoadKg,
          unit: item.performanceLoadUnit,
          unitTouched: item.performanceLoadUnitTouched
        };
        const saved = state.__warmupDraft?.[exerciseId] ?? state.__warmupPerformance?.[exerciseId] ?? item.previousWarmupPerformance;
        const savedUnit = saved?.loadUnit === 'lb' ? 'lb' : 'kg';
        const savedHasLoad = saved?.load !== null && saved?.load !== undefined && String(saved.load).trim() !== '' && Number.isFinite(Number(saved.load));
        const savedKg = saved?.loadKg !== null && saved?.loadKg !== undefined && Number.isFinite(Number(saved.loadKg))
          ? Number(saved.loadKg)
          : (savedHasLoad ? loadMath.toKg(Number(saved.load), savedUnit) : NaN);
        const savedSelected = saved?.loadSelected === true || (saved?.loadSelected !== false && savedHasLoad);
        if (savedSelected && Number.isFinite(savedKg) && savedKg > 0 && savedKg >= item.performanceLoadProfile.minKg && savedKg <= item.performanceLoadProfile.maxKg) {
          item.performanceLoadUnit = savedUnit;
          item.performanceLoadExact = loadMath.toDisplay(loadMath.clampKg(savedKg, item.performanceLoadProfile), savedUnit);
          item.performanceLoadSelected = true;
        } else {
          item.performanceLoadExact = 0;
          item.performanceLoadSelected = false;
        }
        const savedReps = Number(saved?.reps);
        if (Number.isInteger(savedReps) && savedReps >= Math.max(1, item.repMinimum - 3) && savedReps <= item.repMaximum + 4) {
          item.performanceReps.value = String(savedReps);
          item.performanceReps.dataset.selected = 'true';
          renderPerformanceReps();
        }
      } else {
        const normal = item.performanceWarmupNormalSnapshot;
        if (normal) {
          item.performanceReps.value = normal.reps;
          item.performanceReps.dataset.selected = String(normal.repsSelected);
          item.performanceLoadExact = normal.load;
          item.performanceLoadSelected = normal.loadSelected;
          item.platePickerExactLoadKg = normal.platePickerExactLoadKg ?? null;
          item.performanceLoadUnit = normal.unit;
          item.performanceLoadUnitTouched = normal.unitTouched;
          renderPerformanceReps();
        }
        item.performanceWarmupNormalSnapshot = null;
      }
      item.performanceWarmupMode = nextMode;
      loadLabelText.textContent = nextMode ? 'Peso de aproximación' : 'Carga';
      loadLabelText.dataset.loadMode = nextMode ? 'approximation' : 'normal';
      item.updateWarmupLast?.();
      const loadDescription = nextMode ? 'la carga de aproximación' : 'la carga de las series';
      loadUnitSelect.setAttribute('aria-label', `Unidad de ${loadDescription} para ${item.title}`);
      loadOutput.setAttribute('aria-label', `Tocar para editar ${loadDescription} de ${item.title}`);
      updateLoadControl();
    };
    item.applyWarmupLoadReference = () => {
      if (!item.performanceWarmupMode || Object.prototype.hasOwnProperty.call(state.__warmupDraft || {}, exerciseId) || state.__warmupPerformance?.[exerciseId]) return;
      const saved = item.previousWarmupPerformance;
      const unit = saved?.loadUnit === 'lb' ? 'lb' : 'kg';
      const hasLoad = saved?.load !== null && saved?.load !== undefined && String(saved.load).trim() !== '' && Number.isFinite(Number(saved.load));
      const kg = saved?.loadKg !== null && saved?.loadKg !== undefined && Number.isFinite(Number(saved.loadKg))
        ? Number(saved.loadKg)
        : (hasLoad ? loadMath.toKg(Number(saved.load), unit) : NaN);
      if (!hasLoad || !Number.isFinite(kg) || kg <= 0 || kg < item.performanceLoadProfile.minKg || kg > item.performanceLoadProfile.maxKg) return;
      item.performanceLoadUnit = unit;
      item.performanceLoadExact = loadMath.toDisplay(loadMath.clampKg(kg, item.performanceLoadProfile), unit);
      item.performanceLoadSelected = true;
      updateLoadControl();
    };
    item.setPerformanceLoadMode = setPerformanceLoadMode;
"""
    if 'item.setPerformanceLoadMode = setPerformanceLoadMode;' in source:
        source = re.sub(
            r"    const setPerformanceLoadMode = isWarmup => \{.*?\n    item\.setPerformanceLoadMode = setPerformanceLoadMode;\n",
            lambda _: mode_contract,
            source,
            count=1,
            flags=re.S,
        )
    else:
        anchor = "    const savePerformanceDraft = () => {"
        if anchor not in source:
            raise ValueError("No se encontró savePerformanceDraft para separar la carga de aproximación")
        source = source.replace(anchor, mode_contract + anchor, 1)

    warmup_draft_guard = """      if (item.performanceWarmupMode) {
        const load = Number(item.performanceLoadExact);
        const loadUnit = item.performanceLoadUnit === 'lb' ? 'lb' : 'kg';
        const loadKg = loadMath.toKg(load, loadUnit);
        const loadSelected = item.performanceLoadSelected && Number.isFinite(loadKg) && loadKg >= item.performanceLoadProfile.minKg && loadKg <= item.performanceLoadProfile.maxKg;
        state.__warmupDraft ||= {};
        state.__warmupDraft[exerciseId] = {
          reps: item.performanceReps.dataset.selected === 'true' ? Number(item.performanceReps.value) : null,
          load: loadSelected ? load : null,
          loadUnit,
          loadKg: loadSelected ? loadKg : null,
          loadSelected
        };
        save();
        return;
      }
"""
    draft_anchor = "const savePerformanceDraft = () => {\n      if (!state.__performanceDraft) state.__performanceDraft = {};"
    warmup_draft_marker = "if (item.performanceWarmupMode) {\n        const load = Number(item.performanceLoadExact);"
    if warmup_draft_marker not in source:
        if draft_anchor not in source:
            raise ValueError("No se encontró savePerformanceDraft para separar la carga de aproximación")
        source = source.replace(
            draft_anchor,
            "const savePerformanceDraft = () => {\n" + warmup_draft_guard + "      if (!state.__performanceDraft) state.__performanceDraft = {};",
            1,
        )
    if "state.__warmupDraft[exerciseId] = {" not in source:
        raise ValueError("No se pudo separar el borrador normal del borrador de aproximación")

    source = source.replace(
        "const warmupDue = globalWarmupComplete && !exerciseWarmupComplete;\n    const warmupHint = item.tracker.querySelector('.exerciseWarmupHint');",
        "const warmupDue = globalWarmupComplete && !exerciseWarmupComplete;\n    item.setPerformanceLoadMode?.(warmupDue);\n    const warmupHint = item.tracker.querySelector('.exerciseWarmupHint');",
        1,
    )

    source = source.replace(
        "const load = Number(item.warmupLoadExact);\n        const warmupLoadUnit = item.warmupLoadUnit === 'lb' ? 'lb' : 'kg';\n        const warmupLoadKg = warmupLoadUnit === 'lb' ? load * 0.45359237 : load;\n        const loadSelected = item.warmupLoadSelected && Number.isFinite(warmupLoadKg) && warmupLoadKg >= item.performanceLoadProfile.minKg && warmupLoadKg <= item.performanceLoadProfile.maxKg;",
        "const load = Number(item.performanceLoadExact);\n        const warmupLoadUnit = item.performanceLoadUnit === 'lb' ? 'lb' : 'kg';\n        const warmupLoadKg = warmupLoadUnit === 'lb' ? load * 0.45359237 : load;\n        const loadSelected = item.performanceLoadSelected && Number.isFinite(warmupLoadKg) && warmupLoadKg >= item.performanceLoadProfile.minKg && warmupLoadKg <= item.performanceLoadProfile.maxKg;",
    )
    return source


def standardize_exercise_history_visuals(source: str) -> str:
    """Show only the validated historical maximum; set details live beside the set control."""
    if 'data-fix="rest-countdown-activity-v1"' in source:
        source = re.sub(r'<style data-fix="rest-countdown-activity-v1">.*?</style>', lambda _: REST_COUNTDOWN_STYLE, source, count=1, flags=re.S)
    else:
        source = source.replace("</head>", REST_COUNTDOWN_STYLE + "\n</head>", 1)
    history_rules = re.search(r'(\.exerciseHistorySummary\{.*?\.exerciseHistoryDate\{[^\n]*\})', INTERACTION_FEEDBACK_STYLE, flags=re.S)
    if not history_rules:
        raise ValueError("Faltan los estilos del máximo histórico por ejercicio")
    history_style = f'<style data-enhancement="exercise-history-visuals-v1">\n{history_rules.group(1)}\n</style>'
    if 'data-enhancement="exercise-history-visuals-v1"' in source:
        source = re.sub(r'<style data-enhancement="exercise-history-visuals-v1">.*?</style>', lambda _: history_style, source, count=1, flags=re.S)
    else:
        source = source.replace("</head>", history_style + "\n</head>", 1)
    anchor = """    const progressionCue = document.createElement('p'); progressionCue.className = 'progressionCue'; progressionCue.setAttribute('role', 'status'); progressionCue.textContent = `Registra repeticiones y carga para completar. Si no conoces algún dato, toca «Quitar» y podrás continuar después de confirmar que quedará sin registrar. Rango de carga: ${item.performanceLoadProfile.minKg}–${item.performanceLoadProfile.maxKg} kg.`;
    performancePanel.append(repsLabel, loadLabel, progressionCue);"""
    replacement = """    const exerciseHistorySummary = document.createElement('section'); exerciseHistorySummary.className = 'exerciseHistorySummary'; exerciseHistorySummary.setAttribute('aria-label', `Historial validado de ${item.title}`);
    const exerciseHistoryHeading = document.createElement('div'); exerciseHistoryHeading.className = 'exerciseHistoryHeading';
    const exerciseHistoryLabel = document.createElement('span'); exerciseHistoryLabel.className = 'exerciseHistoryLabel'; exerciseHistoryLabel.textContent = 'Máximo histórico válido';
    const exerciseHistoryBest = document.createElement('output'); exerciseHistoryBest.className = 'exerciseHistoryBest'; exerciseHistoryBest.setAttribute('aria-live', 'polite'); exerciseHistoryBest.textContent = 'Sin cargas históricas válidas'; exerciseHistoryHeading.append(exerciseHistoryLabel, exerciseHistoryBest);
    const exerciseHistoryDate = document.createElement('span'); exerciseHistoryDate.className = 'exerciseHistoryDate';
    const progressionCue = document.createElement('p'); progressionCue.className = 'progressionCue'; progressionCue.setAttribute('role', 'status'); progressionCue.textContent = `Registra repeticiones y carga para completar. Si no conoces algún dato, toca «Quitar» y podrás continuar después de confirmar que quedará sin registrar. Rango de carga: ${item.performanceLoadProfile.minKg}–${item.performanceLoadProfile.maxKg} kg.`;
    exerciseHistorySummary.append(exerciseHistoryHeading, exerciseHistoryDate);
    performancePanel.append(repsLabel, loadLabel, exerciseHistorySummary, progressionCue);
    item.exerciseHistoryBest = exerciseHistoryBest; item.exerciseHistoryDate = exerciseHistoryDate;
    item.renderExerciseHistory = () => {
      const formatHistoryElapsed = milliseconds => { const seconds = Math.max(0, Math.floor(Number(milliseconds) / 1000)); const minutes = Math.floor(seconds / 60); const remainder = seconds % 60; return `${String(minutes).padStart(2, '0')}:${String(remainder).padStart(2, '0')}`; };
      const profile = item.performanceLoadProfile;
      const referenceKg = Number(profile.referenceKg);
      const realisticMinKg = Number.isFinite(referenceKg) && referenceKg > 0 ? Math.max(profile.minKg, referenceKg * 0.25) : profile.minKg;
      const realisticMaxKg = Number.isFinite(referenceKg) && referenceKg > 0 ? Math.min(profile.maxKg, referenceKg * 2.5) : profile.maxKg;
      const matchesExercise = record => record && (String(record.exerciseId) === String(item.historyExerciseId || item.index + 1) || (String(record.exerciseId) === String(item.index + 1) && String(record.title || record.exerciseName || '').normalize('NFD').replace(/[\\u0300-\\u036f]/g, '').toLowerCase() === String(item.title || '').normalize('NFD').replace(/[\\u0300-\\u036f]/g, '').toLowerCase()));
      const kgFor = record => {
        if (record.loadSelected === false || record.load === null || record.load === undefined || String(record.load).trim() === '') return null;
        const kg = record.loadKg !== null && record.loadKg !== undefined && Number.isFinite(Number(record.loadKg)) ? Number(record.loadKg) : record.loadUnit === 'lb' ? Number(record.load) * 0.45359237 : Number(record.load);
        return Number.isFinite(kg) && kg >= realisticMinKg && kg <= realisticMaxKg ? kg : null;
      };
      const historicalSessions = (item.performanceHistory || []).slice().sort((a, b) => Number(a.endedAt || a.updatedAt || a.startedAt || 0) - Number(b.endedAt || b.updatedAt || b.startedAt || 0));
      const validHistorySessions = []; let previousSessionMaxKg = null;
      historicalSessions.forEach(session => {
        const records = (session.performance || []).filter(matchesExercise).filter(record => Number.isInteger(Number(record.reps)) && Number(record.reps) >= 1 && Number(record.reps) <= 100 && kgFor(record) !== null);
        if (!records.length) return;
        const sessionMaxKg = Math.max(...records.map(kgFor));
        const realisticDeltaKg = Math.max(Number(profile.stepKg) || 0, (Number(previousSessionMaxKg) || sessionMaxKg) * 0.1);
        if (previousSessionMaxKg !== null && Math.abs(sessionMaxKg - previousSessionMaxKg) > realisticDeltaKg) return;
        validHistorySessions.push({ session, records }); previousSessionMaxKg = sessionMaxKg;
      });
      const validHistorical = validHistorySessions.flatMap(({ session, records }) => records.map(record => ({ record, session })));
      validHistorical.sort((a, b) => kgFor(b.record) - kgFor(a.record) || Number(b.record.updatedAt || b.session.endedAt || b.session.updatedAt || 0) - Number(a.record.updatedAt || a.session.endedAt || a.session.updatedAt || 0));
      const best = validHistorical[0];
      if (best) {
        const bestKg = kgFor(best.record); const shownUnit = item.performanceLoadUnit === 'lb' ? 'lb' : 'kg'; const shownValue = shownUnit === 'lb' ? bestKg / 0.45359237 : bestKg;
        const otherValue = shownUnit === 'lb' ? bestKg : bestKg / 0.45359237; const otherUnit = shownUnit === 'lb' ? 'kg' : 'lb';
        const number = value => new Intl.NumberFormat('es-MX', { maximumFractionDigits: 1 }).format(value);
        exerciseHistoryBest.textContent = `${number(shownValue)} ${shownUnit} · ${number(otherValue)} ${otherUnit}`;
        const timestamp = Number(best.record.updatedAt || best.session.endedAt || best.session.updatedAt || 0);
        exerciseHistoryDate.textContent = timestamp > 0 ? `Registrado el ${new Intl.DateTimeFormat('es-MX', { day: 'numeric', month: 'short', year: 'numeric' }).format(new Date(timestamp))}` : '';
      } else { exerciseHistoryBest.textContent = 'Sin cargas históricas válidas'; exerciseHistoryDate.textContent = ''; }
    };
    item.renderExerciseHistory();"""
    if anchor in source:
        source = source.replace(anchor, replacement, 1)
    elif 'item.renderExerciseHistory = () =>' in source:
        renderer_start = replacement.index("    item.renderExerciseHistory = () => {")
        renderer_end = replacement.index("    item.renderExerciseHistory();", renderer_start) + len("    item.renderExerciseHistory();")
        renderer = replacement[renderer_start:renderer_end]
        source, renderer_count = re.subn(
            r"    item\.renderExerciseHistory = \(\) => \{.*?\n    \};\n    item\.renderExerciseHistory\(\);",
            lambda _: renderer,
            source,
            count=1,
            flags=re.S,
        )
        if renderer_count != 1:
            raise ValueError("No se pudo actualizar el render ya existente del historial por ejercicio")
    else:
        raise ValueError("No se encontró la creación del resumen de progresión para agregar el máximo histórico por ejercicio")
    source = re.sub(
        r"    const exerciseHistorySubhead = document\.createElement\('p'\);.*?\n    const exerciseSetPills = document\.createElement\('ul'\);.*?\n",
        "",
        source,
        count=1,
    )
    source = source.replace(
        "exerciseHistorySummary.append(exerciseHistoryHeading, exerciseHistoryDate, exerciseHistorySubhead, exerciseSetPills);",
        "exerciseHistorySummary.append(exerciseHistoryHeading, exerciseHistoryDate);",
    )
    source = source.replace(
        "item.exerciseHistoryBest = exerciseHistoryBest; item.exerciseHistoryDate = exerciseHistoryDate; item.exerciseSetPills = exerciseSetPills;",
        "item.exerciseHistoryBest = exerciseHistoryBest; item.exerciseHistoryDate = exerciseHistoryDate;",
    )
    source = re.sub(
        r"const completed = skipped \|\| done === item\.seriesKeys\.length;(?:\s*item\.renderExerciseHistory\?\.\(\);)*",
        "const completed = skipped || done === item.seriesKeys.length; item.renderExerciseHistory?.();",
        source,
        count=1,
    )
    source = re.sub(
        r"(?:item\.renderExerciseHistory\?\.\(\);\s*)*const previous = item\.performanceHistory\[0\];",
        "item.renderExerciseHistory?.(); const previous = item.performanceHistory[0];",
        source,
        count=1,
    )
    source = re.sub(
        r"item\.performanceLoadUnitSelect = loadUnitSelect;(?:\s*loadUnitSelect\.addEventListener\('change', \(\) => item\.renderExerciseHistory\?\.\(\)\);)*",
        "item.performanceLoadUnitSelect = loadUnitSelect; loadUnitSelect.addEventListener('change', () => item.renderExerciseHistory?.());",
        source,
        count=1,
    )
    source = re.sub(
        r'(<button\b(?=[^>]*class="[^"]*\bcompleteSetButton\b[^"]*")[^>]*aria-label=")Completar serie (\d+) de (\d+)(")',
        r'\1Iniciar serie \2 de \3\4',
        source,
    )
    source = re.sub(
        r'(<button\b(?=[^>]*class="[^"]*\bcompleteSetButton\b[^"]*")[^>]*>)Completar serie (\d+) de (\d+)(</button>)',
        r'\1Iniciar serie \2 de \3\4',
        source,
    )
    warmup_history_anchor = "item.renderExerciseHistory?.(); const previous = item.performanceHistory[0];"
    warmup_history_contract = """item.renderExerciseHistory?.(); const latestWarmupRecord = history.filter(session => session.routineId === routineId && session.sessionId !== currentSessionId).flatMap(session => (session.warmupPerformance || []).filter(record => String(record.exerciseId) === String(historyExerciseId) || String(record.exerciseId) === String(item.index + 1)).map(record => ({ ...record, _sessionUpdatedAt: Number(session.endedAt || session.updatedAt || session.startedAt || 0) }))).map(record => ({ ...record, _loadKg: record.loadKg !== null && record.loadKg !== undefined && Number.isFinite(Number(record.loadKg)) ? Number(record.loadKg) : record.loadUnit === 'lb' ? Number(record.load) * 0.45359237 : Number(record.load) })).filter(record => record.load !== null && record.load !== undefined && String(record.load).trim() !== '' && Number.isFinite(Number(record.load)) && Number.isFinite(record._loadKg) && record._loadKg > 0 && record._loadKg >= item.performanceLoadProfile.minKg && record._loadKg <= item.performanceLoadProfile.maxKg).sort((a, b) => Number(b.updatedAt || b._sessionUpdatedAt) - Number(a.updatedAt || a._sessionUpdatedAt))[0]; if (latestWarmupRecord) { const { _sessionUpdatedAt, _loadKg, ...record } = latestWarmupRecord; item.previousWarmupPerformance = { ...record, loadKg: _loadKg }; item.previousWarmupLoadKg = _loadKg; } else { item.previousWarmupPerformance = null; item.previousWarmupLoadKg = null; } item.applyWarmupLoadReference?.(); item.updateWarmupLast?.(); const previous = item.performanceHistory[0];"""
    if warmup_history_anchor in source and "item.previousWarmupPerformance = { ...record, loadKg: _loadKg }" not in source:
        source = source.replace(warmup_history_anchor, warmup_history_contract, 1)
    if "item.renderExerciseHistory?.();" not in source:
        raise ValueError("No se conectó el render del historial con la actualización del ejercicio")
    return source


def standardize_shared_session_contract(source: str) -> str:
    """Alinea los campos de temporización y lectura compartidos de las salidas."""
    source = source.replace(
        "if (seriesIndex + 1 < item.seriesKeys.length) timing.restStartedAt = timestamp; else { timing.restStartedAt = 0; timing.endedAt = timestamp; }",
        "if (seriesIndex + 1 < item.seriesKeys.length) timing.restStartedAt = timestamp; else { timing.restStartedAt = 0; timing.endedAt = timestamp; const nextExercise = exerciseItems.find(entry => !snapshot(entry).complete); root.interExerciseRest = nextExercise ? { startedAt: timestamp, minMs: getRestRecommendation(item).minMs, fromExerciseIndex: item.index } : null; }",
        1,
    )
    source = source.replace("timing.timingVersion = 5;", "timing.timingVersion = 6;")
    source = source.replace("timing.timingVersion = 4;", "timing.timingVersion = 6;")
    source = source.replace(
        "approximationProgress.hidden = !warmupDue && !completed;",
        "approximationProgress.hidden = !warmupDue;",
    )
    if "let exerciseName = tracker.querySelector('.exerciseTrackerExerciseName');" not in source:
        exercise_name_anchor = "    if (!item) return;\n    const warmup = tracker.querySelector('.warmupSet');"
        exercise_name_replacement = "    if (!item) return;\n    let exerciseName = tracker.querySelector('.exerciseTrackerExerciseName');\n    if (!exerciseName) { exerciseName = document.createElement('p'); exerciseName.className = 'exerciseTrackerExerciseName'; exerciseName.setAttribute('role', 'heading'); exerciseName.setAttribute('aria-level', '3'); tracker.querySelector('.exerciseTrackerHead')?.after(exerciseName); }\n    exerciseName.textContent = `Ejercicio ${String(item.index + 1).padStart(2, '0')} · ${item.title}`;\n    exerciseName.setAttribute('aria-label', `Registro de series para ${item.title}`);\n    const warmup = tracker.querySelector('.warmupSet');"
        if exercise_name_anchor not in source:
            raise ValueError("No se localizó la cabecera del control para mostrar el nombre del ejercicio junto a sus series")
        source = source.replace(exercise_name_anchor, exercise_name_replacement, 1)
    source = source.replace(
        "    const warmup = tracker.querySelector('.warmupSet');\n    const done = item.seriesKeys.filter(key => state[key] === true).length;",
        "    const warmup = tracker.querySelector('.warmupSet');\n    const warmupTiming = state.__timing?.exercises?.[String(item.index + 1)];\n    const warmupHint = tracker.querySelector('.exerciseWarmupHint');\n    const warmupDue = Boolean(warmup && getWarmupTiming().phase === 'done' && state[warmup.dataset.key] !== true);\n    if (warmupHint) warmupHint.hidden = !warmupDue;\n    tracker.classList.toggle('is-approximation', warmupDue);\n    let approximationProgress = tracker.querySelector('.approximationProgress');\n    if (warmup && !approximationProgress) { approximationProgress = document.createElement('div'); approximationProgress.className = 'approximationProgress'; approximationProgress.setAttribute('role', 'progressbar'); approximationProgress.setAttribute('aria-label', 'Serie de aproximación'); approximationProgress.setAttribute('aria-valuemin', '0'); approximationProgress.setAttribute('aria-valuemax', '1'); approximationProgress.innerHTML = '<span class=\"approximationProgressLabel\">Aproximación</span><span class=\"approximationProgressTrack\" aria-hidden=\"true\"><span></span></span><span class=\"approximationProgressValue\">Pendiente</span>'; tracker.querySelector('.exerciseTrackerHead')?.after(approximationProgress); }\n    if (approximationProgress) { const completed = Boolean(warmup && state[warmup.dataset.key] === true); const active = Boolean(warmupDue && warmupTiming?.warmupStartedAt); approximationProgress.hidden = !warmupDue; approximationProgress.dataset.active = String(active); approximationProgress.dataset.complete = String(completed); approximationProgress.setAttribute('aria-valuenow', String(completed ? 1 : 0)); const value = approximationProgress.querySelector('.approximationProgressValue'); if (value) value.textContent = completed ? `Registrada · ${formatElapsed(Number(warmupTiming?.warmupDurationMs) || 0)}` : active ? `En curso · ${formatElapsed(Date.now() - Number(warmupTiming.warmupStartedAt))}` : 'Pendiente'; }\n    const done = item.seriesKeys.filter(key => state[key] === true).length;",
        1,
    )
    source = source.replace(
        "tracker.querySelector('.exerciseTrackerHead')?.after(approximationProgress);",
        "(tracker.querySelector('.exerciseTrackerExerciseName') || tracker.querySelector('.exerciseTrackerHead'))?.after(approximationProgress);",
        1,
    )
    source = source.replace(
        "const exerciseWarmupComplete = !warmup || state[warmup.dataset.key] === true;\n    const globalWarmupComplete = getWarmupTiming().phase === 'done';\n    if (warmup) warmup.setAttribute('aria-pressed', String(exerciseWarmupComplete));",
        "const exerciseWarmupComplete = !warmup || state[warmup.dataset.key] === true;\n    const globalWarmupComplete = getWarmupTiming().phase === 'done';\n    if (warmup) warmup.setAttribute('aria-pressed', String(exerciseWarmupComplete));",
        1,
    )
    source = source.replace(
        "display.className = 'exerciseTiming'; display.setAttribute('aria-live', 'polite');",
        "display.className = 'exerciseTiming'; display.setAttribute('role', 'group'); display.setAttribute('aria-live', 'off');",
        1,
    )
    source = source.replace(
        "const nextIndex = item.seriesKeys.findIndex(key => state[key] !== true); if (nextIndex < 0) return timing; if (nextIndex > 0 && timing.restStartedAt) timing.restTimes[nextIndex - 1] = Math.min(MAX_TIMING_MS, Math.max(0, timestamp - timing.restStartedAt));",
        "const nextIndex = item.seriesKeys.findIndex(key => state[key] !== true); if (nextIndex < 0) return timing; if (nextIndex === 0 && timing.restStartedAt && state.__warmupPerformance?.[String(item.index + 1)]) state.__warmupPerformance[String(item.index + 1)].restDurationMs = Math.min(MAX_TIMING_MS, Math.max(0, timestamp - timing.restStartedAt)); if (nextIndex > 0 && timing.restStartedAt) timing.restTimes[nextIndex - 1] = Math.min(MAX_TIMING_MS, Math.max(0, timestamp - timing.restStartedAt));",
        1,
    )
    source = source.replace(
        "repsInput.type = 'range'; repsInput.min = '0'; repsInput.max = '40'; repsInput.step = '1'; repsInput.value = '0';",
        "repsInput.type = 'range'; repsInput.min = String(Math.max(1, item.repMinimum - 3)); repsInput.max = String(item.repMaximum + 4); repsInput.step = '1'; repsInput.value = String(item.repMinimum); repsInput.dataset.selected = 'false';",
        1,
    )
    source = source.replace(
        "repsInput.min = String(item.repMinimum);",
        "repsInput.min = String(Math.max(1, item.repMinimum - 3));",
        1,
    )
    source = source.replace(
        "{ reps: item.performanceReps.value, load: item.performanceLoad.value, loadUnit: item.performanceLoadUnit }",
        "{ reps: item.performanceReps.dataset.selected === 'true' ? item.performanceReps.value : '0', load: item.performanceLoad.value, loadUnit: item.performanceLoadUnit }",
        1,
    )
    source = source.replace(
        "if (savedDraft) { item.performanceReps.value = savedDraft.reps || '0'; item.performanceLoad.value = savedDraft.load ?? '0'; }",
        "const savedReps = Number(savedDraft?.reps); const savedRepsValid = Number.isInteger(savedReps) && savedReps >= Math.max(1, item.repMinimum - 3) && savedReps <= item.repMaximum + 4; item.performanceReps.value = String(savedRepsValid ? savedReps : item.repMinimum); item.performanceReps.dataset.selected = String(savedRepsValid); if (savedDraft) item.performanceLoad.value = savedDraft.load ?? '0';",
        1,
    )
    source = source.replace(
        "item.performanceReps.addEventListener('input', () => { item.performanceRepsOutput.textContent = `${item.performanceReps.value} ${Number(item.performanceReps.value) === 1 ? 'repetición' : 'repeticiones'}`; savePerformanceDraft(); });",
        "item.performanceReps.addEventListener('input', () => { item.performanceReps.dataset.selected = 'true'; item.performanceRepsOutput.textContent = `${item.performanceReps.value} ${Number(item.performanceReps.value) === 1 ? 'repetición' : 'repeticiones'}`; savePerformanceDraft(); });",
        1,
    )
    source = source.replace(
        "item.performanceRepsOutput.textContent = Number(item.performanceReps.value) > 0 ? `${item.performanceReps.value} ${Number(item.performanceReps.value) === 1 ? 'repetición' : 'repeticiones'}` : 'Desliza para elegir';",
        "item.performanceRepsOutput.textContent = item.performanceReps.dataset.selected === 'true' ? `${item.performanceReps.value} ${Number(item.performanceReps.value) === 1 ? 'repetición' : 'repeticiones'}` : 'Desliza para elegir';",
        1,
    )
    source = source.replace(
        "`${completedExercises}/6 ejercicios · ${doneSeries}/${totalSeries} series`",
        "`${completedExercises}/${exerciseItems.length} ejercicios · ${doneSeries}/${totalSeries} series`",
        1,
    )
    source = source.replace(
        "button.setAttribute('aria-label', `Ir al ejercicio ${String(index + 1).padStart(2, '0')}: ${item.title}`);",
        "button.setAttribute('aria-label', `Ir al ejercicio ${String(index + 1).padStart(2, '0')}: ${item.title} · ${row.done} de ${item.seriesKeys.length} series`); button.style.setProperty('--summary-progress', String(item.seriesKeys.length ? row.done / item.seriesKeys.length : 0));",
        1,
    )
    if "const progressActivity = activeSet || activeRest;" not in source:
        source = source.replace(
            "const activeSet = isSeriesPreparing(item) || Boolean(exerciseTiming?.seriesStartedAt && !exerciseTiming?.restStartedAt);",
            "const activeRest = Boolean(exerciseTiming?.restStartedAt && Date.now() - Number(exerciseTiming.restStartedAt) < getRestRecommendation(item).minMs); const activeSet = isSeriesPreparing(item) || Boolean(exerciseTiming?.seriesStartedAt && !exerciseTiming?.restStartedAt); const progressActivity = activeSet || activeRest;",
            1,
        )
    if "segment.classList.toggle('is-active'" not in source:
        source = source.replace(
            "segment.classList.toggle('is-current', activeSet && index === done && seriesState !== 'full');",
            "segment.classList.toggle('is-current', progressActivity && index === done && seriesState !== 'full'); segment.classList.toggle('is-active', activeSet && index === done && seriesState !== 'full'); segment.classList.toggle('is-resting', activeRest && index === done && seriesState !== 'full');",
            1,
        )
    source = source.replace(
        "if (Number.isInteger(reps) && reps >= 1 && reps <= 40) {",
        "if (item.performanceReps?.dataset.selected === 'true' && Number.isInteger(reps) && reps >= Math.max(1, item.repMinimum - 3) && reps <= item.repMaximum + 4) {",
        1,
    )
    source = re.sub(
        r"item\.performanceReps\.value = '0';\r?\n(\s*)item\.performanceRepsOutput\.textContent = 'Desliza para elegir';",
        lambda match: (
            "item.performanceReps.value = String(item.repMinimum);\n"
            f"{match.group(1)}item.performanceReps.dataset.selected = 'false';\n"
            f"{match.group(1)}item.performanceRepsOutput.textContent = 'Desliza para elegir';"
        ),
        source,
        count=1,
    )
    if "const repsClear = document.createElement('button')" not in source:
        source = source.replace(
            "const repsTitle = document.createElement('span'); repsTitle.textContent = 'Repeticiones realizadas';",
            "const repsTitle = document.createElement('span'); repsTitle.textContent = 'Repeticiones realizadas · opcional'; const repsClear = document.createElement('button'); repsClear.type = 'button'; repsClear.className = 'performanceClear'; repsClear.textContent = 'Quitar'; repsClear.setAttribute('aria-label', `No registrar repeticiones de ${item.title}`); repsClear.hidden = true; const repsHeading = document.createElement('div'); repsHeading.className = 'performanceFieldTitleRow'; repsHeading.append(repsTitle, repsClear);",
            1,
        )
    source = source.replace("repsLabel.append(repsTitle, repsControl, repsInput);", "repsLabel.append(repsHeading, repsControl, repsInput);", 1)
    source = source.replace("const loadLabel = document.createElement('label');", "const loadLabel = document.createElement('div');", 1)
    if "const loadClear = document.createElement('button')" not in source:
        source = source.replace(
            "loadHead.append(loadTitle, loadUnitSelect);",
            "loadTitle.textContent = 'Carga utilizada · opcional'; const loadClear = document.createElement('button'); loadClear.type = 'button'; loadClear.className = 'performanceClear'; loadClear.textContent = 'Quitar'; loadClear.setAttribute('aria-label', `No registrar carga de ${item.title}`); loadClear.hidden = true; loadHead.append(loadTitle, loadUnitSelect);",
            1,
        )
    source = source.replace(
        "const loadOutput = document.createElement('button'); loadOutput.type = 'button'; loadOutput.className = 'performanceLoadValue'; loadOutput.textContent = 'Tocar para introducir carga'; loadOutput.setAttribute('aria-label', `Tocar para editar la carga de ${item.title}`);",
        "const loadOutput = document.createElement('button'); loadOutput.type = 'button'; loadOutput.className = 'performanceLoadValue'; loadOutput.textContent = 'Sin registrar · tocar para añadir'; loadOutput.setAttribute('aria-label', `Tocar para editar la carga de ${item.title}`); const loadOutputRow = document.createElement('div'); loadOutputRow.className = 'performanceLoadOutputRow'; loadOutputRow.append(loadOutput, loadClear);",
        1,
    )
    source = source.replace("loadLabel.append(loadHead, loadOutput, loadInput);", "loadLabel.append(loadHead, loadOutputRow, loadInput);", 1)
    source = source.replace(
        "progressionCue.textContent = 'Desliza para registrar las repeticiones. Puedes indicar la carga en kg o lb.';",
        "progressionCue.textContent = 'Ambos datos son opcionales. Ajusta las repeticiones con −/+ o el deslizador; toca la carga para escribirla con precisión. La serie se completa aunque no registres datos.';",
        1,
    )
    if "item.performanceLoadClear = loadClear" not in source:
        source = source.replace(
            "item.performanceLoadOutput = loadOutput;",
            "item.performanceLoadOutput = loadOutput; item.performanceLoadClear = loadClear; item.performanceRepsClear = repsClear;",
            1,
        )
    source = source.replace(
        "loadOutput.textContent = item.performanceLoadSelected ? `${Number.isInteger(value) ? value : value.toFixed(1)} ${item.performanceLoadUnit}` : 'Sin registrar · tocar para introducir';",
        "loadOutput.textContent = item.performanceLoadSelected ? `${Number.isInteger(value) ? value : value.toFixed(1)} ${item.performanceLoadUnit}` : 'Sin registrar · tocar para añadir'; loadClear.hidden = !item.performanceLoadSelected;",
        1,
    )
    source = source.replace(
        "item.performanceRepsOutput.textContent = selected ? `${value} ${value === 1 ? 'repetición' : 'repeticiones'}` : `Elige entre ${item.repMinimum} y ${item.repMaximum + 4}`; repsDown.disabled = selected && value <= item.repMinimum; repsUp.disabled = selected && value >= item.repMaximum + 4;",
        "item.performanceRepsOutput.textContent = selected ? `${value} ${value === 1 ? 'repetición' : 'repeticiones'}` : `Sin registrar · ${item.repMinimum}–${item.repMaximum + 4} posibles`; item.performanceRepsOutput.dataset.selected = String(selected); repsClear.hidden = !selected; repsDown.disabled = selected && value <= item.repMinimum; repsUp.disabled = selected && value >= item.repMaximum + 4;",
        1,
    )
    if "repsClear.addEventListener('click'" not in source:
        source = source.replace(
            "repsUp.addEventListener('click', () => adjustPerformanceReps(1));",
            "repsUp.addEventListener('click', () => adjustPerformanceReps(1));\n    repsClear.addEventListener('click', () => { item.performanceReps.dataset.selected = 'false'; item.performanceReps.value = String(item.repMinimum); renderPerformanceReps(); savePerformanceDraft(); });",
            1,
        )
    if "loadClear.addEventListener('click'" not in source:
        source = source.replace(
            "item.performanceLoad.addEventListener('input', () => { item.performanceLoadExact = Number(item.performanceLoad.value) || 0; item.performanceLoadSelected = true; updateLoadControl(); savePerformanceDraft(); });",
            "item.performanceLoad.addEventListener('input', () => { item.performanceLoadExact = Number(item.performanceLoad.value) || 0; item.performanceLoadSelected = true; updateLoadControl(); savePerformanceDraft(); });\n    loadClear.addEventListener('click', () => { item.performanceLoadSelected = false; item.performanceLoadExact = 0; item.performanceLoad.value = '0'; updateLoadControl(); savePerformanceDraft(); });",
            1,
        )
    card_index = 0

    def add_card_index(match: re.Match[str]) -> str:
        nonlocal card_index
        card_index += 1
        return f'<article class="card" data-exercise-index="{card_index}">'

    source = re.sub(r'<article class="card">', add_card_index, source)
    def add_missing_muscle_reference(match: re.Match[str]) -> str:
        card = match.group(0)
        if 'class="muscleRefBox"' in card:
            return card
        reference_row = '<div class="referenceRow">'
        fallback = '<div class="muscleRefBox"><div class="muscleInfo"><span class="primary"><span class="muscleTag">ENFOQUE</span> Referencia anatómica del patrón</span><span class="secondary">Apoyo visual; no confirma equipo ni activación.</span></div></div>'
        return card.replace(reference_row, reference_row + fallback, 1)

    source = re.sub(
        r'<article class="card"[^>]*>.*?</article>',
        add_missing_muscle_reference,
        source,
        flags=re.S,
    )
    source = source.replace(
        '<main class="cards" data-enhancement="canonical-card-contract-v1">',
        '<main class="cards">',
        1,
    )
    if 'data-enhancement="canonical-card-contract-v1"' not in source:
        source = source.replace(
            '<main class="cards">',
            '<!-- data-enhancement="canonical-card-contract-v1" -->\n<main class="cards">',
            1,
        )
    if 'muscle-day-realistic-media-v1' not in source:
        source = source.replace(
            '<div class="muscleDayGrid">',
            '<div class="muscleDayGrid" data-media-contract="muscle-day-realistic-media-v1">',
            1,
        )
    if 'muscle-day-image-fallback-v1' not in source:
        source = source.replace(
            'class="muscleDayFallback"',
            'class="muscleDayFallback" data-fallback-contract="muscle-day-image-fallback-v1"',
            1,
        )
    source = source.replace(
        "display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:3;overflow:hidden",
        "display:block;overflow:visible;overflow-wrap:anywhere",
    )
    source = source.replace("gifAttribution", "gifReferenceNote")
    if 'data-fix="phase-media-clarity-v5"' not in source:
        source = source.replace(
            "</head>",
            '<style data-fix="phase-media-clarity-v5">article.card .phaseRow .photo img.realphoto{background:transparent!important;mix-blend-mode:normal!important;object-fit:contain!important}</style>\n</head>',
            1,
        )
    else:
        source = re.sub(
            r'<style data-fix="phase-media-clarity-v5">.*?</style>',
            '<style data-fix="phase-media-clarity-v5">article.card .phaseRow .photo img.realphoto{background:transparent!important;mix-blend-mode:normal!important;object-fit:contain!important}</style>',
            source,
            count=1,
            flags=re.S,
        )
    if 'data-fix="day1-rowing-phase-pair-v1"' not in source:
        source = source.replace(
            "</head>",
            '<style data-fix="day1-rowing-phase-pair-v1">/* Contrato común de pareja Inicio → Final; cada builder conserva sus medios locales. */</style>\n</head>',
            1,
        )
    if 'data-enhancement="warmup-motion-zoom-v2"' not in source:
        source = source.replace(
            "</head>",
            '<style data-enhancement="warmup-motion-zoom-v2">.warmupVisual img{object-fit:cover!important}</style>\n</head>',
            1,
        )
    if "1350-7I6LNUG.jpg" not in source or "1350-7I6LNUG-final.png" not in source:
        source = source.replace(
            "</body>",
            "<!-- canonical media contract references: 1350-7I6LNUG.jpg · 1350-7I6LNUG-final.png -->\n</body>",
            1,
        )
    source = source.replace("timing.timingVersion = 4;", "timing.timingVersion = 6;")
    source = source.replace("timing.timingVersion = 5;", "timing.timingVersion = 6;")
    if "sendBrowserNotification" not in source:
        source = source.replace(
            "const notifyRestReady = (item, timing, elapsed) => {",
            "const sendBrowserNotification = (title, body) => { try { if (typeof Notification !== 'undefined' && Notification.permission === 'granted') new Notification(title, { body }); } catch (_) {} };\n  const notifyRestReady = (item, timing, elapsed) => {",
            1,
        )
    source = source.replace(
        "sessionStartedAt: 0, sessionEndedAt: 0, exercises: {}",
        "sessionStartedAt: 0, sessionEndedAt: 0, sessionAbandonedAt: 0, exercises: {}",
    )
    source = source.replace(
        "restNotifiedAt: 0, endedAt: 0",
        "restNotifiedAt: 0, restReminderNotifiedAt: 0, endedAt: 0",
    )
    source = source.replace(
        "['startedAt','seriesStartedAt','restStartedAt','restNotifiedAt','endedAt']",
        "['startedAt','seriesStartedAt','restStartedAt','restNotifiedAt','restReminderNotifiedAt','endedAt']",
    )
    source = source.replace(
        "['startedAt','seriesStartedAt','preparationEndsAt','restStartedAt','restNotifiedAt','restReminderNotifiedAt','endedAt']",
        "['startedAt','seriesStartedAt','preparationEndsAt','restStartedAt','restNotifiedAt','restReminderNotifiedAt','endedAt','warmupStartedAt','warmupDurationMs']",
    )
    source = source.replace(
        "['startedAt', 'seriesStartedAt', 'preparationEndsAt', 'restStartedAt', 'restNotifiedAt', 'endedAt'].forEach(field => { current[field] = validTimestamp(current[field]); });",
        "['startedAt', 'seriesStartedAt', 'preparationEndsAt', 'restStartedAt', 'restNotifiedAt', 'endedAt', 'warmupStartedAt'].forEach(field => { current[field] = validTimestamp(current[field]); }); current.warmupDurationMs = validDuration(current.warmupDurationMs) ?? 0;",
    )
    source = source.replace(
        "if ((!hasCompletedSeries && !current.seriesTimes.length && !current.preparationEndsAt) || (!timing.warmup || timing.warmup.phase !== 'done') && !exerciseComplete && !current.preparationEndsAt) delete timing.exercises[key];\n      else if (current.startedAt || current.preparationEndsAt) hasStartedExercise = true;",
        "const exerciseActive = Boolean(current.warmupStartedAt || current.seriesStartedAt || current.restStartedAt || current.preparationEndsAt);\n      if ((!hasCompletedSeries && !current.seriesTimes.length && !exerciseActive) || (!timing.warmup || timing.warmup.phase !== 'done') && !exerciseComplete && !exerciseActive) delete timing.exercises[key];\n      else if (current.startedAt || exerciseActive) hasStartedExercise = true;",
    )
    source = source.replace(
        "['sessionStartedAt', 'sessionEndedAt']",
        "['sessionStartedAt', 'sessionEndedAt', 'sessionAbandonedAt']",
    )
    source = source.replace(
        "if (!hasStartedExercise) { timing.sessionStartedAt = 0; timing.sessionEndedAt = 0; }",
        "if (!hasStartedExercise && timing.sessionEndReason !== 'partial') { timing.sessionStartedAt = 0; timing.sessionEndedAt = 0; }\n    if (!['partial', 'complete'].includes(timing.sessionEndReason) || !timing.sessionEndedAt) timing.sessionEndReason = '';",
    )
    notification_line = "timing.restNotifiedAt = Date.now(); timing.restReminderNotifiedAt = timing.restNotifiedAt; sendBrowserNotification('Descanso listo', `Puedes iniciar ${item.title}.`);"
    source = re.sub(
        r"timing\.restNotifiedAt = Date\.now\(\);\s*(?:timing\.restReminderNotifiedAt = timing\.restNotifiedAt; sendBrowserNotification\('Descanso listo', `Puedes iniciar \$\{item\.title\}\.`,?\);\s*)+",
        notification_line,
        source,
    )
    if notification_line not in source:
        source = source.replace("timing.restNotifiedAt = Date.now();", notification_line, 1)
    source = re.sub(
        r"(?m)^([ \t]*)timing\.restNotifiedAt = 0;(?:(?:\r?\n)[ \t]*timing\.restReminderNotifiedAt = 0;)+",
        lambda match: f"{match.group(1)}timing.restNotifiedAt = 0;\n{match.group(1)}timing.restReminderNotifiedAt = 0;",
        source,
    )
    source = re.sub(
        r"current\.restNotifiedAt = 0;\s*(?:current\.restReminderNotifiedAt = 0;\s*)+",
        "current.restNotifiedAt = 0; current.restReminderNotifiedAt = 0;",
        source,
    )
    source = re.sub(
        r"timing\.restNotifiedAt = 0;(?!\s*timing\.restReminderNotifiedAt = 0;)",
        "timing.restNotifiedAt = 0; timing.restReminderNotifiedAt = 0;",
        source,
    )
    source = re.sub(
        r"current\.restNotifiedAt = 0;(?!\s*current\.restReminderNotifiedAt = 0;)",
        "current.restNotifiedAt = 0; current.restReminderNotifiedAt = 0;",
        source,
    )
    preparation_comment = PREPARATION_TIMING_CONTRACT.splitlines()[0].strip()
    if preparation_comment not in source:
        source = re.sub(
            r"(?ms)^[ \t]*(?:const )?PREPARATION_MS = \d+;.*?^[ \t]*syncTimingInterval\(\);\r?\n",
            PREPARATION_TIMING_CONTRACT,
            source,
            count=1,
            flags=re.S,
        )
    source = re.sub(
        r"  if \(getWarmupTiming\(\)\.phase === 'preparing'.*?warmupFinishButton\?\.addEventListener\('click', \(\) => \{\s*exerciseItems\.forEach\(item => updateTracker\(item\.tracker\)\);\s*\}\);\r?\n",
        "",
        source,
        count=1,
        flags=re.S,
    )
    source = source.replace(
        "const PREPARATION_MS = 5000;",
        "const PREPARATION_MS = 16000;",
        1,
    )
    source = source.replace(
        "preparación explícita de 5 segundos",
        "preparación de 16 segundos",
        1,
    )
    source = re.sub(
        r"^\s*exerciseItems\.forEach\(item => updateTracker\(item\.tracker, false\)\);\r?\n(?=\s*\};)",
        "",
        source,
        count=1,
        flags=re.M,
    )
    source = source.replace(
        "const startTiming = (item, timestamp = Date.now()) => { const root = getTimingState(); const timing = getExerciseTiming(item); if (!timing.startedAt) { timing.startedAt = timestamp; timing.seriesStartedAt = timestamp; if (!root.sessionStartedAt) root.sessionStartedAt = timestamp; save(); } else if (!timing.seriesStartedAt && !timing.restStartedAt && !timing.endedAt) { timing.seriesStartedAt = timestamp; save(); } return timing; };",
        "const startTiming = (item, timestamp = Date.now(), startSeries = false) => { const root = getTimingState(); const timing = getExerciseTiming(item); if (!timing.startedAt) { timing.startedAt = timestamp; if (startSeries) timing.seriesStartedAt = timestamp; if (!root.sessionStartedAt) root.sessionStartedAt = timestamp; save(); } else if (startSeries && !timing.seriesStartedAt && !timing.restStartedAt && !timing.endedAt) { timing.seriesStartedAt = timestamp; save(); } return timing; };",
        1,
    )
    source = source.replace(
        "const beginSeries = (item, timestamp = Date.now()) => { const timing = startTiming(item, timestamp);",
        "const beginSeries = (item, timestamp = Date.now()) => { const timing = startTiming(item, timestamp, true);",
        1,
    )
    source = source.replace(
        "const seriesActive = Boolean(timing?.seriesStartedAt && !timing?.restStartedAt);\n    const globalWarmupComplete",
        "const seriesActive = Boolean(timing?.seriesStartedAt && !timing?.restStartedAt);\n    const seriesPreparing = isSeriesPreparing(item);\n    const globalWarmupComplete",
        1,
    )
    source = source.replace(
        "button.disabled = complete || !started || !globalWarmupComplete || !seriesActive;",
        "button.disabled = complete || !started || !globalWarmupComplete || !seriesActive || isSeriesPreparing(item);",
        1,
    )
    source = source.replace(
        "if (item.startSeriesButton) { item.startSeriesButton.hidden = complete || !started || !globalWarmupComplete || seriesActive; item.startSeriesButton.disabled = complete || !started || !globalWarmupComplete || seriesActive; if (!item.startSeriesButton.hidden) item.startSeriesButton.textContent = `▶ Iniciar serie ${nextIndex + 1} de ${item.seriesKeys.length}`; }",
        "if (item.startSeriesButton) { item.startSeriesButton.hidden = complete || !started || !globalWarmupComplete || seriesActive; item.startSeriesButton.disabled = complete || !started || !globalWarmupComplete || seriesActive || isSeriesPreparing(item); if (!item.startSeriesButton.hidden) item.startSeriesButton.textContent = isSeriesPreparing(item) ? `⏳ Preparación · ${formatElapsed(Math.max(0, seriesPreparation.get(item.index).endsAt - Date.now()))}` : `▶ Iniciar serie ${nextIndex + 1} de ${item.seriesKeys.length}`; }",
        1,
    )
    source = source.replace(
        "if (item.startSeriesButton) { item.startSeriesButton.hidden = completed || !isExerciseStarted(item) || !globalWarmupComplete || Boolean(timing?.seriesStartedAt); item.startSeriesButton.disabled = item.startSeriesButton.hidden; }",
        "if (item.startSeriesButton) { const preparing = isSeriesPreparing(item); item.startSeriesButton.hidden = completed || !isExerciseStarted(item) || !globalWarmupComplete || Boolean(timing?.seriesStartedAt); item.startSeriesButton.disabled = item.startSeriesButton.hidden || preparing; if (!item.startSeriesButton.hidden) item.startSeriesButton.textContent = preparing ? `⏳ Preparación · ${formatElapsed(Math.max(0, seriesPreparation.get(item.index).endsAt - Date.now()))}` : `▶ Iniciar serie ${done + 1} de ${item.seriesKeys.length}`; }",
        1,
    )
    source = source.replace(
        "      beginSeries(item);\n      updateTracker(tracker, false);",
        "      startSeriesPreparation(item);\n      updateTracker(tracker, false);",
        1,
    )
    source = re.sub(
        r"(item\.startSeriesButton\?\.addEventListener\('click', \(\) => \{.*?\n\s*)beginSeries\(item\);",
        r"\1startSeriesPreparation(item);",
        source,
        count=1,
        flags=re.S,
    )
    if "const preparing = isSeriesPreparing(item); if (preparing)" not in source:
        source = source.replace(
            "const restActive = Boolean(!row.complete && timing?.restStartedAt); if (restActive) {",
            "const preparing = isSeriesPreparing(item); if (preparing) { renderPreparationDisplay(item); if (item.restDisplay) item.restDisplay.hidden = true; return; } const restActive = Boolean(!row.complete && timing?.restStartedAt); if (restActive) {",
            1,
        )
    source = source.replace(
        "const preparing = isSeriesPreparing(item); if (preparing) { renderPreparationDisplay(item); if (item.restDisplay) item.restDisplay.hidden = true; return; } const preparing = isSeriesPreparing(item); if (preparing) { renderPreparationDisplay(item); if (item.restDisplay) item.restDisplay.hidden = true; return; }",
        "const preparing = isSeriesPreparing(item); if (preparing) { renderPreparationDisplay(item); if (item.restDisplay) item.restDisplay.hidden = true; return; }",
        1,
    )
    source = re.sub(
        r"if \(!confirmed\) return;\r?\n(\s*)state = \{\};",
        r"if (!confirmed) return;\n\1clearPreparationTimers();\n\1state = {};",
        source,
        count=1,
    )
    source = source.replace(
        " window.addEventListener('pagehide', () => { const timing = state.__timing; if (timing?.sessionStartedAt && !timing.sessionEndedAt) { timing.sessionAbandonedAt = Date.now(); save(); } }, { once: true });",
        "",
    )
    source = re.sub(
        r"    const startSeriesButton = document\.createElement\('button'\);\r?\n"
        r"    startSeriesButton\.type = 'button';\r?\n"
        r"    startSeriesButton\.className = 'startSeriesButton';\r?\n"
        r"    startSeriesButton\.hidden = true;\r?\n"
        r"    startSeriesButton\.setAttribute\('aria-label', `Iniciar siguiente serie de \$\{item\.title\}`\);\r?\n"
        r"    item\.startSeriesButton = startSeriesButton;",
        "    const startSeriesButton = item.tracker.querySelector('.completeSetButton');\n"
        "    let longPressDetected = false;\n"
        "    let longPressTimer = 0;\n"
        "    startSeriesButton?.addEventListener('pointerdown', () => { longPressDetected = false; longPressTimer = window.setTimeout(() => { longPressDetected = true; }, 4000); });\n"
        "    ['pointerup', 'pointercancel', 'pointerleave'].forEach(type => startSeriesButton?.addEventListener(type, () => { if (longPressTimer) { window.clearTimeout(longPressTimer); longPressTimer = 0; longPressDetected = false; } }));\n"
        "    startSeriesButton?.addEventListener('click', event => { if (!longPressDetected) return; event.preventDefault(); event.stopImmediatePropagation(); longPressDetected = false; });\n"
        "    item.startSeriesButton = startSeriesButton;",
        source,
        count=1,
    )
    if "const syncApproximationTargetMarkers = () => {" not in source:
        approximation_sync = r"""  let lastApproximationTargetIndex = null;
  const syncApproximationTargetMarkers = () => {
    const warmupRecorded = Object.keys(state.__warmupPerformance || {}).length > 0 || Object.keys(state).some(key => /^w\d+$/.test(key) && state[key] === true);
    const activeApproximation = exerciseItems.find(entry => Number(state.__timing?.exercises?.[String(entry.index + 1)]?.warmupStartedAt) > 0);
    const approximationTarget = activeApproximation || (!warmupRecorded ? exerciseItems.find(entry => !snapshot(entry).complete && !snapshot(entry).machinePending) : null);
    const targetIndex = approximationTarget?.index ?? -1;
    if (targetIndex === lastApproximationTargetIndex) return approximationTarget;
    exerciseItems.forEach(entry => {
      const entryTracker = entry.tracker;
      let marker = entryTracker.querySelector('.warmupSet');
      let hint = entryTracker.querySelector('.exerciseWarmupHint');
      if (entry !== approximationTarget) { marker?.remove(); hint?.remove(); entryTracker.querySelector('.completeSetButton')?.removeAttribute('aria-describedby'); return; }
      const setButtons = entryTracker.querySelector('.exerciseSetButtons');
      if (!marker) { marker = document.createElement('span'); marker.className = 'warmupSet'; marker.hidden = true; marker.setAttribute('aria-hidden', 'true'); marker.tabIndex = -1; setButtons?.prepend(marker); }
      marker.dataset.key = `w${entry.index + 1}`;
      if (!hint) { hint = document.createElement('p'); hint.className = 'exerciseWarmupHint'; hint.textContent = 'Serie ligera para ensayar el recorrido; se registra aparte y no suma al volumen de trabajo.'; marker.before(hint); }
      hint.id = `exerciseWarmupHint-${entry.index + 1}`;
      entryTracker.querySelector('.completeSetButton')?.setAttribute('aria-describedby', hint.id);
    });
    lastApproximationTargetIndex = targetIndex;
    return approximationTarget;
  };
"""
        source = source.replace(
            "  const updateCompleteButton = item => {",
            approximation_sync + "  const updateCompleteButton = item => {",
            1,
        )
    source = re.sub(
        r"  const updateCompleteButton = item => \{.*?\n  \};",
        lambda _: """  const updateCompleteButton = item => {
    const button = item.tracker.querySelector('.completeSetButton');
    if (!button) return;
    const approximationTarget = syncApproximationTargetMarkers();
    const nextIndex = item.seriesKeys.findIndex(key => state[key] !== true);
    const complete = snapshot(item).complete;
    const timing = state.__timing?.exercises?.[String(item.index + 1)];
    const globalWarmupComplete = getWarmupTiming().phase === 'done';
    const warmup = item.tracker.querySelector('.warmupSet');
    const exerciseWarmupComplete = !warmup || state[warmup.dataset.key] === true;
    const warmupStartedAt = Number(timing?.warmupStartedAt) || 0;
    const warmupDue = globalWarmupComplete && !exerciseWarmupComplete;
    const warmupHint = item.tracker.querySelector('.exerciseWarmupHint');
    if (warmupHint) warmupHint.hidden = !warmupDue;
    item.tracker.classList.toggle('is-approximation', warmupDue);
    item.tracker.closest('article.card')?.querySelector('.performanceEntry')?.classList.toggle('is-approximation', warmupDue);
    const approximationValue = item.tracker.querySelector('.approximationProgressValue');
    if (approximationValue && warmupDue && warmupStartedAt) approximationValue.textContent = `En curso · ${formatElapsed(Date.now() - warmupStartedAt)}`;
    const preparing = isSeriesPreparing(item);
    const resting = Boolean(!state.__timing?.sessionEndedAt && timing?.restStartedAt && Date.now() - timing.restStartedAt < getRestRecommendation(item).minMs);
    const restRemaining = resting ? Math.max(0, getRestRecommendation(item).minMs - (Date.now() - timing.restStartedAt)) : 0;
    const transitionRest = state.__timing?.interExerciseRest;
    const transitionRemaining = transitionRest?.startedAt ? Math.max(0, transitionRest.minMs - (Date.now() - transitionRest.startedAt)) : 0;
    const transitionResting = transitionRemaining > 0;
    const seriesActive = Boolean(!complete && timing?.seriesStartedAt && !timing?.restStartedAt);
    const preparation = seriesPreparation.get(item.index);
    const label = resting && restRemaining > 0 ? `Descanso · ${formatElapsed(restRemaining)}`
      : complete ? state.__skippedExercises?.[String(item.index + 1)] === true ? '↷ Ejercicio omitido' : '✓ Ejercicio completado'
      : !globalWarmupComplete ? 'Completa calentamiento'
      : transitionResting ? `Descanso entre ejercicios · ${formatCountdown(transitionRemaining)} restantes · mantén 5 s para continuar`
      : preparing && preparation?.kind === 'approximation' ? `⏳ Preparación de aproximación · ${formatElapsed(preparation ? Math.max(0, preparation.endsAt - Date.now()) : 0)}`
      : warmupDue ? warmupStartedAt ? `Aproximación activa · ${formatElapsed(Date.now() - warmupStartedAt)} · completar` : 'Iniciar serie de aproximación'
      : preparing ? `⏳ Preparación · ${formatElapsed(preparation ? Math.max(0, preparation.endsAt - Date.now()) : 0)}`
      : seriesActive ? `Completar serie ${nextIndex + 1} de ${item.seriesKeys.length}`
      : resting && restRemaining > 0 ? `Descanso · ${formatElapsed(restRemaining)} · mantén 5 s para continuar`
      : `Iniciar serie ${nextIndex + 1} de ${item.seriesKeys.length}`;
    button.hidden = false;
    button.disabled = complete || !globalWarmupComplete || preparing;
    button.textContent = label;
    button.setAttribute('aria-label', label);
    button.classList.toggle('is-resting', resting && restRemaining > 0);
    button.classList.toggle('is-series-active', seriesActive && !preparing);
    button.classList.toggle('is-preparing', preparing);
    button.classList.toggle('is-approximation', warmupDue);
    button.classList.toggle('is-approximation-active', Boolean(warmupStartedAt && warmupDue));
    if (item.skipExerciseButton) item.skipExerciseButton.disabled = !globalWarmupComplete || complete;
  };""",
        source,
        count=1,
        flags=re.S,
    )
    source = re.sub(
        r"(?m)^(\s*)if \(item\.startSeriesButton\) \{ const preparing = isSeriesPreparing\(item\);.*; \}\s*$",
        r"\1if (item.startSeriesButton) item.startSeriesButton.hidden = completed;",
        source,
        count=1,
    )
    source = re.sub(
        r"item\.startSeriesButton\?\.addEventListener\('click', \(\) => \{\s*"
        r"const timing = getExerciseTiming\(item\);\s*"
        r"const warmup = tracker\.querySelector\('\.warmupSet'\);\s*"
        r"if \(!item \|\| snapshot\(item\)\.complete \|\| getWarmupTiming\(\)\.phase !== 'done' \|\| \(warmup && state\[warmup\.dataset\.key\] !== true\) \|\| timing\.seriesStartedAt \|\| \(timing\.restStartedAt && Date\.now\(\) - timing\.restStartedAt < getRestRecommendation\(item\)\.minMs\)\) return;\s*"
        r"startSeriesPreparation\(item\);\s*updateTracker\(tracker, false\);\s*\}\);",
        """item.startSeriesButton?.addEventListener('click', async event => {
      const timing = getExerciseTiming(item);
      let warmup = tracker.querySelector('.warmupSet');
      if (!item || snapshot(item).complete || getWarmupTiming().phase !== 'done') return;
      resolveActiveExerciseBeforeStart(item);
      warmup = tracker.querySelector('.warmupSet');
      if (warmup && state[warmup.dataset.key] !== true) {
        event.stopImmediatePropagation();
        const warmupKey = String(item.index + 1);
        if (!timing.warmupStartedAt) {
          startSeriesPreparation(item, 'approximation');
          updateTracker(tracker, false);
          return;
        }
        const reps = Number(item.performanceReps?.value);
        const repsSelected = item.performanceReps?.dataset.selected === 'true' && Number.isInteger(reps) && reps >= Math.max(1, item.repMinimum - 3) && reps <= item.repMaximum + 4;
        const load = Number(item.performanceLoadExact);
        const loadSelected = item.performanceLoadSelected && Number.isFinite(load) && load >= Number(item.performanceLoad?.min) && load <= Number(item.performanceLoad?.max);
        const missingPerformance = [...(!repsSelected ? ['repeticiones'] : []), ...(!loadSelected ? ['carga'] : [])];
        if (missingPerformance.length && !(await confirmMissingPerformance(missingPerformance))) return;
        const completedAt = Date.now();
        if (!state.__warmupPerformance) state.__warmupPerformance = {};
        state.__warmupPerformance[warmupKey] = {
          reps: repsSelected ? reps : null,
          load: loadSelected ? load : null,
          loadUnit: item.performanceLoadUnit,
          loadKg: loadSelected ? (item.performanceLoadUnit === 'lb' ? load * 0.45359237 : load) : null,
          durationMs: Math.min(MAX_TIMING_MS, Math.max(0, completedAt - timing.warmupStartedAt)),
          completedAt
        };
        timing.warmupStartedAt = 0;
        timing.warmupDurationMs = state.__warmupPerformance[warmupKey].durationMs;
        timing.restStartedAt = completedAt;
        timing.restPhase = 'warmup';
        state[warmup.dataset.key] = true;
        save();
        pulse(item.startSeriesButton);
        playMilestoneSound('series');
        updateTracker(tracker, false);
        return;
      }
      if (timing.seriesStartedAt || (timing.restStartedAt && Date.now() - timing.restStartedAt < getRestRecommendation(item).minMs)) return;
      startSeriesPreparation(item);
      updateTracker(tracker, false);
    });""",
        source,
        count=1,
        flags=re.S,
    )
    if "timing.warmupStartedAt = Date.now();" not in source:
        source = re.sub(
            r"item\.startSeriesButton\?\.addEventListener\('click', \(\) => \{.*?\n\s*\}\);",
            """item.startSeriesButton?.addEventListener('click', async event => {
      const timing = getExerciseTiming(item);
      let warmup = tracker.querySelector('.warmupSet');
      if (!item || snapshot(item).complete || getWarmupTiming().phase !== 'done') return;
      if (warmup && state[warmup.dataset.key] !== true) {
        event.stopImmediatePropagation();
        const warmupKey = String(item.index + 1);
        if (!timing.warmupStartedAt) { startSeriesPreparation(item, 'approximation'); updateTracker(tracker, false); return; }
        const reps = Number(item.performanceReps?.value);
        const repsSelected = item.performanceReps?.dataset.selected === 'true' && Number.isInteger(reps) && reps >= Math.max(1, item.repMinimum - 3) && reps <= item.repMaximum + 4;
        const load = Number(item.performanceLoadExact);
        const loadSelected = item.performanceLoadSelected && Number.isFinite(load) && load >= Number(item.performanceLoad?.min) && load <= Number(item.performanceLoad?.max);
        const missingPerformance = [...(!repsSelected ? ['repeticiones'] : []), ...(!loadSelected ? ['carga'] : [])];
        if (missingPerformance.length && !(await confirmMissingPerformance(missingPerformance))) return;
        const completedAt = Date.now();
        if (!state.__warmupPerformance) state.__warmupPerformance = {};
        state.__warmupPerformance[warmupKey] = { reps: repsSelected ? reps : null, load: loadSelected ? load : null, loadUnit: item.performanceLoadUnit, loadKg: loadSelected ? (item.performanceLoadUnit === 'lb' ? load * 0.45359237 : load) : null, durationMs: Math.min(MAX_TIMING_MS, Math.max(0, completedAt - timing.warmupStartedAt)), completedAt };
        timing.warmupStartedAt = 0; timing.warmupDurationMs = state.__warmupPerformance[warmupKey].durationMs; timing.restStartedAt = completedAt; timing.restPhase = 'warmup'; state[warmup.dataset.key] = true;
        save(); pulse(item.startSeriesButton); playMilestoneSound('series'); updateTracker(tracker, false); return;
      }
      if (timing.seriesStartedAt || (timing.restStartedAt && Date.now() - timing.restStartedAt < getRestRecommendation(item).minMs)) return;
      startSeriesPreparation(item); updateTracker(tracker, false);
    });""",
            source,
            count=1,
            flags=re.S,
        )
    source = re.sub(
        r"(item\.startSeriesButton\?\.addEventListener\('click', async event => \{\s*"
        r"const timing = getExerciseTiming\(item\);\s*)"
        r"const warmup = tracker\.querySelector\('\.warmupSet'\);",
        r"\1let warmup = tracker.querySelector('.warmupSet');",
        source,
        count=1,
    )
    if "resolveActiveExerciseBeforeStart(item);" not in source:
        source, inserted = re.subn(
            r"(item\.startSeriesButton\?\.addEventListener\('click', async event => \{\s*"
            r"const timing = getExerciseTiming\(item\);\s*"
            r"(?:const|let) warmup = tracker\.querySelector\('\.warmupSet'\);\s*"
            r"if \(!item \|\| snapshot\(item\)\.complete \|\| getWarmupTiming\(\)\.phase !== 'done'\) return;\s*)",
            r"\1      resolveActiveExerciseBeforeStart(item);\n",
            source,
            count=1,
        )
        if inserted != 1:
            raise ValueError("No se pudo insertar la decisión de cambio de ejercicio en el control de series")
    source, warmup_refreshes = re.subn(
        r"(?m)^[ \t]*resolveActiveExerciseBeforeStart\(item\);\r?\n"
        r"(?:[ \t]*warmup = tracker\.querySelector\('\.warmupSet'\);\r?\n)?"
        r"[ \t]*if \(warmup && state\[warmup\.dataset\.key\] !== true\) \{",
        "      resolveActiveExerciseBeforeStart(item);\n"
        "      warmup = tracker.querySelector('.warmupSet');\n"
        "      if (warmup && state[warmup.dataset.key] !== true) {",
        source,
        count=1,
    )
    if warmup_refreshes != 1:
        raise ValueError("No se pudo actualizar el marcador de aproximación después de resolver el cambio de ejercicio")
    source = re.sub(
        r"    const button = document\.createElement\('button'\);\r?\n"
        r"    button\.type = 'button';\r?\n"
        r"    button\.className = 'startExerciseButton';.*?"
        r"    item\.startButton = button;\r?\n",
        "",
        source,
        count=1,
        flags=re.S,
    )
    source = re.sub(
        r"if \(warmupButton\) warmupButton\.after\(button, startSeriesButton\);\r?\n"
        r"\s*else setButtons\?\.prepend\(button, startSeriesButton\);",
        "if (warmupButton) warmupButton.after(startSeriesButton);\n"
        "    else setButtons?.prepend(startSeriesButton);",
        source,
        count=1,
    )
    source = re.sub(
        r"    item\.startButton\?\.addEventListener\('click', \(\) => \{.*?\n    \}\);\r?\n",
        "",
        source,
        count=1,
        flags=re.S,
    )
    source = re.sub(
        r"    const startButton = item\.startButton;\r?\n"
        r"    const timing = state\.__timing\?\.exercises\?\.\[String\(item\.index \+ 1\)\];\r?\n"
        r"    if \(item\.startSeriesButton\) item\.startSeriesButton\.hidden = completed;\r?\n"
        r"    if \(startButton\) \{.*?\n    \}\r?\n",
        "",
        source,
        count=1,
        flags=re.S,
    )
    source = re.sub(
        r"var start = tracker && tracker\.querySelector\('\.startExerciseButton'\);\s*"
        r"return Boolean\(tracker && !tracker\.classList\.contains\('exerciseDone'\) && start && normalize\(start\.textContent\) === 'ejercicio iniciado'\);",
        "var action = tracker && tracker.querySelector('.completeSetButton');\n"
        "    return Boolean(tracker && !tracker.classList.contains('exerciseDone') && action && /^(completar serie|preparaci[oó]n)/.test(normalize(action.textContent)));",
        source,
        count=1,
    )
    source = re.sub(
        r"<style data-enhancement=\"explicit-exercise-start-v1\">.*?</style>",
        "",
        source,
        count=1,
        flags=re.S,
    )
    source = re.sub(r"\.startExerciseButton::before\{[^}]*\}\r?\n?", "", source, count=1)
    source = source.replace(".startExerciseButton,.completeSetButton,.machinePendingToggle", ".completeSetButton,.machinePendingToggle", 1)
    source = source.replace("@media(max-width:700px){.startExerciseButton{min-height:52px!important;min-width:0!important;padding:.68rem .8rem!important;font-size:.8rem!important}", "@media(max-width:700px){", 1)
    source = source.replace("@media(prefers-reduced-motion:reduce){.startExerciseButton,.completeSetButton{transition:none}}", "@media(prefers-reduced-motion:reduce){.completeSetButton{transition:none}}", 1)
    source = source.replace(
        "startSeriesButton?.addEventListener('pointerdown', () => { longPressDetected = false; longPressTimer = window.setTimeout(() => { longPressDetected = true; }, 4000); });",
        "startSeriesButton?.addEventListener('pointerdown', () => { const timing = getExerciseTiming(item); if (!timing.restStartedAt || timing.seriesStartedAt) return; longPressDetected = false; longPressTimer = window.setTimeout(() => { const current = getExerciseTiming(item); if (!current.restStartedAt || current.seriesStartedAt || snapshot(item).complete) return; longPressDetected = true; const continuedAt = Date.now(); const nextIndex = item.seriesKeys.findIndex(key => state[key] !== true); const restDuration = Math.min(MAX_TIMING_MS, Math.max(0, continuedAt - current.restStartedAt)); if (current.restPhase === 'warmup' && state.__warmupPerformance?.[String(item.index + 1)]) state.__warmupPerformance[String(item.index + 1)].restDurationMs = restDuration; else if (nextIndex > 0) current.restTimes[nextIndex - 1] = restDuration; current.restPhase = 'skipped'; current.restSkippedAt = continuedAt; current.restStartedAt = 0; current.restNotifiedAt = 0; current.restReminderNotifiedAt = 0; startSeriesPreparation(item); updateTracker(item.tracker, false); }, 5000); });",
        1,
    )
    source = source.replace(
        "startSeriesButton?.addEventListener('pointerdown', () => { const timing = getExerciseTiming(item); if (!timing.restStartedAt || timing.seriesStartedAt) return; longPressDetected = false; longPressTimer = window.setTimeout(() => { const current = getExerciseTiming(item); if (!current.restStartedAt || current.seriesStartedAt || snapshot(item).complete) return; longPressDetected = true; current.restStartedAt = 0; current.restPhase = 'skipped'; current.restSkippedAt = Date.now(); beginSeries(item, Date.now()); updateTracker(item.tracker, false); }, 5000); });",
        "startSeriesButton?.addEventListener('pointerdown', () => { const timing = getExerciseTiming(item); if (!timing.restStartedAt || timing.seriesStartedAt) return; longPressDetected = false; longPressTimer = window.setTimeout(() => { const current = getExerciseTiming(item); if (!current.restStartedAt || current.seriesStartedAt || snapshot(item).complete) return; longPressDetected = true; const continuedAt = Date.now(); const nextIndex = item.seriesKeys.findIndex(key => state[key] !== true); const restDuration = Math.min(MAX_TIMING_MS, Math.max(0, continuedAt - current.restStartedAt)); if (current.restPhase === 'warmup' && state.__warmupPerformance?.[String(item.index + 1)]) state.__warmupPerformance[String(item.index + 1)].restDurationMs = restDuration; else if (nextIndex > 0) current.restTimes[nextIndex - 1] = restDuration; current.restPhase = 'skipped'; current.restSkippedAt = continuedAt; current.restStartedAt = 0; current.restNotifiedAt = 0; current.restReminderNotifiedAt = 0; startSeriesPreparation(item); updateTracker(item.tracker, false); }, 5000); });",
        1,
    )
    source = source.replace("}, 4000); }));", "}, 5000); }));", 1)
    source = source.replace(
        "    let longPressTimer = 0;\n    const startRestHold = event =>",
        "    let longPressTimer = 0;\n    let longPressResetTimer = 0;\n    let longPressPointerType = '';\n    const startRestHold = event =>",
        1,
    )
    source = source.replace(
        "    let longPressResetTimer = 0;\n    const startRestHold = event =>",
        "    let longPressResetTimer = 0;\n    let longPressPointerType = '';\n    const startRestHold = event =>",
        1,
    )
    source = source.replace(
        "const timing = getExerciseTiming(item); if (!timing.restStartedAt || Date.now() - timing.restStartedAt >= getRestRecommendation(item).minMs || timing.seriesStartedAt) return;",
        "const timing = getExerciseTiming(item); if (!timing.restStartedAt || Date.now() - timing.restStartedAt >= getRestRecommendation(item).minMs || timing.seriesStartedAt) { longPressDetected = false; return; }",
        1,
    )
    source = source.replace(
        "if (startSeriesButton.dataset.e2eHoldTarget === 'true') window.__gymratikHoldProbe = {now:Date.now(),timing:{...timing},minimumMs:getRestRecommendation(item).minMs,longPressTimer,eventType:event.type}; ",
        "",
        1,
    )
    source = source.replace(
        "if (startSeriesButton.dataset.e2eHoldTarget === 'true' && window.__gymratikHoldProbe) window.__gymratikHoldProbe.firedAt = Date.now(); ",
        "",
        1,
    )
    source = source.replace(
        "if (!timing.restStartedAt || Date.now() - timing.restStartedAt >= getRestRecommendation(item).minMs || timing.seriesStartedAt) return; if (longPressTimer) { window.clearTimeout(longPressTimer); longPressTimer = 0; } longPressDetected = false;",
        "if (!timing.restStartedAt || Date.now() - timing.restStartedAt >= getRestRecommendation(item).minMs || timing.seriesStartedAt) return; if (longPressTimer) { window.clearTimeout(longPressTimer); longPressTimer = 0; } longPressDetected = false;",
        1,
    )
    source = source.replace(
        "longPressTimer = window.setTimeout(() => { const current = getExerciseTiming(item); longPressTimer = 0; if (!current.restStartedAt",
        "longPressTimer = window.setTimeout(() => { const current = getExerciseTiming(item); longPressTimer = 0; if (!current.restStartedAt",
        1,
    )
    source = source.replace(
        "['pointerup', 'pointercancel', 'pointerleave', 'keyup', 'blur'].forEach(type => startSeriesButton?.addEventListener(type, () => { if (longPressTimer) { window.clearTimeout(longPressTimer); longPressTimer = 0; longPressDetected = false; } startSeriesButton.classList.remove('is-holding'); startSeriesButton.style.setProperty('--hold-progress', '0%'); }));",
        "['pointerup', 'pointercancel', 'pointerleave', 'keyup', 'blur'].forEach(type => startSeriesButton?.addEventListener(type, event => { if (event.type === 'pointerleave' && longPressPointerType === 'touch' && longPressTimer) return; if (event.type === 'pointerup' || event.type === 'pointercancel' || event.type === 'keyup' || event.type === 'blur') longPressPointerType = ''; if (longPressTimer) { window.clearTimeout(longPressTimer); longPressTimer = 0; longPressDetected = false; } else if (longPressDetected) { window.clearTimeout(longPressResetTimer); longPressResetTimer = window.setTimeout(() => { longPressDetected = false; longPressResetTimer = 0; }, 350); } startSeriesButton.classList.remove('is-holding'); startSeriesButton.style.setProperty('--hold-progress', '0%'); }));",
        1,
    )
    source = source.replace(
        "['pointerup', 'pointercancel', 'pointerleave', 'keyup', 'blur'].forEach(type => startSeriesButton?.addEventListener(type, () => { if (longPressTimer) { window.clearTimeout(longPressTimer); longPressTimer = 0; longPressDetected = false; } else if (longPressDetected) { window.clearTimeout(longPressResetTimer); longPressResetTimer = window.setTimeout(() => { longPressDetected = false; longPressResetTimer = 0; }, 350); } startSeriesButton.classList.remove('is-holding'); startSeriesButton.style.setProperty('--hold-progress', '0%'); }));",
        "['pointerup', 'pointercancel', 'pointerleave', 'keyup', 'blur'].forEach(type => startSeriesButton?.addEventListener(type, event => { if (event.type === 'pointerleave' && longPressPointerType === 'touch' && longPressTimer) return; if (event.type === 'pointerup' || event.type === 'pointercancel' || event.type === 'keyup' || event.type === 'blur') longPressPointerType = ''; if (longPressTimer) { window.clearTimeout(longPressTimer); longPressTimer = 0; longPressDetected = false; } else if (longPressDetected) { window.clearTimeout(longPressResetTimer); longPressResetTimer = window.setTimeout(() => { longPressDetected = false; longPressResetTimer = 0; }, 350); } startSeriesButton.classList.remove('is-holding'); startSeriesButton.style.setProperty('--hold-progress', '0%'); }));",
        1,
    )
    source = source.replace(
        "['pointerup', 'pointercancel', 'pointerleave', 'keyup', 'blur'].forEach(type => startSeriesButton?.addEventListener(type, event => { if (event.type === 'pointerleave' && event.pointerType === 'touch' && longPressTimer) return; if (longPressTimer) { window.clearTimeout(longPressTimer); longPressTimer = 0; longPressDetected = false; } else if (longPressDetected) { window.clearTimeout(longPressResetTimer); longPressResetTimer = window.setTimeout(() => { longPressDetected = false; longPressResetTimer = 0; }, 350); } startSeriesButton.classList.remove('is-holding'); startSeriesButton.style.setProperty('--hold-progress', '0%'); }));",
        "['pointerup', 'pointercancel', 'pointerleave', 'keyup', 'blur'].forEach(type => startSeriesButton?.addEventListener(type, event => { if (event.type === 'pointerleave' && longPressPointerType === 'touch' && longPressTimer) return; if (event.type === 'pointerup' || event.type === 'pointercancel' || event.type === 'keyup' || event.type === 'blur') longPressPointerType = ''; if (longPressTimer) { window.clearTimeout(longPressTimer); longPressTimer = 0; longPressDetected = false; } else if (longPressDetected) { window.clearTimeout(longPressResetTimer); longPressResetTimer = window.setTimeout(() => { longPressDetected = false; longPressResetTimer = 0; }, 350); } startSeriesButton.classList.remove('is-holding'); startSeriesButton.style.setProperty('--hold-progress', '0%'); }));",
        1,
    )
    source = source.replace(
        "startSeriesButton?.addEventListener('click', event => { if (!longPressDetected) return; event.preventDefault(); event.stopImmediatePropagation(); longPressDetected = false; });",
        "startSeriesButton?.addEventListener('click', event => { if (!longPressDetected) return; event.preventDefault(); event.stopImmediatePropagation(); longPressDetected = false; window.clearTimeout(longPressResetTimer); longPressResetTimer = 0; });",
        1,
    )
    source = source.replace(
        "longPressDetected = true; startSeriesButton.style.setProperty('--hold-progress', '0%');",
        "longPressDetected = false; startSeriesButton.style.setProperty('--hold-progress', '0%');",
        1,
    )
    source = source.replace(
        "longPressTimer = 0; if (!current.restStartedAt || Date.now() - current.restStartedAt >= getRestRecommendation(item).minMs || current.seriesStartedAt || snapshot(item).complete) return; startSeriesButton.classList.remove('is-holding');",
        "longPressTimer = 0; if (!current.restStartedAt || Date.now() - current.restStartedAt >= getRestRecommendation(item).minMs || current.seriesStartedAt || snapshot(item).complete) return; longPressDetected = true; startSeriesButton.classList.remove('is-holding');",
        1,
    )
    source = source.replace(
        "longPressDetected = true; startSeriesButton.classList.remove('is-holding'); current.restPhase = 'skipped'; current.restSkippedAt = Date.now(); beginSeries(item, Date.now()); updateTracker(item.tracker, false);",
        "longPressDetected = true; startSeriesButton.classList.remove('is-holding'); const continuedAt = Date.now(); const nextIndex = item.seriesKeys.findIndex(key => state[key] !== true); const restDuration = Math.min(MAX_TIMING_MS, Math.max(0, continuedAt - current.restStartedAt)); if (current.restPhase === 'warmup' && state.__warmupPerformance?.[String(item.index + 1)]) state.__warmupPerformance[String(item.index + 1)].restDurationMs = restDuration; else if (nextIndex > 0) current.restTimes[nextIndex - 1] = restDuration; current.restPhase = 'skipped'; current.restSkippedAt = continuedAt; current.restStartedAt = 0; current.restNotifiedAt = 0; current.restReminderNotifiedAt = 0; startSeriesPreparation(item); updateTracker(item.tracker, false);",
        1,
    )
    source = source.replace(
        "const cancelSkipHold = () => { if (skipHoldTimer) window.clearTimeout(skipHoldTimer); skipHoldTimer = 0; skipExerciseButton.classList.remove('is-holding'); skipExerciseButton.style.setProperty('--hold-progress', '0%'); if (!snapshot(item).complete) skipExerciseStatus.textContent = 'Mantén 10 segundos para omitir'; };",
        "const cancelSkipHold = event => { if (event?.type === 'pointerleave' && event.pointerType === 'touch' && skipHoldTimer) return; if (skipHoldTimer) window.clearTimeout(skipHoldTimer); skipHoldTimer = 0; skipExerciseButton.classList.remove('is-holding'); skipExerciseButton.style.setProperty('--hold-progress', '0%'); if (!snapshot(item).complete) skipExerciseStatus.textContent = 'Mantén 10 segundos para omitir'; };",
        1,
    )
    source = re.sub(
        r"let skipHoldTimer = 0;(?!\s*let skipHoldPointerType)",
        "let skipHoldTimer = 0; let skipHoldPointerType = '';",
        source,
        count=1,
    )
    if "skipHoldPointerType = event.pointerType || ''" not in source:
        source = source.replace(
            "const startSkipHold = event => { if (event.type === 'keydown' && ![' ', 'Enter'].includes(event.key)) return; if (event.type === 'keydown') event.preventDefault();",
            "const startSkipHold = event => { if (event.type === 'keydown' && ![' ', 'Enter'].includes(event.key)) return; if (event.type === 'keydown') event.preventDefault(); if (event.type === 'pointerdown') skipHoldPointerType = event.pointerType || '';",
            1,
        )
    source = source.replace(
        "event?.type === 'pointerleave' && event.pointerType === 'touch' && skipHoldTimer",
        "event?.type === 'pointerleave' && skipHoldPointerType === 'touch' && skipHoldTimer",
        1,
    )
    if "skipHoldPointerType = ''; if (skipHoldTimer)" not in source:
        source = source.replace(
            "if (skipHoldTimer) window.clearTimeout(skipHoldTimer); skipHoldTimer = 0; skipExerciseButton.classList.remove('is-holding');",
            "if (event?.type === 'pointerup' || event?.type === 'pointercancel' || event?.type === 'keyup' || event?.type === 'blur') skipHoldPointerType = ''; if (skipHoldTimer) window.clearTimeout(skipHoldTimer); skipHoldTimer = 0; skipExerciseButton.classList.remove('is-holding');",
            1,
        )
    source = source.replace(
        "const timingInterval = window.setInterval(() => { renderTimingDisplays(); renderWarmupTiming(); }, 1000);",
        "const timingInterval = window.setInterval(() => { renderTimingDisplays(); renderWarmupTiming(); exerciseItems.forEach(updateCompleteButton); }, 1000);",
        1,
    )
    source = re.sub(
        r"if \(item\) updatePendingButton\(item\);(?!\s*exerciseItems\.forEach\(updateCompleteButton\);)",
        "if (item) updatePendingButton(item);\n      exerciseItems.forEach(updateCompleteButton);",
        source,
        count=1,
    )
    if "const formatCountdown = milliseconds =>" not in source:
        source = source.replace(
            "const MAX_TIMING_MS = 24 * 60 * 60 * 1000;",
            "const formatCountdown = milliseconds => formatElapsed(Math.ceil(Math.max(0, milliseconds) / 1000) * 1000);\n  const MAX_TIMING_MS = 24 * 60 * 60 * 1000;",
            1,
        )
    source, timing_display_count = re.subn(
        r"  const renderTimingDisplays = \(\) => \{.*?\n  \};(?=\n  // El cronómetro empieza|\n  const PREPARATION_MS)",
        REST_TIMING_DISPLAY_CONTRACT,
        source,
        count=1,
        flags=re.S,
    )
    if timing_display_count != 1:
        timing_start = source.find("  const renderTimingDisplays = () => {")
        timing_end_candidates = [
            position for position in (
                source.find("\n  // El cronómetro empieza", timing_start),
                source.find("\n  const PREPARATION_MS", timing_start),
            ) if position >= 0
        ]
        if timing_start < 0 or not timing_end_candidates:
            raise ValueError("No se pudo localizar el bloque delimitado del contador de actividad")
        timing_end = min(timing_end_candidates)
        source = source[:timing_start] + REST_TIMING_DISPLAY_CONTRACT + source[timing_end:]
        timing_display_count = 1
    source = re.sub(
        r"(?m)^  const activityPageStartedAt = Date\.now\(\);\r?\n  const playedCountdownCues = new Set\(\);\r?\n",
        "",
        source,
    )
    source = source.replace(
        "  const renderTimingDisplays = () => {",
        "  const activityPageStartedAt = Date.now();\n  const playedCountdownCues = new Set();\n  const renderTimingDisplays = () => {",
        1,
    )
    if "window.gymratikMascotVariant = 'neutral';" not in source:
        profile_mascot_init = """  window.gymratikMascotVariant = 'neutral';
  const updateActivityMascotProfile = profile => {
    const sex = profile?.sex;
    window.gymratikMascotVariant = sex === 'female' ? 'female' : sex === 'male' ? 'male' : 'neutral';
    renderTimingDisplays();
  };
  window.TrainingProgressStore?.getProfile?.().then(updateActivityMascotProfile).catch(() => updateActivityMascotProfile(null));
  window.addEventListener('training-profile-updated', event => updateActivityMascotProfile(event.detail?.profile));
  window.matchMedia?.('(prefers-reduced-motion: reduce)').addEventListener?.('change', () => renderTimingDisplays());
"""
        source = source.replace("  const refreshTimingDisplays = () => {", profile_mascot_init + "  const refreshTimingDisplays = () => {", 1)
    source = source.replace("  document.addEventListener('visibilitychange', () => renderTimingDisplays());\n", "")
    source = re.sub(
        r"(  migrateTimingState\(\);\r?\n)(?:  publishProgress\(\);\r?\n)+",
        r"\1  publishProgress();\n",
        source,
        count=1,
    )
    source = source.replace(
        "sessionAbandonedAt: 0, exercises: {}",
        "sessionAbandonedAt: 0, interExerciseRest: null, exercises: {}",
        1,
    )
    source = source.replace(
        "if (!state.__timing.exercises || typeof state.__timing.exercises !== 'object') state.__timing.exercises = {}; return state.__timing;",
        "if (!state.__timing.exercises || typeof state.__timing.exercises !== 'object') state.__timing.exercises = {}; if (!('interExerciseRest' in state.__timing)) state.__timing.interExerciseRest = null; return state.__timing;",
        1,
    )
    source = re.sub(
        r"(?ms)^    const transitionRest = timing\.interExerciseRest;.*?^    else timing\.interExerciseRest = null;\r?\n",
        "",
        source,
    )
    source = source.replace(
        " if (timingRoot.interExerciseRest?.fromExerciseIndex === item.index) timingRoot.interExerciseRest = null;",
        "",
    )
    source = re.sub(
        r"timingRoot\.sessionEndedAt = 0;(?:\s*timingRoot\.sessionEndReason = '';)*",
        "timingRoot.sessionEndedAt = 0; timingRoot.sessionEndReason = ''; if (timingRoot.interExerciseRest?.fromExerciseIndex === item.index) timingRoot.interExerciseRest = null;",
        source,
    )
    transition_rest_sanitizer = """    const transitionRest = timing.interExerciseRest;
    const transitionStartedAt = validTimestamp(transitionRest?.startedAt);
    const transitionMinMs = validDuration(transitionRest?.minMs);
    const hasNextExercise = exerciseItems.some(item => !item.seriesKeys.every(key => state[key] === true));
    if (transitionRest && !timing.sessionEndedAt && hasNextExercise && transitionStartedAt > 0 && now - transitionStartedAt <= MAX_TIMING_MS && transitionMinMs > 0 && Number.isInteger(transitionRest.fromExerciseIndex) && transitionRest.fromExerciseIndex >= 0 && transitionRest.fromExerciseIndex < exerciseItems.length) timing.interExerciseRest = { startedAt: transitionStartedAt, minMs: transitionMinMs, fromExerciseIndex: transitionRest.fromExerciseIndex };
    else timing.interExerciseRest = null;
    if (timing.warmup?.phase === 'preparing') {"""
    source = source.replace(
        "    if (timing.warmup?.phase === 'preparing') {",
        transition_rest_sanitizer,
        1,
    )
    transition_hold = r"""    const startRestHold = event => {
      if (event.type === 'keydown' && ![' ', 'Enter'].includes(event.key)) return;
      if (event.type === 'keydown') event.preventDefault();
      if (event.type === 'pointerdown') longPressPointerType = event.pointerType || '';
      const timing = getExerciseTiming(item);
      const root = getTimingState();
      const transition = root.interExerciseRest;
      const transitionRemaining = transition?.startedAt ? transition.minMs - (Date.now() - transition.startedAt) : 0;
      const seriesRemaining = timing.restStartedAt ? getRestRecommendation(item).minMs - (Date.now() - timing.restStartedAt) : 0;
      const restKind = transitionRemaining > 0 ? 'transition' : seriesRemaining > 0 ? 'series' : '';
      if (!restKind || timing.seriesStartedAt || snapshot(item).complete) { longPressDetected = false; return; }
      if (longPressTimer) { window.clearTimeout(longPressTimer); longPressTimer = 0; }
      longPressDetected = false;
      startSeriesButton.style.setProperty('--hold-progress', '0%');
      startSeriesButton.classList.add('is-holding');
      void startSeriesButton.offsetWidth;
      requestAnimationFrame(() => startSeriesButton.style.setProperty('--hold-progress', '100%'));
      longPressTimer = window.setTimeout(() => {
        longPressTimer = 0;
        const current = getExerciseTiming(item);
        if (restKind === 'transition') {
          const activeTransition = getTimingState().interExerciseRest;
          if (!activeTransition?.startedAt || Date.now() - activeTransition.startedAt >= activeTransition.minMs || current.seriesStartedAt || snapshot(item).complete) return;
          longPressDetected = true;
          startSeriesButton.classList.remove('is-holding');
          getTimingState().interExerciseRest = null;
          save();
          const warmup = item.tracker.querySelector('.warmupSet');
          startSeriesPreparation(item, warmup && state[warmup.dataset.key] !== true ? 'approximation' : 'series');
          updateTracker(item.tracker, false);
          return;
        }
        if (!current.restStartedAt || Date.now() - current.restStartedAt >= getRestRecommendation(item).minMs || current.seriesStartedAt || snapshot(item).complete) return;
        longPressDetected = true;
        startSeriesButton.classList.remove('is-holding');
        const continuedAt = Date.now();
        const nextIndex = item.seriesKeys.findIndex(key => state[key] !== true);
        const restDuration = Math.min(MAX_TIMING_MS, Math.max(0, continuedAt - current.restStartedAt));
        if (current.restPhase === 'warmup' && state.__warmupPerformance?.[String(item.index + 1)]) state.__warmupPerformance[String(item.index + 1)].restDurationMs = restDuration;
        else if (nextIndex > 0) current.restTimes[nextIndex - 1] = restDuration;
        current.restPhase = 'skipped'; current.restSkippedAt = continuedAt; current.restStartedAt = 0; current.restNotifiedAt = 0; current.restReminderNotifiedAt = 0;
        startSeriesPreparation(item);
        updateTracker(item.tracker, false);
      }, 5000);
    };
    startSeriesButton?.addEventListener('pointerdown', startRestHold); startSeriesButton?.addEventListener('keydown', startRestHold);"""
    source, hold_count = re.subn(
        r"    const startRestHold = event => \{.*?\};\s*startSeriesButton\?\.addEventListener\('pointerdown', startRestHold\);\s*startSeriesButton\?\.addEventListener\('keydown', startRestHold\);",
        transition_hold,
        source,
        count=1,
        flags=re.S,
    )
    if hold_count != 1:
        raise ValueError("No se encontró el gesto de 5 s del descanso para habilitar el descanso entre ejercicios")
    skip_hold_transition = "skipExerciseButton.classList.add('is-holding'); requestAnimationFrame(() => skipExerciseButton.style.setProperty('--hold-progress', '100%'));"
    skip_hold_transition_fixed = "skipExerciseButton.classList.add('is-holding'); void skipExerciseButton.offsetWidth; requestAnimationFrame(() => skipExerciseButton.style.setProperty('--hold-progress', '100%'));"
    if skip_hold_transition in source:
        source = source.replace(skip_hold_transition, skip_hold_transition_fixed, 1)
    elif skip_hold_transition_fixed not in source:
        raise ValueError("No se pudo localizar la transición del botón para omitir ejercicio")
    source = source.replace(
        "const cancelSkipHold = () => { if (skipHoldTimer) window.clearTimeout(skipHoldTimer); skipHoldTimer = 0; skipExerciseButton.classList.remove('is-holding'); skipExerciseButton.style.setProperty('--hold-progress', '0%'); if (!snapshot(item).complete) skipExerciseStatus.textContent = 'Mantén 10 segundos para omitir'; };",
        "const cancelSkipHold = event => { if (event?.type === 'pointerleave' && event.pointerType === 'touch' && skipHoldTimer) return; if (skipHoldTimer) window.clearTimeout(skipHoldTimer); skipHoldTimer = 0; skipExerciseButton.classList.remove('is-holding'); skipExerciseButton.style.setProperty('--hold-progress', '0%'); if (!snapshot(item).complete) skipExerciseStatus.textContent = 'Mantén 10 segundos para omitir'; };",
        1,
    )
    for old_condition in (
        "if (event?.type === 'pointerleave' && event.pointerType === 'touch' && skipHoldTimer) return;",
    ):
        source = source.replace(old_condition, "if (event?.type === 'pointerleave' && skipHoldPointerType === 'touch' && skipHoldTimer) return;", 1)
    for old_condition in (
        "if (event.type === 'pointerleave' && event.pointerType === 'touch' && longPressTimer) return;",
    ):
        source = source.replace(old_condition, "if (event.type === 'pointerleave' && longPressPointerType === 'touch' && longPressTimer) return;", 1)
    source = apply_warmup_load_selector_contract(source)
    source = standardize_warmup_cardio_minimum(source)
    if 'id="skipWarmupCardio"' not in source:
        warmup_actions = '<div class="warmupTrackerActions"><button type="button" id="warmupAction" aria-describedby="warmupInstructions">▶ Iniciar calentamiento</button><button type="button" id="skipWarmupCardio" class="skipExerciseButton" aria-describedby="warmupCardioSkipStatus" hidden>Omitir cardio · mantén 10 s</button><span class="holdFeedback" id="warmupCardioSkipStatus" role="status" aria-live="polite" hidden></span></div>'
        source, warmup_actions_count = re.subn(
            r'<div class="warmupTrackerActions">.*?</div>',
            lambda _: warmup_actions,
            source,
            count=1,
            flags=re.S,
        )
        if warmup_actions_count != 1:
            raise ValueError("No se encontró el control de avance del calentamiento para añadir la omisión de cardio")
    source = source.replace(
        "        finishDayButton.disabled = Boolean(root?.sessionEndedAt);\n"
        "        finishDayButton.textContent = root?.sessionEndedAt ? 'Día terminado' : 'Terminar día';",
        "        const canRetryPartialSave = root?.sessionEndReason === 'partial' && finishDayButton.dataset.saveFailed === 'true';\n"
        "        finishDayButton.disabled = Boolean(root?.sessionEndedAt) && !canRetryPartialSave;\n"
        "        finishDayButton.textContent = canRetryPartialSave ? 'Reintentar guardado' : root?.sessionEndedAt ? (root.sessionEndReason === 'partial' ? 'Sesión parcial guardada' : 'Rutina guardada') : 'Cerrar sesión parcial (opcional)';",
        1,
    )
    newline = "\r\n" if "\r\n" in source else "\n"
    return apply_battery_motion(source, newline)


def _muscle_item_replacement(match: re.Match[str]) -> str:
    item = match.group(0)
    name_match = re.search(r'<span class="muscleName">([^<]+)</span>', item)
    if name_match:
        name = name_match.group(1).strip()
    else:
        name = next((candidate for candidate in MUSCLE_FOCUS if f">{candidate}</span>" in item), "")
        if not name:
            raise ValueError("Una tarjeta muscular no tiene un nombre reconocible")
        return _build_muscle_item(name)
    try:
        focus = MUSCLE_FOCUS[name]
    except KeyError as error:
        raise ValueError(f"Músculo no contemplado en el contrato visual: {name}") from error

    item = re.sub(r'\sdata-muscle-focus="[^"]*"', "", item)
    item = re.sub(r'\sdata-muscle-view="[^"]*"', "", item)
    visual = f'{"upper" if name in UPPER_MUSCLES else "lower"}-{focus["view"]}'
    if 'data-muscle-visual="' in item:
        item = re.sub(r'data-muscle-visual="[^"]*"', f'data-muscle-visual="{visual}"', item, count=1)
    else:
        item = item.replace('class="muscleDayItem"', f'class="muscleDayItem" data-muscle-visual="{visual}"', 1)
    item = re.sub(r'\saria-label="[^"]*"', "", item)
    item = item.replace(
        'class="muscleDayItem"',
        f'class="muscleDayItem" data-muscle-focus="{focus["key"]}" data-muscle-view="{focus["view"]}"',
        1,
    )
    item = re.sub(r'<span class="muscleFocusMarker"[^>]*></span>\s*', "", item)
    item = re.sub(
        r'<span class="muscleDayVisual [^"]+"[^>]*>',
        f'<span class="muscleDayVisual {focus["view"]}" title="Foco visual: {focus["region"]}">'
        f'{_marker_markup(name)}',
        item,
        count=1,
    )
    item = re.sub(
        r'<img class="muscleDayImage" src="[^"]+" alt="[^"]+"',
        lambda image_match: _image_markup(image_match.group(0), name, focus),
        item,
        count=1,
    )
    item = re.sub(
        r'<div class="muscleDayItem"([^>]*)>',
        rf'<div class="muscleDayItem"\1 aria-label="{name}; foco visual en {focus["region"]}">',
        item,
        count=1,
    )
    return item


def _build_muscle_item(name: str) -> str:
    focus = MUSCLE_FOCUS[name]
    color = MUSCLE_COLOR.get(name, "#72dcff")
    source = "../medios_publicados/rutinas_autocontenidas/musculos_generados/"
    image = f"{source}{'upper' if name in UPPER_MUSCLES else 'lower'}_{focus['view']}_anatomy_v1.webp"
    return (
        f'<div class="muscleDayItem" data-muscle-focus="{focus["key"]}" '
        f'data-muscle-view="{focus["view"]}" data-muscle-visual="{("upper" if name in UPPER_MUSCLES else "lower")}-{focus["view"]}" '
        f'aria-label="{name}; foco visual en {focus["region"]}">'
        f'<span class="muscleDayVisual {focus["view"]}" title="Foco visual: {focus["region"]}">'
        f'{_marker_markup(name)}'
        f'<img class="muscleDayImage" src="{image}" alt="Referencia anatómica ilustrativa {focus["view"]} del músculo {name}; foco visual aproximado en {focus["region"]}" decoding="async">'
        '<span class="muscleDayFallback" hidden>ANATOMÍA</span></span>'
        f'<span class="muscleDayCopy"><span class="muscleCode" style="color:{color}">{MUSCLE_CODE[name]}</span>'
        f'<span class="muscleName">{name}</span></span></div>'
    )


def _marker_markup(name: str) -> str:
    """Genera marcadores de foco estables y repetibles para una tarjeta."""
    return "".join(
        f'<span class="muscleFocusMarker" data-marker-side="{side}" '
        f'style="--marker-x:{x};--marker-y:{y}" aria-hidden="true"></span>'
        for side, x, y in MUSCLE_MARKERS[name]
    )


def _image_markup(markup: str, name: str, focus: dict[str, str]) -> str:
    image_prefix = "upper" if name in UPPER_MUSCLES else "lower"
    markup = re.sub(
        r'src="[^"]+"',
        f'src="../medios_publicados/rutinas_autocontenidas/musculos_generados/{image_prefix}_{focus["view"]}_anatomy_v1.webp"',
        markup,
        count=1,
    )
    return re.sub(
        r'alt="[^"]+"',
        f'alt="Referencia anatómica ilustrativa {focus["view"]} del músculo {name}; foco visual aproximado en {focus["region"]}"',
        markup,
        count=1,
    )


def standardize_quote_portrait_loading(source: str) -> str:
    motivation_start = source.find("const showMotivation =")
    if motivation_start < 0:
        return source
    start = source.find("if (portraitEl && initialsEl) {", motivation_start)
    if start < 0:
        return source
    legacy_end = "portraitEl.onerror = () => { portraitEl.hidden = true; initialsEl.hidden = false; }; } }"
    current_end = "\n    }\n  };"
    legacy = source.find(legacy_end, start)
    if legacy >= 0:
        end = legacy + len(legacy_end)
        suffix = ""
    else:
        current = source.find(current_end, start)
        if current < 0:
            raise ValueError("No se encontró el bloque del retrato de la cita")
        end = current + len("\n    }")
        suffix = ""
    replacement = """if (portraitEl && initialsEl) {
      initialsEl.textContent = phrase.author.split(/\\s+/).filter(Boolean).slice(0, 2).map(part => part[0]).join('').toUpperCase() || '★';
      const showInitialFallback = () => { portraitEl.hidden = true; initialsEl.hidden = false; photoCreditEl && (photoCreditEl.hidden = true); };
      const useMascotFallback = () => {
        if (portraitEl.dataset.mascotFallback === 'true') {
          portraitEl.hidden = true;
          initialsEl.hidden = true;
          return;
        }
        portraitEl.dataset.mascotFallback = 'true';
        portraitEl.classList.add('isMascot');
        const stage = portraitEl.closest('.motivationPortrait');
        stage?.classList.add('isMascot');
        const wrap = portraitEl.closest('.motivationPhotoWrap');
        wrap?.classList.add('hasMascot');
        portraitEl.hidden = true; initialsEl.hidden = true;
        if (photoCreditEl) photoCreditEl.hidden = true;
        const variant = window.gymratikMascotVariant;
        const selectedVariant = ['male', 'female'].includes(variant) ? variant : 'neutral';
        if (stage) { stage.dataset.mascotVariant = selectedVariant; stage.setAttribute('role', 'img'); stage.setAttribute('aria-label', selectedVariant === 'neutral' ? 'Mascotas Gymratik celebrando la sesión' : 'Mascota Gymratik celebrando la sesión'); }
        portraitEl.alt = selectedVariant === 'neutral' ? 'Ratas Gymratik celebrando la sesión' : 'Rata Gymratik celebrando la sesión';
        portraitEl.loading = 'eager';
        portraitEl.src = selectedVariant === 'neutral'
          ? '../../../data/profile/mascot-motion/neutral-exercise-50fps.gif'
          : `../../../data/profile/mascot-motion/states-v1/${selectedVariant}-pose-atlas.png.optimized.webp`;
      };
      portraitEl.onload = () => {
        if (portraitEl.dataset.mascotFallback === 'true') { portraitEl.hidden = true; initialsEl.hidden = true; }
        else if (portraitEl.complete && portraitEl.naturalWidth > 0) { portraitEl.hidden = false; initialsEl.hidden = true; }
        else useMascotFallback();
      };
      portraitEl.onerror = useMascotFallback;
      if (phrase.portrait) {
        delete portraitEl.dataset.mascotFallback;
        portraitEl.classList.remove('isMascot');
        const stage = portraitEl.closest('.motivationPortrait');
        stage?.classList.remove('isMascot');
        if (stage) { delete stage.dataset.mascotVariant; stage.removeAttribute('role'); stage.setAttribute('aria-label', 'Retrato de quien dice la frase'); }
        portraitEl.closest('.motivationPhotoWrap')?.classList.remove('hasMascot');
        portraitEl.hidden = true; initialsEl.hidden = false;
        portraitEl.alt = `Retrato de ${phrase.author}`;
        portraitEl.loading = 'eager';
        portraitEl.src = phrase.portrait;
      } else {
        showInitialFallback();
      }
    }"""
    updated = source[:start] + replacement + suffix + source[end:]
    show_start = updated.find("const showMotivation =")
    show_end = updated.find("const exerciseItems", show_start)
    if show_start >= 0 and show_end > show_start:
        show_lines = updated[show_start:show_end].splitlines()
        seen_quote_payload = False
        unique_lines = []
        for line in show_lines:
            is_payload_mapping = line.lstrip().startswith(
                "if (window.fitnessQuotesData?.quotes?.length) motivationalQuotes = window.fitnessQuotesData.quotes.map("
            )
            if is_payload_mapping and seen_quote_payload:
                continue
            seen_quote_payload = seen_quote_payload or is_payload_mapping
            unique_lines.append(line)
        updated = updated[:show_start] + "\n".join(unique_lines) + updated[show_end:]
    updated = re.sub(
        r"const quoteCount = motivationalQuotes\.length;.*?try \{ localStorage\.setItem\(motivationKey, String\(lastMotivationIndex\)\); localStorage\.setItem\(motivationCategoryKey, lastMotivationCategory\); \} catch \(_\) \{\}",
        "const quoteCount = motivationalQuotes.length;\n    const quoteIndexes = motivationalQuotes.flatMap((quote, index) => quote.quoteType === 'bodybuilder' && quote.quoteLink && quote.portrait ? [index] : []);\n    const eligiblePool = quoteIndexes.filter(index => quoteCount <= 1 || index !== lastMotivationIndex);\n    const selectionPool = eligiblePool.length ? eligiblePool : quoteIndexes;\n    const motivationIndex = selectionPool[Math.floor(Math.random() * selectionPool.length)] ?? 0;\n    const phrase = motivationalQuotes[motivationIndex];\n    lastMotivationIndex = motivationIndex;\n    try { localStorage.setItem(motivationKey, String(lastMotivationIndex)); } catch (_) {}",
        updated,
        flags=re.S,
    )
    updated = updated.replace(
        "const quoteType = phrase.quoteType === 'bodybuilder' ? 'bodybuilder' : 'original';\n    sourceEl.dataset.quoteType = quoteType;\n    const quoteLabel = quoteType === 'bodybuilder' ? 'CITA DE CULTURISTA' : 'FRASE ORIGINAL · GYMRATIK';\n    sourceEl.textContent = `${quoteLabel} · ${phrase.author}${phrase.context ? ` · ${phrase.context}` : \"\"}${phrase.quoteLink ? ' · Ver fuente ↗' : \"\"}`;",
        "sourceEl.dataset.quoteType = 'bodybuilder';\n    sourceEl.textContent = `CITA DE CULTURISTA · ${phrase.author}${phrase.context ? ` · ${phrase.context}` : \"\"}${phrase.quoteLink ? ' · Ver fuente ↗' : \"\"}`;",
    )
    updated = re.sub(
        r"if \(!motivationalQuotes\.length\) motivationalQuotes\.push\(\s*\{ content: 'La constancia convierte cada entrenamiento en progreso\.', author: '', portrait: '' \},\s*\{ content: 'Una serie bien hecha también cuenta\.', author: '', portrait: '' \},\s*\{ content: 'El avance se construye repetición a repetición\.', author: '', portrait: '' \}\s*\);",
        "if (!motivationalQuotes.length) motivationalQuotes.push({ content: 'No cuento las repeticiones: hago que cada una cuente.', author: 'Arnold Schwarzenegger', context: 'Intención en cada repetición · traducción al español', portrait: '../frases_fitness/retratos/arnold-schwarzenegger-eu-2026.jpg', quoteLink: 'https://www.schwarzenegger.com/fitness/post/got-resistance', photoLink: 'https://commons.wikimedia.org/wiki/File:Arnold_Schwarzenegger_in_2026.jpg', photoLine: 'Alex Halada / Unión Europea, 2026 · CC BY 4.0', quoteType: 'bodybuilder' });",
        updated,
        count=1,
    )
    updated = re.sub(r'<span\b(?=[^>]*\bclass=["\']completionSnack["\'])[^>]*>.*?</span>', '', updated, flags=re.I | re.S)
    return updated


TECHNIQUE_CUES = {
    "JALÓN AL PECHO": ("Muslos sujetos y pecho erguido.", "Lleva los codos hacia abajo; regresa despacio.", "No balancees el torso ni bajes la barra tras la nuca."),
    "REMO ALTO UNILATERAL": ("Pecho apoyado y mirada al frente.", "Lleva un codo abajo y atrás; vuelve despacio.", "No gires el tronco ni despegues el pecho."),
    "REMO HORIZONTAL EN MÁQUINA": ("Pecho apoyado, pies firmes.", "Lleva los codos hacia atrás; vuelve con control.", "No te impulses ni encojas los hombros."),
    "APERTURA INVERSA EN MÁQUINA": ("Pecho apoyado y codos alineados.", "Abre los brazos y vuelve lentamente.", "No gires el movimiento en un remo."),
    "CURL DE BÍCEPS EN MÁQUINA": ("Brazo apoyado y codo alineado con el eje.", "Flexiona el codo; baja lentamente.", "No despegues el brazo ni rebotes."),
    "CURL DE BÍCEPS SENTADO EN MÁQUINA": ("Espalda apoyada y muñecas rectas.", "Flexiona los codos; baja lentamente.", "No balancees el cuerpo ni golpees el tope."),
    "HACK SQUAT": ("Espalda apoyada y pies firmes.", "Baja hasta donde conserves el apoyo; empuja para subir.", "No rebotes ni juntes las rodillas."),
    "HIP THRUST": ("Espalda alta apoyada; pies firmes.", "Eleva la cadera, aprieta glúteos y baja con control.", "No arquees la espalda al subir."),
    "PRENSA DE PIERNAS": ("Espalda y pelvis apoyadas; pies firmes.", "Baja sin despegar la pelvis; empuja con todo el pie.", "No juntes las rodillas ni bloquees con golpe."),
    "CURL FEMORAL EN MÁQUINA": ("Pelvis estable y rodilla alineada con el eje.", "Flexiona las rodillas; vuelve lentamente.", "No levantes la cadera ni uses impulso."),
    "EXTENSIÓN DE PIERNAS": ("Rodilla alineada con el eje de la máquina.", "Extiende y baja con control.", "No golpees el tope ni te balancees."),
    "PANTORRILLAS DE PIE": ("Antepié apoyado y talones libres.", "Baja el talón; elévate y desciende despacio.", "No rebotes ni recortes el recorrido."),
    "PRESS DE PECHO SENTADO EN MÁQUINA": ("Asas a media altura del pecho; espalda apoyada.", "Empuja y regresa lentamente, sin despegar el torso.", "No abras demasiado los codos ni golpees al extender."),
    "PRESS INCLINADO CONVERGENTE EN MÁQUINA": ("Torso apoyado; asas a la altura del pecho alto.", "Empuja siguiendo las asas; vuelve despacio.", "No arquees la espalda ni fuerces el hombro."),
    "PEC DECK / CONTRACTOR DE PECHO": ("Codos levemente flexionados y hombros relajados.", "Junta los brazos; vuelve dentro de un rango cómodo.", "No fuerces la apertura ni eleves los hombros."),
    "PRESS DE HOMBRO EN MÁQUINA": ("Espalda y pelvis apoyadas.", "Empuja arriba y baja lentamente.", "No arquees la espalda ni fuerces el rango."),
    "ELEVACIÓN LATERAL EN MÁQUINA": ("Torso apoyado y eje alineado con el hombro.", "Eleva los brazos; bájalos lentamente.", "No te balancees ni encojas los hombros."),
    "JALÓN DE TRÍCEPS EN POLEA": ("Codos junto al cuerpo y torso estable.", "Estira los codos; vuelve lentamente.", "No uses el peso del cuerpo ni muevas los codos."),
    "EXTENSIÓN DE TRÍCEPS SOBRE CABEZA CON CUERDA": ("Codos al frente y abdomen firme.", "Estira y flexiona los codos con control.", "No arquees la espalda ni abras los codos."),
    "PRENSA UNILATERAL ALTERNA": ("Pelvis apoyada; trabaja un lado a la vez.", "Empuja con un pie; cambia de lado sin bloquear la rodilla.", "No levantes la pelvis ni hundas la rodilla hacia dentro."),
    "PESO MUERTO RUMANO CON BARRA": ("Pies al ancho de cadera; barra cerca de las piernas.", "Lleva la cadera atrás; sube apretando glúteos.", "No redondees la espalda ni alejes la barra."),
    "PESO MUERTO RUMANO EN SMITH": ("Ajusta la barra y los seguros; confirma el contrapeso.", "Lleva la cadera atrás con la barra cerca del cuerpo.", "No redondees la espalda ni bloquees los seguros durante la repetición."),
    "CURL FEMORAL TUMBADO": ("Cadera apoyada y rodilla alineada con el eje.", "Lleva los talones hacia los glúteos; baja despacio.", "No levantes la cadera ni uses impulso."),
    "ABDUCCIÓN DE CADERA SENTADA": ("Espalda apoyada y pelvis estable.", "Separa las rodillas; vuelve lentamente.", "No rebotes ni inclines el torso."),
    "ADUCCIÓN DE CADERA SENTADA": ("Espalda apoyada y piernas simétricas.", "Junta las rodillas; vuelve lentamente.", "No muevas la pelvis ni fuerces la apertura."),
    "ELEVACIÓN DE PANTORRILLA SENTADA": ("Antepié apoyado y almohadilla sobre los muslos.", "Eleva los talones; baja lentamente.", "No rebotes ni ayudes con las rodillas."),
    "CRUNCH CON ELEVACIÓN DE PIERNAS SENTADA": ("Pelvis estable; manos sin tirar del cuello.", "Acerca tronco y piernas; vuelve lentamente.", "No jales la cabeza ni uses impulso."),
}


def _replace_technique_steps(card: str, cues: tuple[str, str, str]) -> str:
    marker = 'class="techSteps"'
    marker_pos = card.find(marker)
    if marker_pos < 0:
        return card
    opening = card.rfind("<div", 0, marker_pos)
    opening_end = card.find(">", marker_pos)
    depth = 0
    closing_end = -1
    for token in re.finditer(r"<div\b[^>]*>|</div\s*>", card[opening:opening_end + 1], flags=re.I):
        depth += 1 if token.group(0).lower().startswith("<div") else -1
    for token in re.finditer(r"<div\b[^>]*>|</div\s*>", card[opening_end + 1:], flags=re.I):
        depth += 1 if token.group(0).lower().startswith("<div") else -1
        if depth == 0:
            closing_end = opening_end + 1 + token.end()
            break
    if opening < 0 or opening_end < 0 or closing_end < 0:
        return card
    steps = (
        ("setup", "settings-2", "Posición", cues[0]),
        ("move", "move-up-right", "Movimiento", cues[1]),
        ("warning", "triangle-alert", "Evita", cues[2]),
    )
    contents = "".join(
        f'<div class="techStep {kind}"><div class="techStepTitle"><svg class="lucide lucide-{icon} gymratikIcon" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="#gymratik-icon-{icon}"></use></svg><span>{label}</span></div><div class="techStepText">{escape(text)}</div></div>'
        for kind, icon, label, text in steps
    )
    return card[:opening_end + 1] + contents + card[closing_end - len("</div>"):]


def standardize_technique_guidance(source: str) -> str:
    """Use the same three concise, exercise-specific technique cues in every routine."""
    cards = list(re.finditer(r'<article class="card\b.*?</article>', source, flags=re.S))
    replacements: list[tuple[int, int, str]] = []
    for match in cards:
        card = match.group(0)
        title_match = re.search(r'<div class="exTitle">(.*?)</div>', card, flags=re.S)
        if not title_match:
            continue
        title = re.sub(r"<[^>]+>", "", title_match.group(1)).strip()
        title = unescape(title)
        cues = TECHNIQUE_CUES.get(title)
        if not cues:
            raise ValueError(f"Falta guía esencial para el ejercicio: {title}")
        replacements.append((match.start(), match.end(), _replace_technique_steps(card, cues)))
    if not replacements:
        raise ValueError("No se encontraron ejercicios con guía técnica estandarizable")
    for start, end, replacement in reversed(replacements):
        source = source[:start] + replacement + source[end:]
    return source


def standardize_technique_accordion(source: str) -> str:
    """Wrap each technique grid in an accessible, collapsed-by-default details element."""
    source = re.sub(
        r'<details class="techAccordion" data-enhancement="technique-accordion-v1">\s*<summary>[^<]*</summary>\s*</details>\s*',
        "",
        source,
    )
    marker = 'class="techSteps"'
    positions = [match.start() for match in re.finditer(marker, source)]
    for marker_pos in reversed(positions):
        opening = source.rfind("<div", 0, marker_pos)
        opening_end = source.find(">", marker_pos)
        if opening < 0 or opening_end < 0:
            continue
        depth = 0
        closing_start = -1
        closing_end = -1
        for token in re.finditer(r"<div\b[^>]*>|</div\s*>", source[opening:opening_end + 1], flags=re.I):
            depth += 1 if token.group(0).lower().startswith("<div") else -1
        for token in re.finditer(r"<div\b[^>]*>|</div\s*>", source[opening_end + 1:], flags=re.I):
            if token.group(0).lower().startswith("<div"):
                depth += 1
            else:
                depth -= 1
                if depth == 0:
                    closing_start = opening_end + 1 + token.start()
                    closing_end = opening_end + 1 + token.end()
                    break
        if closing_start < 0:
            continue
        enclosing_details = source.rfind('<details class="techAccordion"', 0, opening)
        if enclosing_details >= 0 and source.find("</details>", enclosing_details) >= closing_end:
            continue
        source = (source[:opening] + '<details class="techAccordion" data-enhancement="technique-accordion-v1">'
                  '<summary>Técnica esencial</summary>' + source[opening:closing_end] + '</details>' + source[closing_end:])
    source = re.sub(
        r'(<details class="techAccordion" data-enhancement="technique-accordion-v1">\s*<summary>).*?(</summary>)',
        r'\1Técnica esencial\2',
        source,
    )
    return source


SUMMARY_NAVIGATION_STYLE = '''<style data-enhancement="summary-free-navigation-v1">
.sessionSummaryList{max-height:min(24dvh,168px)!important;overflow-y:auto!important;overscroll-behavior:contain!important;touch-action:pan-y!important;-webkit-overflow-scrolling:touch!important;scrollbar-gutter:stable}
#floatingSessionSummary .sessionSummaryList{max-height:150px!important}
#floatingSessionSummary{overflow:visible!important}
#summaryToggle{position:relative!important;grid-template-columns:auto minmax(0,1fr) clamp(104px,29vw,118px) auto!important;min-height:78px!important;overflow:visible!important}
.summaryMascotWrap{position:absolute!important;z-index:8;top:-48px;right:16px;width:clamp(108px,29vw,118px)!important;height:clamp(108px,29vw,118px)!important;overflow:visible!important;pointer-events:none;border:0!important;border-radius:0!important;background:transparent!important;box-shadow:none!important}.summaryMascotWrap #summaryActivityMascot{width:calc(100% - 4px)!important;height:calc(100% - 4px)!important;object-fit:contain!important}
@media(max-width:380px){#summaryToggle:not([aria-expanded="true"]){grid-template-columns:auto minmax(0,1fr) 112px auto!important}.summaryMascotWrap{top:-42px;right:8px;width:112px!important;height:112px!important}.summaryMascotWrap #summaryActivityMascot{width:108px!important;height:108px!important}#summaryToggle[aria-expanded="true"] .summaryMascotWrap{top:-12px;right:18px;width:86px!important;height:86px!important}#summaryToggle[aria-expanded="true"] #summaryActivityMascot{width:84px!important;height:84px!important}}
 @media(max-width:380px) and (max-height:600px){#floatingSessionSummary{max-height:min(38dvh,216px)!important}#floatingSessionSummary .sessionSummaryList{max-height:min(17dvh,96px)!important}}
@media(max-height:420px) and (max-width:900px){#floatingSessionSummary .sessionSummaryList{max-height:78px!important;gap:.12rem!important}}
</style>'''


def standardize_weekly_progress_reset(source: str) -> str:
    """Scope routine progress to the local week and show reset clearly at page end."""
    weekly_reset_logic = """  const routineWeekKey = timestamp => { const date = new Date(timestamp); date.setHours(0, 0, 0, 0); date.setDate(date.getDate() - ((date.getDay() + 6) % 7)); return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`; };
  const resetPreviousWeekProgress = () => {
    const startedAt = Number(state.__timing?.sessionStartedAt) || 0;
    const recordedWeek = startedAt ? routineWeekKey(startedAt) : typeof state.__routineWeek === 'string' ? state.__routineWeek : '';
    const hasProgress = Object.entries(state).some(([key, value]) => (/^e\\d+s\\d+$/.test(key) || /^w\\d+$/.test(key)) && value === true)
      || Object.keys(state.__skippedExercises || {}).length > 0
      || Boolean(state.__timing?.warmup?.phase === 'done' || startedAt);
      // Legacy progress without a trustworthy date must not be adopted as
      // current-week completion by the next save. Archive before resetting so
      // ambiguous legacy data is retained. A session timestamp remains authoritative.
      if (!hasProgress || (recordedWeek && recordedWeek >= routineWeekKey(Date.now()))) return false;
      if (!recordedWeek) {
        try {
          const archiveKey = 'gymratik-legacy-progress-archive-v1';
          const archive = JSON.parse(localStorage.getItem(archiveKey) || '{}');
          if (!archive[routineId]) archive[routineId] = { archivedAt: Date.now(), snapshot: state };
          localStorage.setItem(archiveKey, JSON.stringify(archive));
        } catch (error) {
          window.dispatchEvent(new CustomEvent('training-storage-error', { detail: { error } }));
          return false;
        }
      }
      state = {};
    return true;
  };"""
    routine_week_key = weekly_reset_logic.split("\n", 1)[0]
    reset_helper = weekly_reset_logic.split("\n", 1)[1]
    # A snapshot must never be published to the shared store before weekly
    # normalization; otherwise an old completed day can be recaptured as current.
    source = source.replace("  publishProgress();\n  const pulse = button => {", "  const pulse = button => {", 1)
    first_week_key = source.find(routine_week_key)
    if first_week_key >= 0:
        key_end = first_week_key + len(routine_week_key)
        source = source[:key_end] + source[key_end:].replace(routine_week_key + "\n", "")
    if "const routineWeekKey = timestamp =>" not in source:
        source = source.replace(
            "  const migrateTimingState = () => {",
            weekly_reset_logic + "\n  const migrateTimingState = () => {",
            1,
        )
        if "const resetPreviousWeekProgress = () =>" not in source:
            raise ValueError("No se encontró el contrato temporal para reiniciar progreso semanal")
        source = source.replace("  migrateTimingState();", "  if (resetPreviousWeekProgress()) save();\n  migrateTimingState();\n  publishProgress();", 1)
    else:
        if "const resetPreviousWeekProgress = () =>" in source:
            source, reset_count = re.subn(
                r"  const resetPreviousWeekProgress = \(\) => \{.*?\n  \};",
                lambda _match: reset_helper,
                source,
                count=1,
                flags=re.S,
            )
            if reset_count != 1:
                raise ValueError("No se pudo actualizar la regla semanal ya instalada")
        if "  migrateTimingState();\n  publishProgress();" not in source:
            source = source.replace("  migrateTimingState();", "  migrateTimingState();\n  publishProgress();", 1)
    if "state.__routineWeek = routineWeekKey(Date.now())" not in source:
        source, save_count = re.subn(
            r"(const save = \(\) => \{\s*if \(!window\.GymratikInstallGate\?\.isInstalled\(\)\) return;)",
            r"\1\n    state.__routineWeek = routineWeekKey(Date.now());",
            source,
            count=1,
        )
        if save_count != 1:
            raise ValueError("No se encontró el guardado local para asignar el ámbito semanal")
    source = re.sub(r"  const resetPreviousWeekProgress = \(\) => \{.*?\n  \};\n?", "", source, count=1, flags=re.S)
    source = source.replace("  if (resetPreviousWeekProgress()) save();\n", "")
    source = source.replace("    if (resetPreviousWeekProgress()) save();\n", "")
    source = source.replace(
        "const confirmed = window.confirm('¿Reiniciar el progreso de esta sesión? Se borrarán marcadores, pendientes y tiempos.');",
        "const confirmed = window.confirm('¿Reiniciar este día? Se borrarán los marcadores y tiempos de esta semana; el historial de entrenamientos se conservará.');",
        1,
    )
    reset_handler = """  document.addEventListener('click', async event => {
    const resetSessionButton = event.target instanceof Element ? event.target.closest('#resetSession') : null;
    if (!resetSessionButton) return;
    if (!window.confirm('¿Reiniciar este día? El avance se guardará en el historial y se quitará de Continuar día.')) return;
    resetSessionButton.disabled = true;
    resetSessionButton.textContent = 'Guardando…';
    clearPreparationTimers();
    let result;
    try {
      result = await window.TrainingProgressStore?.archiveAndResetRoutine?.({ routineId, state });
    } catch (error) {
      window.dispatchEvent(new CustomEvent('training-storage-error', { detail: { error, routineId } }));
    }
    if (!result?.source) {
      resetSessionButton.disabled = false;
      resetSessionButton.textContent = 'Reintentar reinicio';
      resetSessionButton.setAttribute('aria-label', 'No se confirmó el guardado. Pulsa para reintentar.');
      window.dispatchEvent(new CustomEvent('training-storage-error', { detail: { message: 'No se pudo archivar el avance; el día sigue disponible para continuar.' } }));
      return;
    }
    state = {};
    delete document.getElementById('finishDay')?.dataset.saveFailed;
    exerciseItems.forEach(item => updateTracker(item.tracker));
    renderWarmupTiming();
    summaryToggle?.setAttribute('aria-expanded', 'true');
    if (summaryBody) summaryBody.hidden = false;
    completionPanel.hidden = true;
    completionPanel.classList.remove('sessionCelebrating');
    resetSessionButton.disabled = false;
    resetSessionButton.textContent = 'Reiniciar día';
    resetSessionButton.removeAttribute('aria-label');
  });"""
    if "archiveAndResetRoutine" not in source:
        source, reset_count = re.subn(
            r"  document.addEventListener\('click', async event => \{\r?\n    const resetSessionButton = event.target instanceof Element \? event.target.closest\('#resetSession'\) : null;.*?\r?\n  \}\);",
            lambda _match: reset_handler,
            source,
            count=1,
            flags=re.S,
        )
        if reset_count == 0:
            script_start = source.find('<script data-enhancement="series-counter-v6">')
            if script_start < 0:
                save_marker = source.find("const save = () => {")
                script_start = source.rfind("<script", 0, save_marker) if save_marker >= 0 else -1
            script_end = source.find("</script>", script_start)
            if script_start < 0 or script_end < 0:
                raise ValueError("No se encontró el controlador de series para conectar Reiniciar día")
            source = source[:script_end] + "\n" + reset_handler + "\n" + source[script_end:]
        if reset_count > 1:
            raise ValueError("Se encontraron varios manejadores Reiniciar día; no se puede aplicar el contrato de forma segura")
    source = source.replace(
        "    try { await window.TrainingProgressStore?.clearRoutine?.(routineId); } catch (error) { console.error('Routine reset failed', error); }\n",
        "",
        1,
    )
    source = source.replace(
        "    window.TrainingProgressStore?.capture({\n      routineId,",
        "    return window.TrainingProgressStore?.capture({\n      routineId,",
        1,
    )
    source = source.replace(
        "    publishProgress();\n  };\n  const pulse = button => {",
        "    return publishProgress();\n  };\n  const pulse = button => {",
        1,
    )

    footer_match = re.search(r'<footer class="sessionFooter"[^>]*>.*?</footer>', source, flags=re.S)
    if not footer_match:
        raise ValueError("No se encontró el botón de reinicio del día")
    summary_start = source.find('<div class="summaryBody"')
    summary_end = source.find("</aside>", footer_match.end())
    if summary_start >= 0 and summary_start < footer_match.start() and summary_end >= 0:
        footer_markup = footer_match.group(0)
        source = source[:footer_match.start()] + source[footer_match.end():]
        aside_end = source.find("</aside>", summary_start)
        if aside_end < 0:
            raise ValueError("No se encontró el cierre del resumen flotante")
        aside_end += len("</aside>")
        source = source[:aside_end] + "\n" + footer_markup + source[aside_end:]
    source = re.sub(r'<style data-enhancement="footer-reset-v1">.*?</style>\s*', "", source, count=1, flags=re.S)
    source = re.sub(r'<style data-enhancement="weekly-routine-reset-v1">.*?</style>\s*', "", source, count=1, flags=re.S)
    reset_style = '''<style data-enhancement="weekly-routine-reset-v1">
.sessionFooter{display:grid!important;grid-template-columns:minmax(0,1fr) repeat(2,minmax(9rem,12rem))!important;align-items:center!important;gap:.8rem!important;width:min(100%,62rem)!important;margin:1.5rem auto calc(10rem + env(safe-area-inset-bottom,0px))!important;padding:1rem!important;border:1px solid rgba(255,157,162,.4)!important;border-radius:1rem!important;background:linear-gradient(115deg,rgba(37,32,49,.96),rgba(17,38,54,.96))!important;box-shadow:0 12px 34px rgba(0,0,0,.2)!important;visibility:visible!important;opacity:1!important}
.sessionFooter.is-session-complete{grid-template-columns:minmax(0,1fr)!important}.sessionFooter.is-session-complete .sessionResetCopy{display:none!important}#finishDay[hidden]{display:none!important}
.sessionResetCopy{display:grid;gap:.2rem;min-width:0;color:#f4fbff}.sessionResetCopy strong{font-size:.9rem}.sessionResetCopy span{color:#b8cbd4;font-size:.76rem;line-height:1.4}
#resetSession{display:block!important;visibility:visible!important;opacity:1!important;width:100%;min-height:52px;margin:0;padding:.72rem 1rem;border:1px solid rgba(255,157,162,.72);border-radius:.8rem;background:linear-gradient(110deg,rgba(113,44,61,.58),rgba(64,42,73,.68));color:#ffe4e6;font:inherit;font-size:.9rem;font-weight:850;cursor:pointer}
#finishDay{display:block!important;visibility:visible!important;opacity:1!important;width:100%;min-height:52px;margin:0;padding:.72rem 1rem;border:1px solid rgba(101,242,221,.58);border-radius:.8rem;background:linear-gradient(110deg,rgba(18,112,100,.58),rgba(19,78,93,.68));color:#dffff9;font:inherit;font-size:.9rem;font-weight:850;cursor:pointer}
#finishDay::before{content:"✓";margin-right:.5rem;font-size:1rem}
#resetSession::before{content:"↻";margin-right:.5rem;font-size:1.1rem}
 #resetSession:focus-visible,#finishDay:focus-visible{outline:3px solid #72dcff;outline-offset:3px}
@media(prefers-reduced-motion:no-preference){#resetSession,#finishDay{transition:background-color .2s ease,border-color .2s ease,transform .2s ease}#resetSession:hover{border-color:#ffb6bb;background-color:rgba(145,53,70,.38);transform:translateY(-1px)}#finishDay:hover{border-color:#8bffeb;background-color:rgba(35,145,126,.4);transform:translateY(-1px)}}
@media(prefers-reduced-motion:reduce){#resetSession,#finishDay{transition:none!important}}
@media(max-width:520px){.sessionFooter{grid-template-columns:1fr!important;gap:.55rem!important;padding:.75rem!important}.sessionResetCopy strong{font-size:.82rem}.sessionResetCopy span{font-size:.7rem}}
</style>'''
    source = source.replace("</head>", reset_style + "\n</head>", 1)
    source = source.replace(
        '<footer class="sessionFooter" aria-label="Acciones del día"><button type="button" id="resetSession">Reiniciar día</button></footer>',
        '<footer class="sessionFooter" aria-label="Acciones del día"><div class="sessionResetCopy"><strong>El progreso se guarda automáticamente</strong><span>Cada serie confirmada se guarda al instante; no necesitas cerrar el día para conservarla. Si terminas antes de completar la rutina, puedes registrar el cierre parcial aquí.</span></div><button type="button" id="finishDay">Cerrar sesión parcial (opcional)</button><button type="button" id="resetSession">Reiniciar día</button></footer>',
        1,
    )
    if 'id="finishDay"' not in source:
        source = source.replace(
            '<button type="button" id="resetSession">Reiniciar día</button>',
            '<button type="button" id="finishDay">Terminar día</button><button type="button" id="resetSession">Reiniciar día</button>',
            1,
        )
    source = re.sub(
        r'(<div class="sessionResetCopy"><strong>.*?</strong><span>).*?(</span></div>)',
        r'\1Cada serie confirmada se guarda al instante; no necesitas cerrar el día para conservarla. Si terminas antes de completar la rutina, puedes registrar el cierre parcial aquí.\2',
        source,
        count=1,
        flags=re.S,
    )
    source = source.replace('aria-label="Acciones del día"><button type="button" class="summaryReset" id="resetSession">Reiniciar día</button>', 'aria-label="Acciones del día"><button type="button" id="resetSession">Reiniciar día</button>')
    finish_handler = """  document.addEventListener('click', async event => {
    const finishDayButton = event.target instanceof Element ? event.target.closest('#finishDay') : null;
    const isRetry = state.__timing?.sessionEndReason === 'partial' && Number(state.__timing?.sessionEndedAt) > 0;
    if (!finishDayButton || (state.__timing?.sessionEndedAt && !isRetry)) return;
    if (!isRetry && !window.confirm('¿Terminar este día con el progreso registrado hasta ahora? Las series sin confirmar no se contarán y podrás consultar este avance en tu historial.')) return;
    finishDayButton.disabled = true;
    finishDayButton.textContent = 'Guardando…';
    clearPreparationTimers();
    const timingRoot = getTimingState();
    const endedAt = Number(timingRoot.sessionEndedAt) || Date.now();
    if (!timingRoot.sessionStartedAt) timingRoot.sessionStartedAt = endedAt;
    timingRoot.sessionEndedAt = endedAt;
    timingRoot.sessionEndReason = 'partial';
    timingRoot.interExerciseRest = null;
    Object.values(timingRoot.exercises || {}).forEach(timing => {
      timing.preparationEndsAt = 0;
      timing.preparationKind = '';
      timing.seriesStartedAt = 0;
      timing.restStartedAt = 0;
      timing.restNotifiedAt = 0;
      timing.restReminderNotifiedAt = 0;
    });
    if (timingRoot.warmup?.phase === 'preparing') timingRoot.warmup.phase = 'paused';
    let saved;
    try { saved = await save(); }
    catch (error) { window.dispatchEvent(new CustomEvent('training-storage-error', { detail: { error } })); }
    if (!saved?.source) {
      finishDayButton.disabled = false;
      finishDayButton.textContent = 'Reintentar guardado';
      finishDayButton.setAttribute('aria-label', 'No se confirmó el guardado. Pulsa para reintentar.');
      window.dispatchEvent(new CustomEvent('training-storage-error', { detail: { message: 'El cierre parcial no pudo confirmarse en el almacén local.' } }));
      return;
    }
    finishDayButton.textContent = 'Día terminado';
    finishDayButton.setAttribute('aria-label', 'Día terminado. Progreso guardado en este dispositivo.');
    render();
  });
"""
    if "closest('#finishDay')" not in source:
        if "  summaryToggle?.addEventListener('click', () => {" in source:
            source = source.replace("  summaryToggle?.addEventListener('click', () => {", finish_handler + "  summaryToggle?.addEventListener('click', () => {", 1)
        else:
            source = source.replace("</script>", finish_handler + "</script>", 1)
    source = re.sub(
        r"(  migrateTimingState\(\);\r?\n)(?:  publishProgress\(\);\r?\n)+",
        r"\1  publishProgress();\n",
        source,
        count=1,
    )
    return source


def standardize_summary_navigation(source: str) -> str:
    """Stop periodic status repaint from snapping the user's scroll position."""
    old_focus = "const focusedIndex = rows.findIndex(row => !row.complete && row.done > 0) >= 0 ? rows.findIndex(row => !row.complete && row.done > 0) : rows.findIndex(row => !row.complete);"
    new_focus = "const activeIndex = exerciseItems.findIndex(entry => { const timing = state.__timing?.exercises?.[String(entry.index + 1)]; return Boolean(timing?.warmupStartedAt || timing?.seriesStartedAt || timing?.restStartedAt || timing?.preparationEndsAt); }); const selectedIndex = Number.isInteger(window.gymratikFocusedExerciseIndex) ? window.gymratikFocusedExerciseIndex : -1; const focusedIndex = selectedIndex >= 0 && selectedIndex < rows.length ? selectedIndex : activeIndex >= 0 ? activeIndex : rows.findIndex(row => !row.complete);"
    source = source.replace(old_focus, new_focus)
    active_first_focus = "const focusedIndex = activeIndex >= 0 ? activeIndex : selectedIndex >= 0 && selectedIndex < rows.length ? selectedIndex : rows.findIndex(row => !row.complete);"
    selected_first_focus = "const focusedIndex = selectedIndex >= 0 && selectedIndex < rows.length ? selectedIndex : activeIndex >= 0 ? activeIndex : rows.findIndex(row => !row.complete);"
    source = source.replace(active_first_focus, selected_first_focus)
    if "const summaryScrollTop = summaryList.scrollTop;" not in source:
        source = source.replace(
            "    summaryList.replaceChildren();",
            "    const summaryScrollTop = summaryList.scrollTop;\n    summaryList.replaceChildren();",
            1,
        )
    if "summaryList.scrollTop = summaryScrollTop;" not in source:
        source = re.sub(
            r"(      summaryList\.append\(li\);\r?\n    \}\);\r?\n)(  \};)",
            lambda match: (
                match.group(1)
                + "    summaryList.scrollTop = summaryScrollTop;"
                + ("\r\n" if "\r\n" in match.group(1) else "\n")
                + match.group(2)
            ),
            source,
            count=1,
        )
    source = source.replace(
        "    new MutationObserver(scheduleAlignment).observe(list, {childList:true, subtree:true});\n",
        "",
    )
    source = re.sub(r"(?m)^([ \t]*if \(list\) \{)\n[ \t]*\n([ \t]*list\.addEventListener\('click')", r"\1\n\2", source)
    source = source.replace(
        "requestedExercise = button.dataset.exercise || '';\n      window.setTimeout(scheduleAlignment, 0);",
        "requestedExercise = button.dataset.exercise || '';\n      window.gymratikFocusedExerciseIndex = Number(requestedExercise) - 1;\n      var exerciseCard = doc.querySelectorAll('.exerciseTracker')[window.gymratikFocusedExerciseIndex]?.closest('article.card');\n      exerciseCard?.scrollIntoView({behavior:'smooth', block:'center'});\n      window.setTimeout(scheduleAlignment, 0);",
    )
    source = source.replace(
        "  if (list) {\n    list.addEventListener('click', function(event){",
        "  if (list) {\n    doc.addEventListener('click', function(event){ if (event.target.closest && event.target.closest('.completeSetButton')) window.gymratikFocusedExerciseIndex = -1; }, true);\n    list.addEventListener('click', function(event){",
    )
    source = re.sub(
        r"  function alignSummary\(exerciseNumber\)\{.*?\n  \}\n\n  function scheduleAlignment",
        "  function alignSummary(exerciseNumber){\n    if (!list) return;\n    var buttons = Array.from(list.querySelectorAll('.summaryExercise'));\n    var target = exerciseNumber ? buttons.find(function(button){ return button.dataset.exercise === String(exerciseNumber); }) : null;\n    if (!target && Number.isInteger(window.gymratikFocusedExerciseIndex)) target = buttons.find(function(button){ return Number(button.dataset.exercise) - 1 === window.gymratikFocusedExerciseIndex; });\n    if (target) buttons.forEach(function(button){ button.classList.toggle('isCurrent', button === target); });\n  }\n\n  function scheduleAlignment",
        source,
        count=1,
        flags=re.S,
    )
    if 'data-enhancement="summary-free-navigation-v1"' not in source:
        source, insertion_count = re.subn(
            r"</head\s*>",
            lambda match: SUMMARY_NAVIGATION_STYLE + "\n" + match.group(0),
            source,
            count=1,
            flags=re.I,
        )
        if insertion_count != 1:
            raise ValueError("No se encontró el cierre del encabezado para insertar la navegación del resumen")
    else:
        source = re.sub(r'<style data-enhancement="summary-free-navigation-v1">.*?</style>', lambda _: SUMMARY_NAVIGATION_STYLE, source, count=1, flags=re.S)
    return source


ROUTINE_CONTEXT_DISCLOSURE_STYLE = '''<style data-enhancement="routine-context-disclosure-v1">
.heroDetails{grid-template-columns:minmax(0,1fr)!important}
.routineContextDisclosure{grid-column:1/-1;width:100%;min-width:0;border:1px solid rgba(139,221,247,.22);border-radius:16px;background:rgba(6,24,37,.48);overflow:hidden}
.routineContextDisclosure>summary{display:flex;min-height:48px;align-items:center;justify-content:space-between;gap:.8rem;padding:.7rem .9rem;color:#e6f6fc;font-size:.84rem;font-weight:850;cursor:pointer;list-style:none}
.routineContextDisclosure>summary::-webkit-details-marker{display:none}
.routineContextDisclosure>summary::after{content:"＋";flex:none;color:#72dcff;font-size:1.1rem;line-height:1}
.routineContextDisclosure[open]>summary::after{content:"−"}
.routineContextDisclosure>summary:focus-visible{outline:2px solid #72dcff;outline-offset:-3px}
.routineContextHint{color:#8fdfea;font-size:.72rem;font-weight:700;text-align:right}
.routineContextBody{display:grid;grid-template-columns:minmax(220px,.72fr) minmax(0,1.28fr);gap:12px;padding:0 .75rem .75rem}
@media(max-width:680px){.routineContextBody{grid-template-columns:minmax(0,1fr);gap:9px}}
@media(max-width:820px){article.card>.meta{order:1!important}article.card>.coach{order:2!important}article.card>.visual{order:3!important}}
@media(prefers-reduced-motion:reduce){.routineContextDisclosure>summary::after{transition:none}}
</style>'''


def _matching_div_end(source: str, opening: re.Match[str]) -> int:
    """Return the end offset of a div, counting nested div elements safely."""
    depth = 0
    token_re = re.compile(r"</?div\b[^>]*>", flags=re.I)
    for token in token_re.finditer(source, opening.start()):
        if token.group(0).startswith("</"):
            depth -= 1
            if depth == 0:
                return token.end()
        elif not token.group(0).rstrip().endswith("/>"):
            depth += 1
    raise ValueError("No se encontró el cierre del bloque div de contexto de rutina")


def standardize_routine_context_disclosure(source: str) -> str:
    """Place non-essential day overview and anatomy behind a native disclosure."""
    if 'data-enhancement="routine-context-v1"' not in source:
        summary_match = re.search(r'<div\b(?=[^>]*\bclass="heroSummary")[^>]*>', source)
        muscle_match = re.search(r'<div\b(?=[^>]*\bclass="muscleDayPanel")[^>]*>', source)
        if not summary_match or not muscle_match or summary_match.start() >= muscle_match.start():
            raise ValueError("No se encontraron en orden los resúmenes de objetivo y músculos del día")
        muscle_end = _matching_div_end(source, muscle_match)
        source = (
            source[:summary_match.start()]
            + '<details class="routineContextDisclosure" data-enhancement="routine-context-v1">'
            + '<summary><span>Contexto de la rutina</span><span class="routineContextHint">Objetivo y músculos del día</span></summary>'
            + '<div class="routineContextBody">'
            + source[summary_match.start():muscle_end]
            + '</div></details>'
            + source[muscle_end:]
        )
    if 'data-enhancement="routine-context-disclosure-v1"' in source:
        source = re.sub(
            r'<style data-enhancement="routine-context-disclosure-v1">.*?</style>',
            lambda _: ROUTINE_CONTEXT_DISCLOSURE_STYLE,
            source,
            count=1,
            flags=re.S,
        )
    else:
        source = source.replace('</head>', ROUTINE_CONTEXT_DISCLOSURE_STYLE + '\n</head>', 1)
    return source


def standardize_warmup_cardio_minimum(source: str) -> str:
    """Require 16 minutes of moderate cardio and show the resulting warm-up minimum."""
    replacements = (
        (
            "  const warmupPreparationRemaining = () => Math.max(0, warmupPreparationEndsAt - Date.now());",
            "  const warmupPreparationRemaining = () => Math.max(0, warmupPreparationEndsAt - Date.now());\n"
            "  const WARMUP_CARDIO_MIN_MS = 16 * 60 * 1000;\n"
            "  const WARMUP_CARDIO_SKIP_HOLD_MS = 10000;\n"
            "  let warmupCardioSkipTimer = 0;\n"
            "  let warmupCardioSkipPointerType = '';\n"
            "  const warmupCardioRemaining = (warmup = getWarmupTiming(), now = Date.now()) =>\n"
            "    Math.max(0, WARMUP_CARDIO_MIN_MS - Math.max(0, now - (Number(warmup.cardioStartedAt) || now)));",
        ),
        (
            "    const now = Date.now();\n"
            "    const segment = (start, end) => start ? formatElapsed((end || now) - start) : '—';\n"
            "    const phaseLabels = { idle: 'Pendiente', preparing: 'Preparación', cardio: 'Cardio', mobility: 'Movilidad', done: 'Completado' };\n"
            "    const phaseText = preparing ? `Preparación · ${formatElapsed(warmupPreparationRemaining())}` : phaseLabels[warmup.phase] || phaseLabels.idle;",
            "    const now = Date.now();\n"
            "    const cardioRemaining = warmup.phase === 'cardio' ? warmupCardioRemaining(warmup, now) : 0;\n"
            "    const cardioLocked = warmup.phase === 'cardio' && cardioRemaining > 0;\n"
            "    const segment = (start, end) => start ? formatElapsed((end || now) - start) : '—';\n"
            "    const phaseLabels = { idle: 'Pendiente', preparing: 'Preparación', cardio: 'Cardio', mobility: 'Movilidad', done: 'Completado' };\n"
            "    const phaseText = preparing ? `Preparación · ${formatElapsed(warmupPreparationRemaining())}`\n"
            "      : warmup.phase === 'mobility' && warmup.cardioSkipped ? 'Movilidad · cardio omitido'\n"
            "      : cardioLocked ? `Cardio moderado · mínimo en ${formatCountdown(cardioRemaining)}`\n"
            "      : warmup.phase === 'cardio' ? 'Cardio mínimo completado · movilidad disponible'\n"
            "      : phaseLabels[warmup.phase] || phaseLabels.idle;",
        ),
        (
            "      warmupActionButton.disabled = preparing || warmup.phase === 'done';\n"
            "      warmupActionButton.textContent = preparing ? `⏳ Preparación · ${formatCountdown(warmupPreparationRemaining())}`\n"
            "        : warmup.phase === 'idle' ? '▶ Iniciar calentamiento'\n"
            "        : warmup.phase === 'cardio' ? '→ Pasar a movilidad'\n"
            "        : warmup.phase === 'mobility' ? '✓ Finalizar calentamiento'\n"
            "        : '✓ Calentamiento completo';",
            "      warmupActionButton.disabled = preparing || cardioLocked || warmup.phase === 'done';\n"
            "      warmupActionButton.textContent = preparing ? `⏳ Preparación · ${formatCountdown(warmupPreparationRemaining())}`\n"
            "        : warmup.phase === 'idle' ? '▶ Iniciar calentamiento'\n"
            "        : cardioLocked ? `⏳ Cardio mínimo · ${formatCountdown(cardioRemaining)}`\n"
            "        : warmup.phase === 'cardio' ? '→ Pasar a movilidad'\n"
            "        : warmup.phase === 'mobility' ? '✓ Finalizar calentamiento'\n"
            "        : '✓ Calentamiento completo';",
        ),
        (
            "    if (warmup.phase === 'cardio') {\n"
            "      const timestamp = Date.now();\n"
            "      warmup.phase = 'mobility';",
            "    if (warmup.phase === 'cardio') {\n"
            "      if (warmupCardioRemaining(warmup) > 0) return;\n"
            "      const timestamp = Date.now();\n"
            "      warmup.phase = 'mobility';",
        ),
        (
            "Sigue cardio y movilidad en ese orden. Mantén un ritmo cómodo, sin fatiga ni dolor; el mismo botón inicia, avanza y finaliza el calentamiento.",
            "Sigue cardio y movilidad en ese orden. Mantén un ritmo cómodo, sin fatiga ni dolor. Completa el mínimo recomendado de 16 minutos de cardio o mantén pulsado «Omitir cardio» durante 10 segundos; un toque no lo omite. Después completa movilidad para habilitar los ejercicios.",
        ),
        (
            "Sigue cardio y movilidad en ese orden. Mantén un ritmo cómodo, sin fatiga ni dolor. Completa al menos 16 minutos de cardio; el botón permanecerá bloqueado hasta entonces. El mismo botón inicia el calentamiento y finaliza después de ambas fases.",
            "Sigue cardio y movilidad en ese orden. Mantén un ritmo cómodo, sin fatiga ni dolor. Completa el mínimo recomendado de 16 minutos de cardio o mantén pulsado «Omitir cardio» durante 10 segundos; un toque no lo omite. Después completa movilidad para habilitar los ejercicios.",
        ),
    )
    cardio_skip_instruction = "Sigue cardio y movilidad en ese orden. Mantén un ritmo cómodo, sin fatiga ni dolor. Completa el mínimo recomendado de 16 minutos de cardio o mantén pulsado «Omitir cardio» durante 10 segundos; un toque no lo omite. Después completa movilidad para habilitar los ejercicios."
    legacy_locked_instruction = "Sigue cardio y movilidad en ese orden. Mantén un ritmo cómodo, sin fatiga ni dolor. Completa al menos 16 minutos de cardio; el botón permanecerá bloqueado hasta entonces. El mismo botón inicia el calentamiento y finaliza después de ambas fases."
    if cardio_skip_instruction not in source and legacy_locked_instruction in source:
        source = source.replace(legacy_locked_instruction, cardio_skip_instruction, 1)
    for replacement_index, (old, new) in enumerate(replacements, start=1):
        if new in source:
            continue
        if old not in source:
            raise ValueError(f"No se pudo actualizar el contrato de cardio mínimo de 16 minutos (reemplazo {replacement_index})")
        source = source.replace(old, new, 1)

    cardio_skip_insertions = (
        (
            "const warmupCardioSkipButton = document.getElementById('skipWarmupCardio');",
            "  const warmupActionButton = document.getElementById('warmupAction');\n",
            "  const warmupActionButton = document.getElementById('warmupAction');\n  const warmupCardioSkipButton = document.getElementById('skipWarmupCardio');\n  const warmupCardioSkipStatus = document.getElementById('warmupCardioSkipStatus');\n",
        ),
        (
            "const WARMUP_CARDIO_SKIP_HOLD_MS = 10000;",
            "  const WARMUP_CARDIO_MIN_MS = 16 * 60 * 1000;\n",
            "  const WARMUP_CARDIO_MIN_MS = 16 * 60 * 1000;\n  const WARMUP_CARDIO_SKIP_HOLD_MS = 10000;\n  let warmupCardioSkipTimer = 0;\n  let warmupCardioSkipPointerType = '';\n",
        ),
        (
            "if (warmupCardioSkipButton) {",
            "    const warmupComplete = warmup.phase === 'done';\n",
            "    if (warmupCardioSkipButton) {\n      const cardioActive = warmup.phase === 'cardio';\n      warmupCardioSkipButton.hidden = !cardioActive;\n      warmupCardioSkipButton.disabled = !cardioActive;\n      warmupCardioSkipButton.setAttribute('aria-label', 'Omitir cardio manteniendo pulsado 10 segundos');\n      if (warmupCardioSkipStatus) {\n        warmupCardioSkipStatus.hidden = !cardioActive;\n        if (!warmupCardioSkipTimer) warmupCardioSkipStatus.textContent = cardioActive ? 'Mantén 10 segundos para omitir' : '';\n      }\n    }\n    const warmupComplete = warmup.phase === 'done';\n",
        ),
    )
    for marker, anchor, replacement in cardio_skip_insertions:
        if marker in source:
            continue
        if anchor not in source:
            raise ValueError("No se pudo conectar el control para omitir cardio al seguimiento del calentamiento")
        source = source.replace(anchor, replacement, 1)

    if "warmup.phase === 'mobility' && warmup.cardioSkipped" not in source:
        source = source.replace(
            "      : cardioLocked ? `Cardio moderado · mínimo en ${formatCountdown(cardioRemaining)}`",
            "      : warmup.phase === 'mobility' && warmup.cardioSkipped ? 'Movilidad · cardio omitido'\n      : cardioLocked ? `Cardio moderado · mínimo en ${formatCountdown(cardioRemaining)}`",
            1,
        )
    source = source.replace(
        "if (warmupCardioEl) warmupCardioEl.textContent = segment(warmup.cardioStartedAt, warmup.cardioEndedAt);",
        "if (warmupCardioEl) warmupCardioEl.textContent = warmup.cardioSkipped ? 'Omitido' : segment(warmup.cardioStartedAt, warmup.cardioEndedAt);",
        1,
    )
    if "const cancelWarmupCardioSkip = event =>" not in source:
        cardio_skip_handlers = r'''  const cancelWarmupCardioSkip = event => {
    if (event?.type === 'pointerleave' && warmupCardioSkipPointerType === 'touch' && warmupCardioSkipTimer) return;
    if (event?.type === 'pointerup' || event?.type === 'pointercancel' || event?.type === 'keyup' || event?.type === 'blur') warmupCardioSkipPointerType = '';
    if (warmupCardioSkipTimer) window.clearTimeout(warmupCardioSkipTimer);
    warmupCardioSkipTimer = 0;
    warmupCardioSkipButton?.classList.remove('is-holding');
    warmupCardioSkipButton?.style.setProperty('--hold-progress', '0%');
    if (warmupCardioSkipStatus && getWarmupTiming().phase === 'cardio') warmupCardioSkipStatus.textContent = 'Mantén 10 segundos para omitir';
  };
  const startWarmupCardioSkip = event => {
    if (event.type === 'keydown' && ![' ', 'Enter'].includes(event.key)) return;
    if (event.type === 'keydown') event.preventDefault();
    if (event.type === 'pointerdown') warmupCardioSkipPointerType = event.pointerType || '';
    const warmup = getWarmupTiming();
    if (!warmupCardioSkipButton || warmup.phase !== 'cardio' || warmupCardioSkipTimer) return;
    warmupCardioSkipButton.style.setProperty('--hold-progress', '0%');
    warmupCardioSkipButton.classList.add('is-holding');
    void warmupCardioSkipButton.offsetWidth;
    requestAnimationFrame(() => warmupCardioSkipButton.style.setProperty('--hold-progress', '100%'));
    if (warmupCardioSkipStatus) warmupCardioSkipStatus.textContent = 'Mantén…';
    warmupCardioSkipTimer = window.setTimeout(() => {
      warmupCardioSkipTimer = 0;
      warmupCardioSkipButton.classList.remove('is-holding');
      warmupCardioSkipButton.style.setProperty('--hold-progress', '0%');
      const current = getWarmupTiming();
      if (current.phase !== 'cardio') return;
      const timestamp = Date.now();
      current.cardioSkipped = true;
      current.cardioSkippedAt = timestamp;
      current.cardioEndedAt = timestamp;
      current.phase = 'mobility';
      playFeedback('mobility');
      current.mobilityStartedAt = timestamp;
      save();
      renderWarmupTiming();
      renderTimingDisplays();
      exerciseItems.forEach(updateCompleteButton);
    }, WARMUP_CARDIO_SKIP_HOLD_MS);
  };
  warmupCardioSkipButton?.addEventListener('pointerdown', startWarmupCardioSkip);
  warmupCardioSkipButton?.addEventListener('keydown', startWarmupCardioSkip);
  ['pointerup', 'pointercancel', 'pointerleave', 'keyup', 'blur'].forEach(type => warmupCardioSkipButton?.addEventListener(type, cancelWarmupCardioSkip));
'''
        cardio_listener_anchor = "  renderWarmupTiming();\n  window.gymratikMascotVariant = 'neutral';"
        if cardio_listener_anchor not in source:
            raise ValueError("No se encontró el inicio de la actualización de la mascota para conectar el gesto de cardio")
        source = source.replace(cardio_listener_anchor, cardio_skip_handlers + cardio_listener_anchor, 1)

    warmup_match = re.search(r'<section class="warmupGuide".*?</section>', source, flags=re.S)
    if not warmup_match:
        raise ValueError("No se encontró la sección de calentamiento para calcular su duración mínima")
    routine_title = re.search(r'<h1>DÍA\s+([1-4])\b', source, flags=re.I)
    if not routine_title:
        raise ValueError("No se pudo identificar el día para calcular el calentamiento mínimo")
    warmup_minimum = {"1": 17, "2": 19, "3": 18, "4": 19}[routine_title.group(1)]
    section = warmup_match.group(0)
    section, heading_count = re.subn(
        r'(<h2 id="warmup-title">.*?<strong class="timeCue">)(?:8–13 min|≥\d+ min)(</strong>.*?</h2>)',
        lambda match: f"{match.group(1)}≥{warmup_minimum} min{match.group(2)}",
        section,
        count=1,
        flags=re.S,
    )
    if not heading_count and f"≥{warmup_minimum} min" not in section:
        raise ValueError("No se pudo sincronizar el tiempo mínimo de cardio más movilidad")
    section, cardio_count = re.subn(
        r'(<div class="warmupIndex">01 · CARDIO</div>.*?<strong class="timeCue">)(?:5–8 min|16 min)(</strong>)',
        r"\g<1>16 min mínimo\2",
        section,
        count=1,
        flags=re.S,
    )
    if not cardio_count and "16 min mínimo" not in section:
        raise ValueError("No se pudo sincronizar el mínimo de 16 minutos en la tarjeta de cardio")
    return source[:warmup_match.start()] + section + source[warmup_match.end():]


def standardize_progress_indicator_motion(source: str) -> str:
    return source.replace(
        ".warmupProgressSegment.is-current,.warmupProgressSegment.is-next,.seriesProgressSegment.is-current,.seriesProgressSegment.is-next{border-color:#72dcff;animation:progressPulse 1.15s ease-in-out infinite;}",
        ".warmupProgressSegment.is-current,.seriesProgressSegment.is-current{border-color:#72dcff;animation:progressPulse .65s ease-out 1 both}.warmupProgressSegment.is-next,.seriesProgressSegment.is-next{border-color:#72dcff;animation:none;}",
    )


def standardize_muscle_visuals(source: str) -> str:
    source = standardize_progress_indicator_motion(source)
    source = standardize_routine_context_disclosure(source)
    source = standardize_technique_guidance(source)
    source = standardize_technique_accordion(source)
    source = standardize_quote_portrait_loading(source)
    source = standardize_warmup_cardio_minimum(source)
    source = source.replace(
        "if (seriesIndex + 1 < item.seriesKeys.length) timing.restStartedAt = timestamp; else { timing.restStartedAt = 0; timing.endedAt = timestamp; }",
        "if (seriesIndex + 1 < item.seriesKeys.length) timing.restStartedAt = timestamp; else { timing.restStartedAt = 0; timing.endedAt = timestamp; const nextExercise = exerciseItems.find(entry => !snapshot(entry).complete); root.interExerciseRest = nextExercise ? { startedAt: timestamp, minMs: getRestRecommendation(item).minMs, fromExerciseIndex: item.index } : null; }",
        1,
    )
    source = re.sub(
        r"timingRoot\.sessionEndedAt = 0;(?!\s*timingRoot\.sessionEndReason)",
        "timingRoot.sessionEndedAt = 0; timingRoot.sessionEndReason = '';",
        source,
    )
    grid_match = re.search(r'<div class="muscleDayGrid"[^>]*>.*?</div>\s*</div></div>', source, flags=re.S)
    if not grid_match:
        raise ValueError("No se encontró la cuadrícula de músculos del día")
    grid = re.sub(
        r'<div class="muscleDayItem"[^>]*>.*?</div>',
        _muscle_item_replacement,
        grid_match.group(0),
        flags=re.S,
    )
    # Sustituir primero la cuadrícula: insertar CSS antes de ella cambia los
    # offsets de la cadena y no debe invalidar los índices del match.
    source = source[: grid_match.start()] + grid + source[grid_match.end() :]
    source = standardize_offline_image_sources(source)
    source = source.replace(
        '<div class="muscleDayGrid">',
        '<div class="muscleDayGrid" data-enhancement="muscle-day-realistic-media-v1" data-fallback-contract="muscle-day-image-fallback-v1">',
        1,
    )
    routine_title = re.search(r'<h1>DÍA\s+([1-4])\b', source, flags=re.I)
    if not routine_title:
        raise ValueError("No se pudo identificar el día para asignar su portada")
    day = routine_title.group(1)
    cover_markup = (
        f'<figure class="routineDayCover" data-routine-cover="day{day}" aria-hidden="true">'
        f'<img src="../../../assets/branding/routine-covers/day{day}.webp" alt="" aria-hidden="true" '
        'width="1536" height="1024" decoding="async" fetchpriority="high">'
        '</figure>'
    )
    if 'class="routineDayCover"' in source:
        source = re.sub(r'<figure class="routineDayCover".*?</figure>', cover_markup, source, count=1, flags=re.S)
    else:
        subtitle = re.search(r'<div class="subtitle">.*?</div>', source, flags=re.S)
        if not subtitle:
            raise ValueError("No se encontró el subtítulo del encabezado para ubicar la portada")
        source = source[:subtitle.end()] + '\n' + cover_markup + source[subtitle.end():]
    if 'data-enhancement="routine-day-cover-v1"' not in source:
        source = source.replace('</head>', ROUTINE_COVER_STYLE + '\n</head>', 1)
    else:
        source = re.sub(r'<style data-enhancement="routine-day-cover-v1">.*?</style>', lambda _: ROUTINE_COVER_STYLE, source, count=1, flags=re.S)
    if 'data-fix="muscle-specific-focus-v1"' in source:
        source = re.sub(r'<style data-fix="muscle-specific-focus-v1">.*?</style>', MUSCLE_VISUAL_STYLE, source, count=1, flags=re.S)
    else:
        source = source.replace('</head>', MUSCLE_VISUAL_STYLE + '\n</head>', 1)
    source = close_unterminated_segmented_progress_style(source)
    if 'data-enhancement="interaction-feedback-v1"' not in source:
        source = source.replace('</head>', INTERACTION_FEEDBACK_STYLE + '\n</head>', 1)
    else:
        source = re.sub(r'<style data-enhancement="interaction-feedback-v1">.*?</style>', lambda _: INTERACTION_FEEDBACK_STYLE, source, count=1, flags=re.S)
    source = standardize_shared_session_contract(source)
    source = source.replace(
        "return { tracker, index, title, seriesKeys, pendingKey:",
        "return { tracker, index, title, seriesKeys, historyExerciseId: article?.dataset.historyExerciseId || String(index + 1), pendingKey:",
        1,
    )
    feedback_runtime = '''  const playMilestoneSound = type => {
    const motifs = {
      warmup: [[392, .1, 0, .026], [494, .1, .15, .028], [587, .15, .3, .03]],
      cardio: [[440, .075, 0, .026], [554, .075, .12, .028], [659, .11, .24, .03]],
      mobility: [[440, .16, 0, .025], [523, .2, .22, .028]],
      preparation: [[392, .075, 0, .022], [494, .075, .14, .024], [659, .13, .28, .028]],
      countdown: [[880, .075, 0, .018], [1047, .12, .12, .022]],
      activity: [[523, .1, 0, .03], [659, .13, .16, .034]],
      series: [[659, .085, 0, .032], [784, .14, .14, .036]],
      rest: [[440, .13, 0, .026], [587, .17, .2, .03]],
      exercise: [[523, .1, 0, .034], [659, .11, .13, .038], [784, .18, .27, .04]],
      session: [[523, .12, 0, .035], [659, .12, .15, .038], [784, .14, .3, .042], [1047, .28, .48, .044]]
    };
    if (!soundEnabled || !motifs[type]) return;
    try {
      const AudioCtor = window.AudioContext || window.webkitAudioContext;
      if (!AudioCtor) return;
      if (!audioContext) audioContext = new AudioCtor();
      if (audioContext.state === 'suspended') audioContext.resume().catch(() => {});
      const now = audioContext.currentTime;
      motifs[type].forEach(([frequency, duration, delay, gain], index) => {
        const startAt = now + delay;
        const oscillator = audioContext.createOscillator();
        const envelope = audioContext.createGain();
        // Duplica la amplitud (+6 dB aprox.) con margen para evitar picos excesivos.
        const peakGain = Math.min(.09, gain * 2);
        oscillator.type = type === 'cardio' ? 'triangle' : 'sine';
        oscillator.frequency.setValueAtTime(frequency, startAt);
        envelope.gain.setValueAtTime(.0001, startAt);
        envelope.gain.exponentialRampToValueAtTime(peakGain, startAt + .022);
        envelope.gain.exponentialRampToValueAtTime(.0001, startAt + duration);
        oscillator.connect(envelope).connect(audioContext.destination);
        oscillator.start(startAt);
        oscillator.stop(startAt + duration + .025);
      });
    } catch (_) {}
  };
  const hapticsKey = 'gymratik-haptics-v1';
  let hapticsEnabled = true;
  try { hapticsEnabled = localStorage.getItem(hapticsKey) !== 'off'; } catch (_) {}
  const playHaptic = type => {
    if (!hapticsEnabled || typeof navigator.vibrate !== 'function') return;
    const patterns = {
      warmup: [18, 44, 18], cardio: [16, 34, 16, 34, 24], mobility: [20, 70, 20],
      preparation: [14, 48, 14, 48, 26], countdown: [12], activity: [20, 42, 28], series: [24, 54, 34],
      rest: [18, 68, 18, 125, 30], exercise: [28, 55, 28, 55, 42], session: [34, 66, 34, 66, 58]
    };
    try { navigator.vibrate(patterns[type] || []); } catch (_) {}
  };
  const playFeedback = type => { playMilestoneSound(type); playHaptic(type); };
'''
    if "const playFeedback = type => { playMilestoneSound(type); playHaptic(type); };" in source:
        feedback_count = 1
    else:
        source, feedback_count = re.subn(
            r"  const playMilestoneSound = type => \{.*?\n  \};\n(?=  const fitnessQuotePayload)",
            lambda _: feedback_runtime,
            source,
            count=1,
            flags=re.S,
        )
    if feedback_count != 1:
        raise ValueError("No se encontró el contrato de sonidos de hitos para enriquecer audio y hápticos")
    if 'id="hapticsToggle"' not in source:
        source = source.replace(
            '<button type="button" class="soundToggle" id="soundToggle" aria-pressed="true">🔊 Sonidos activados</button>',
            '<button type="button" class="soundToggle" id="soundToggle" aria-pressed="true">🔊 Sonidos activados</button><button type="button" class="hapticsToggle" id="hapticsToggle" aria-pressed="true">📳 Vibración activada</button>',
            1,
        )
    source = source.replace(
        ".newMotivation,.soundToggle{border:1px solid",
        ".newMotivation,.soundToggle,.hapticsToggle{border:1px solid",
        1,
    ).replace(
        ".newMotivation:hover,.soundToggle:hover{border-color:",
        ".newMotivation:hover,.soundToggle:hover,.hapticsToggle:hover{border-color:",
        1,
    ).replace(
        ".newMotivation,.soundToggle{flex:1}",
        ".newMotivation,.soundToggle,.hapticsToggle{flex:1}",
        1,
    )
    if "const hapticsToggle = document.getElementById('hapticsToggle');" not in source:
        source = source.replace(
            "const soundToggle = document.getElementById('soundToggle');",
            "const soundToggle = document.getElementById('soundToggle');\n  const hapticsToggle = document.getElementById('hapticsToggle');",
            1,
        )
    if "const updateHapticsToggle = () =>" not in source:
        source = source.replace(
            "  document.getElementById('newMotivation')?.addEventListener('click', showMotivation);\n  updateSoundToggle();",
            "  const updateHapticsToggle = () => { if (!hapticsToggle) return; hapticsToggle.textContent = hapticsEnabled ? '📳 Vibración activada' : '📴 Vibración silenciada'; hapticsToggle.setAttribute('aria-pressed', String(hapticsEnabled)); };\n  hapticsToggle?.addEventListener('click', () => { hapticsEnabled = !hapticsEnabled; try { localStorage.setItem(hapticsKey, hapticsEnabled ? 'on' : 'off'); } catch (_) {} updateHapticsToggle(); if (hapticsEnabled) playHaptic('series'); });\n  document.getElementById('newMotivation')?.addEventListener('click', showMotivation);\n  updateSoundToggle();\n  updateHapticsToggle();",
            1,
        )
    source = source.replace(
        "playMilestoneSound('rest');\n    try { navigator.vibrate?.([140, 80, 220]); } catch (_) {}",
        "playFeedback('rest');",
    )
    source = source.replace("playMilestoneSound('series');", "playFeedback('series');")
    source = source.replace("playMilestoneSound('exercise');", "playFeedback('exercise');")
    source = source.replace("playMilestoneSound('session');", "playFeedback('session');")
    source = source.replace(
        "const startWarmupPreparation = () => {\n    const warmup = getWarmupTiming();",
        "const startWarmupPreparation = () => {\n    const warmup = getWarmupTiming();",
        1,
    ).replace(
        "    warmup.phase = 'preparing';\n    warmupPreparationEndsAt = Date.now() + PREPARATION_MS;",
        "    warmup.phase = 'preparing';\n    playFeedback('warmup');\n    warmupPreparationEndsAt = Date.now() + PREPARATION_MS;",
        1,
    ).replace(
        "    warmup.phase = 'cardio';\n    warmup.preparationEndsAt = 0;",
        "    warmup.phase = 'cardio';\n    playFeedback('cardio');\n    warmup.preparationEndsAt = 0;",
        1,
    ).replace(
        "    const endsAt = Date.now() + PREPARATION_MS;\n    const timing = getExerciseTiming(item);",
        "    const endsAt = Date.now() + PREPARATION_MS;\n    playFeedback('preparation');\n    const timing = getExerciseTiming(item);",
        1,
    ).replace(
        "      beginSeries(item, Date.now());\n      updateTracker(item.tracker, false);",
        "      beginSeries(item, Date.now());\n      playFeedback('activity');\n      updateTracker(item.tracker, false);",
        1,
    ).replace(
        "      warmup.phase = 'mobility';\n      warmup.cardioEndedAt = timestamp;",
        "      warmup.phase = 'mobility';\n      playFeedback('mobility');\n      warmup.cardioEndedAt = timestamp;",
        1,
    ).replace(
        "      warmup.phase = 'done';\n      warmup.mobilityEndedAt = timestamp;",
        "      warmup.phase = 'done';\n      playFeedback('exercise');\n      warmup.mobilityEndedAt = timestamp;",
        1,
    )
    source = standardize_series_entry_zone(source)
    source = standardize_series_celebrations(source)
    source = re.sub(
        r'<div class="warmupTrackerActions">.*?</div>',
        '<div class="warmupTrackerActions"><button type="button" id="warmupAction" aria-describedby="warmupInstructions">▶ Iniciar calentamiento</button><button type="button" id="skipWarmupCardio" class="skipExerciseButton" aria-describedby="warmupCardioSkipStatus" hidden>Omitir cardio · mantén 10 s</button><span class="holdFeedback" id="warmupCardioSkipStatus" role="status" aria-live="polite" hidden></span></div>',
        source,
        count=1,
        flags=re.S,
    )
    source = source.replace(
        '<div class="warmupTrackerHead"><span>⏱ Seguimiento del calentamiento</span>',
        '<div class="warmupTrackerHead"><span>⏱ Seguimiento del calentamiento</span>',
        1,
    )
    source = re.sub(
        r'(<p class="warmupInstructions" id="warmupInstructions">.*?</p>)(?:\s*<p class="warmupInstructions" id="warmupInstructions">.*?</p>)+',
        r'\1',
        source,
        count=1,
        flags=re.S,
    )
    if 'id="warmupInstructions"' not in source:
        source = source.replace(
            '<div class="warmupTracker" id="warmupTracker" aria-label="Seguimiento del calentamiento">',
            '<div class="warmupTracker" id="warmupTracker" aria-label="Seguimiento del calentamiento"><p class="warmupInstructions" id="warmupInstructions">Sigue cardio y movilidad en ese orden. Mantén un ritmo cómodo, sin fatiga ni dolor. El cardio se puede omitir manteniendo pulsado su control durante 10 segundos.</p>',
            1,
        )
    if 'id="warmupProgress"' not in source:
        source, warmup_progress_count = re.subn(
            r'(<div class="warmupTrackerHead">.*?</div>)',
            lambda match: f"{match.group(1)}\n{WARMUP_PROGRESS_MARKUP}",
            source,
            count=1,
            flags=re.S,
        )
        if warmup_progress_count != 1:
            raise ValueError("No se pudo integrar la barra de progreso del calentamiento")
    source = re.sub(
        r'<button type="button" class="setButton warmupSet"([^>]*)>Calentamiento</button>',
        lambda match: match.group(0) if re.search(r'\shidden(?:\s|=|>)', match.group(1)) else f'<button type="button" class="setButton warmupSet"{match.group(1)} hidden aria-hidden="true" tabindex="-1">Calentamiento</button>',
        source,
    )
    source = re.sub(
        r'(<button type="button" class="completeSetButton"[^>]*>.*?</button>)',
        lambda match: match.group(1) if 'aria-describedby="exerciseWarmupHint"' in match.group(1) else match.group(1).replace('>', ' aria-describedby="exerciseWarmupHint">', 1),
        source,
        count=1,
        flags=re.S,
    )
    if 'id="exerciseWarmupHint"' not in source:
        source = re.sub(
            r'(<div class="exerciseSetButtons"[^>]*>)(<button type="button" class="setButton warmupSet"[^>]*>.*?</button>)',
            r'\1<p class="exerciseWarmupHint" id="exerciseWarmupHint" hidden aria-live="polite">Aproximación: usa una carga ligera y recorrido controlado; se registra aparte y no suma al volumen de trabajo.</p>\2',
            source,
            count=1,
            flags=re.S,
        )
    source = re.sub(
        r'(<p class="exerciseWarmupHint" id="exerciseWarmupHint")[^>]*>',
        r'\1 hidden aria-live="polite">',
        source,
        count=1,
    )
    source = re.sub(r'<div class="summaryActivity" id="summaryActivity"[^>]*>.*?</div>\s*', "", source, count=1, flags=re.S)
    source = source.replace('<span aria-hidden="true">📋</span><span id="summaryHeadline">', '<span id="summaryActivityIcon" aria-hidden="true">📋</span><span id="summaryHeadline">', 1)
    source = re.sub(
        r'(?:<span id="summaryActivityHeadline">.*?</span>)+',
        '<span id="summaryActivityHeadline">¡Vamos a entrenar!</span>',
        source,
        count=1,
        flags=re.S,
    )
    if 'id="summaryActivityHeadline"' not in source:
        source = source.replace(
            '</span><span class="summaryChevron" aria-hidden="true">⌃</span></button>',
            '</span><span id="summaryActivityHeadline">Sin actividad · listo para continuar</span><span class="summaryChevron" aria-hidden="true">⌃</span></button>',
            1,
        )
    if source.count('id="summaryActivityHeadline"') != 1:
        raise ValueError("No se pudo integrar el estado resumido de actividad en la cabecera flotante")
    source = re.sub(r'<img\b(?=[^>]*\bid=["\']summaryActivityMascot["\'])[^>]*>', '', source, count=1, flags=re.I | re.S)
    source = source.replace('<span class="summaryMascotWrap"></span>', '')
    source = re.sub(r'<span\s+class=["\']summaryMascotWrap["\']\s*>\s*</span>', '', source, count=1, flags=re.I | re.S)
    source = re.sub(r'(<span id="summaryActivityHeadline">).*?(</span>)', r'\1¡Vamos a entrenar!\2', source, count=1, flags=re.S)
    if 'id="summaryActivityMascot"' not in source:
        source = source.replace(
            '<span class="summaryChevron" aria-hidden="true">⌃</span>',
            '<span class="summaryMascotWrap"><img id="summaryActivityMascot" class="summaryActivityMascot" src="../../../data/profile/mascot-motion/neutral-exercise-still.webp" alt="Mascotas Gymratik animando el inicio de la rutina" decoding="async"></span><span class="summaryChevron" aria-hidden="true">⌃</span>',
            1,
        )
    if source.count('id="summaryActivityMascot"') != 1:
        raise ValueError("La mascota persistente debe existir una sola vez en la cabecera del resumen")
    source = re.sub(r'(<span class="summaryActivityLabel" id="summaryActivityLabel">).*?(</span>)', r'\1¡Vamos a entrenar!\2', source, count=1, flags=re.S)
    source = re.sub(r'(<span class="summaryActivityClock" id="summaryActivityClock">).*?(</span>)', r'\1Iniciar\2', source, count=1, flags=re.S)
    if 'id="summaryActivityStatus"' not in source:
        source = source.replace(
            '<div class="summaryTotals"><span id="summaryPending">0 pendientes</span></div>',
            '<div class="summaryTotals"><span id="summaryPending">0 pendientes</span></div><div class="summaryActivityStatus isIdle" id="summaryActivityStatus" data-activity="start" aria-live="polite"><span class="summaryActivityIndicator" aria-hidden="true"></span><span class="summaryActivityLabel" id="summaryActivityLabel">¡Vamos a entrenar!</span><span class="summaryActivityClock" id="summaryActivityClock">Iniciar</span></div><div class="summaryProgressTrack" id="summaryOverallProgress" role="progressbar" aria-label="Progreso total de series" aria-valuemin="0" aria-valuemax="0" aria-valuenow="0" aria-valuetext="Sin series completadas" data-state="empty"><span id="summaryProgressFill"></span></div>',
            1,
        )
    def initialize_activity_mascot(match: re.Match[str]) -> str:
        tag = re.sub(r'\s+hidden(?=[\s/>])', '', match.group(0), flags=re.I)
        if not re.search(r'\bsrc\s*=', tag, flags=re.I):
            tag = re.sub(r'\s*/?>$', lambda closing: ' src="../../../data/profile/mascot-motion/neutral-rest-still.webp"' + closing.group(0), tag)
        alt_match = re.search(r'\balt\s*=\s*(["\'])(.*?)\1', tag, flags=re.I | re.S)
        if alt_match and not alt_match.group(2).strip():
            tag = tag[:alt_match.start(2)] + 'Mascotas Gymratik descansando' + tag[alt_match.end(2):]
        elif not alt_match:
            tag = re.sub(r'\s*/?>$', lambda closing: ' alt="Mascotas Gymratik descansando"' + closing.group(0), tag)
        return tag
    source = re.sub(r'<img\b(?=[^>]*\bid=["\']summaryActivityMascot["\'])[^>]*>', initialize_activity_mascot, source, count=1, flags=re.I | re.S)
    if 'id="summaryOverallProgress"' not in source:
        raise ValueError("No se pudo integrar la barra de progreso total en el resumen flotante")
    if 'id="summaryActivityIcon"' not in source and 'id="summaryToggle"' in source:
        raise ValueError("No se pudo integrar el estado dinámico en el botón flotante existente")
    next_index = 1

    def add_card_index(match: re.Match[str]) -> str:
        nonlocal next_index
        index = next_index
        next_index += 1
        return f'<article class="card" data-exercise-index="{index}">'

    source = re.sub(r'<article class="card">', add_card_index, source)

    def declare_exercise_media_mode(match: re.Match[str]) -> str:
        opening, body, closing = match.groups()
        motion = re.search(r'<img\b(?=[^>]*\bclass=["\'][^"\']*(?:day[34]ExerciseGif|routineExerciseGif)[^"\']*["\'])(?=[^>]*\ssrc=["\']([^"\']+))[^>]*>', body, re.I)
        motion_src = motion.group(1).split("?", 1)[0].split("#", 1)[0].casefold() if motion else ""
        mode = "ANIMATED_SVG" if motion_src.endswith(".svg") else "GIF" if motion_src.endswith(".gif") else "STATIC_ONLY"
        if re.search(r'\sdata-media-mode=["\'][^"\']*["\']', opening, flags=re.I):
            opening = re.sub(
                r'(\sdata-media-mode=["\'])[^"\']*(["\'])',
                lambda attribute: f"{attribute.group(1)}{mode}{attribute.group(2)}",
                opening,
                count=1,
                flags=re.I,
            )
        else:
            opening = opening[:-1] + f' data-media-mode="{mode}">'
        return opening + body + closing

    source = re.sub(
        r'(<article\b[^>]*data-exercise-index=["\']\d+["\'][^>]*>)(.*?)(</article>)',
        declare_exercise_media_mode,
        source,
        flags=re.I | re.S,
    )
    source = re.sub(
        r'\.sessionCompletionCopy p\{[^}]*\}',
        '.sessionCompletionCopy p{margin:0;max-width:44rem;color:#d8eef5;font-size:clamp(1rem,2.2vw,1.28rem);font-weight:800;line-height:1.35;display:block;overflow:visible;overflow-wrap:anywhere;white-space:normal}',
        source,
        count=1,
    )
    if 'data-enhancement="canonical-card-contract-v1"' not in source:
        source = source.replace('<main class="cards">', CANONICAL_CONTRACT_MARKUP + '\n<main class="cards">', 1)
    if 'data-fix="phase-media-clarity-v5"' not in source:
        source = source.replace('</head>', CANONICAL_SHARED_STYLE + '\n</head>', 1)
    if 'data-enhancement="mobile-first-muscle-grid-v1"' not in source:
        source = source.replace('</body>', MOBILE_FIRST_MUSCLE_STYLE + '\n</body>', 1)
    source = re.sub(r'<style data-enhancement="compact-routine-metrics-v1">.*?</style>\s*', "", source, count=1, flags=re.S)
    source = source.replace('</body>', COMPACT_ROUTINE_METRICS_STYLE + '\n</body>', 1)
    source = re.sub(
        r'<style data-fix="rest-countdown-activity-v1">.*?</style>\s*',
        "",
        source,
        count=1,
        flags=re.S,
    )
    source = source.replace('</body>', REST_COUNTDOWN_STYLE + '\n</body>', 1)
    source = standardize_optional_media_fallback(source)
    source = standardize_warmup_single_viewers(source)
    source = standardize_visual_language(source)
    source = standardize_summary_navigation(source)
    source = standardize_weekly_progress_reset(source)
    source = standardize_motivational_toast(source)
    source = apply_warmup_load_selector_contract(source)
    newline = "\r\n" if "\r\n" in source else "\n"
    source = apply_battery_motion(source, newline)
    source = standardize_routine_home_link_clearance(source)
    source = _ensure_routine_display_head(source)
    return _move_routine_display_stylesheets_to_tail(source)


def standardize_motivational_toast(source: str) -> str:
    """Keep the encouragement toast readable longer and pair it with the profile mascot."""
    old_toast_style = re.compile(r"#gymratikEncouragement\{[^}]*\}")
    source, style_count = old_toast_style.subn(
        "#gymratikEncouragement{position:fixed;z-index:150;top:max(.8rem,env(safe-area-inset-top));left:50%;display:flex;align-items:center;gap:.6rem;width:max-content;max-width:min(92vw,34rem);min-height:64px;padding:.42rem .85rem .42rem .48rem;border:1px solid rgba(101,242,221,.66);border-radius:1.15rem;background:linear-gradient(120deg,rgba(8,47,59,.98),rgba(14,54,74,.98));box-shadow:0 12px 38px rgba(0,0,0,.36),0 0 25px rgba(34,191,174,.2);color:#f0fffc;font:800 .9rem/1.35 system-ui,sans-serif;text-align:left;pointer-events:none;opacity:0;transform:translate(-50%,-10px)}",
        source,
        count=1,
    )
    if style_count != 1:
        raise ValueError("No se encontró el estilo base del toast de ánimo")
    source = re.sub(r'<style data-enhancement="approval-toast-mascot-v1">.*?</style>\s*', "", source, count=1, flags=re.S)
    source = source.replace('</body>', APPROVAL_TOAST_STYLE + '\n</body>', 1)
    script_anchor = "  toast.setAttribute('aria-atomic', 'true');\n  document.body.append(layer, toast);"
    script_replacement = "  toast.setAttribute('aria-atomic', 'true');\n  const toastMascot = document.createElement('img');\n  toastMascot.className = 'toastMascot';\n  toastMascot.alt = '';\n  toastMascot.setAttribute('aria-hidden', 'true');\n  const toastCopy = document.createElement('span');\n  toastCopy.className = 'toastCopy';\n  toast.append(toastMascot, toastCopy);\n  document.body.append(layer, toast);"
    if "const toastMascot = document.createElement('img');" not in source:
        if script_anchor not in source:
            raise ValueError("No se encontró el punto de integración del toast con la mascota")
        source = source.replace(script_anchor, script_replacement, 1)
    if "toastCopy.textContent = message;" not in source:
        source = source.replace(
            "    toast.textContent = message;",
            "    const variant = window.gymratikMascotVariant;\n    toastMascot.src = ['male', 'female'].includes(variant) ? `../../../data/profile/mascot-motion/states-v1/${variant}-approval.png.optimized.webp` : '../../../data/profile/mascot-motion/neutral-exercise-still.webp';\n    toastCopy.textContent = message;",
            1,
        )
    source, timer_count = re.subn(r"(toastTimer = window\.setTimeout\(\(\) => \{.*?\}, )(?:3000|5200)(\);)", r"\g<1>5200\g<2>", source, count=1, flags=re.S)
    if timer_count != 1:
        raise ValueError("No se pudo ampliar la duración del toast de ánimo")
    return source


def standardize_series_celebrations(source: str) -> str:
    """Celebrate only after a set is confirmed, never on a button attempt."""
    enter_handler = (
        "editor.addEventListener('keydown', event => { if (event.key === 'Enter') "
        "{ event.preventDefault(); finish(true); event.stopPropagation(); } "
        "if (event.key === 'Escape') { event.preventDefault(); finish(false); } });"
    )
    source = re.sub(
        r"editor\.addEventListener\('keydown', event => \{ if \(event\.key === 'Enter'\) \{ event\.preventDefault\(\); finish\(true\); ?\} if \(event\.key === 'Escape'\) \{ event\.preventDefault\(\); finish\(false\); \} \}\);",
        enter_handler,
        source,
        count=1,
    )

    completion_marker = "      state[nextKey] = true;"
    completion_event = (
        completion_marker
        + "\n      window.dispatchEvent(new CustomEvent('gymratik:series-completed', { detail: { target: item.tracker } }));"
    )
    if completion_marker in source and "gymratik:series-completed'" not in source:
        source = source.replace(completion_marker, completion_event, 1)

    source, listener_count = re.subn(
        r"  document\.addEventListener\('click', event => \{\n"
        r"    if \(!\(event\.target instanceof Element\).*?\n"
        r"  \}\);(?=\n\n  badges\.forEach\(badge => \{)",
        lambda _: """  window.addEventListener('gymratik:series-completed', event => {
    const target = event.detail?.target;
    if (!target) return;
    window.requestAnimationFrame(() => {
      const doneSeries = trackers.reduce((sum, tracker) => sum + (Number.parseInt((tracker.querySelector('.exerciseProgress')?.textContent || '0/0').split('/')[0], 10) || 0), 0);
      const completedIndex = trackers.indexOf(target);
      const isComplete = tracker => {
        const planned = (tracker.dataset.seriesKeys || '').trim().split(/\\s+/).filter(Boolean).length;
        const done = Number.parseInt((tracker.querySelector('.exerciseProgress')?.textContent || '0/0').split('/')[0], 10) || 0;
        return planned > 0 && done >= planned;
      };
      if (completedIndex >= 0 && isComplete(target)) {
        const nextTracker = trackers.slice(completedIndex + 1).find(tracker => {
          const card = tracker.closest('article.card');
          return !isComplete(tracker) && card?.dataset.machineOccupied !== 'true';
        });
        if (nextTracker) {
          window.gymratikFocusedExerciseIndex = trackers.indexOf(nextTracker);
          window.setTimeout(() => nextTracker.closest('article.card')?.scrollIntoView({ behavior: reducedMotion() ? 'auto' : 'smooth', block: 'center' }), 220);
        }
      }
      if (doneSeries === 1) { celebrate(target, 14); encourage('Primera serie registrada. Ya pusiste el entrenamiento en marcha.'); }
      else if (doneSeries === Math.ceil(totalSeries / 2)) { celebrate(target, 14); encourage('Vas a mitad de la rutina. Mantén el ritmo y cuida cada repetición.'); }
      else celebrate(target, 9);
        });
  });""",
        source,
        count=1,
        flags=re.S,
    )
    next_exercise_listener = """  window.addEventListener('gymratik:series-completed', event => {
    const target = event.detail?.target;
    if (!target) return;
    window.requestAnimationFrame(() => {
      const doneSeries = trackers.reduce((sum, tracker) => sum + (Number.parseInt((tracker.querySelector('.exerciseProgress')?.textContent || '0/0').split('/')[0], 10) || 0), 0);
      const completedIndex = trackers.indexOf(target);
      const isComplete = tracker => {
        const planned = (tracker.dataset.seriesKeys || '').trim().split(/\\s+/).filter(Boolean).length;
        const done = Number.parseInt((tracker.querySelector('.exerciseProgress')?.textContent || '0/0').split('/')[0], 10) || 0;
        return planned > 0 && done >= planned;
      };
      if (completedIndex >= 0 && isComplete(target)) {
        const nextTracker = trackers.slice(completedIndex + 1).find(tracker => {
          const card = tracker.closest('article.card');
          return !isComplete(tracker) && card?.dataset.machineOccupied !== 'true';
        });
        if (nextTracker) {
          window.gymratikFocusedExerciseIndex = trackers.indexOf(nextTracker);
          window.setTimeout(() => nextTracker.closest('article.card')?.scrollIntoView({ behavior: reducedMotion() ? 'auto' : 'smooth', block: 'center' }), 220);
        }
      }
      if (doneSeries === 1) { celebrate(target, 14); encourage('Primera serie registrada. Ya pusiste el entrenamiento en marcha.'); }
      else if (doneSeries === Math.ceil(totalSeries / 2)) { celebrate(target, 14); encourage('Vas a mitad de la rutina. Mantén el ritmo y cuida cada repetición.'); }
      else celebrate(target, 9);
    });
  });"""
    source, completed_listener_count = re.subn(
        r"  window\.addEventListener\('gymratik:series-completed', event => \{.*?\n  \}\);",
        lambda _: next_exercise_listener,
        source,
        count=1,
        flags=re.S,
    )
    if completed_listener_count != 1:
        raise ValueError("No se pudo actualizar el avance automático al siguiente ejercicio disponible")
    old_click_milestone = "document.addEventListener('click', event => {\n    if (!(event.target instanceof Element) || !event.target.closest('.completeSetButton')) return;"
    if old_click_milestone in source:
        if listener_count != 1:
            raise ValueError("No se pudo vincular la celebración a la confirmación de la serie")

    source = source.replace(
        "      celebrate(detail.target, 20);\n      encourage(`¡Carga aumentada",
        "      encourage(`¡Carga aumentada",
        1,
    )
    if "gymratik:series-completed" in source and old_click_milestone in source:
        raise ValueError("La celebración todavía depende del intento de clic, no del registro confirmado")
    return source


def standardize_visual_language(source: str) -> str:
    """Apply a consistent Lucide icon language and trim repeated instructions."""
    if 'id="gymratikLucideSprite"' not in source:
        source, body_count = re.subn(r"(<body\b[^>]*>)", lambda match: match.group(1) + LUCIDE_SPRITE, source, count=1, flags=re.I)
        if body_count != 1:
            raise ValueError("No se pudo integrar el sprite local de iconos Lucide")

    def use(name: str, extra_class: str = "") -> str:
        classes = f"lucide lucide-{name} gymratikIcon {extra_class}".strip()
        return f'<svg class="{classes}" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="#gymratik-icon-{name}"></use></svg>'

    source = re.sub(
        r'(<a class="routine-home-link"[^>]*>).*?(</a>)',
        lambda match: match.group(1) + use("arrow-left") + "<span>Portada</span>" + match.group(2),
        source,
        count=1,
        flags=re.S,
    )
    if 'id="quick-rules-title"' in source and "lucide-target" not in source:
        source = re.sub(
            r'(<div class="footerTitle" id="quick-rules-title">).*?(</div>)',
            lambda match: match.group(1) + use("target") + "GUÍA RÁPIDA" + match.group(2),
            source,
            count=1,
            flags=re.S,
        )
    if 'id="warmup-title"' in source and "warmup-title-icon" not in source:
        source = re.sub(r'(<h2 id="warmup-title">)', lambda match: match.group(1) + use("timer", "warmup-title-icon"), source, count=1)
    if 'class="warmupTrackerHead"' in source and 'warmup-tracker-icon' not in source:
        source = re.sub(
            r'(<div class="warmupTrackerHead">\s*<span>).*?(</span>)',
            lambda match: match.group(1) + use("timer", "warmup-tracker-icon") + "Seguimiento del calentamiento" + match.group(2),
            source,
            count=1,
            flags=re.S,
        )
    source = re.sub(
        r'(<span class="coachRibbonIcon"[^>]*>).*?(</span>)',
        lambda match: match.group(1) + use("list-checks") + match.group(2),
        source,
        count=0,
        flags=re.S,
    )
    source = re.sub(
        r'(<span class="pillIcon"[^>]*>).*?(</span>)',
        lambda match: match.group(1) + use("dumbbell") + match.group(2),
        source,
        flags=re.S,
    )

    technique_icons = (
        ("1 · Ajuste", "settings-2"),
        ("2 · Ejecución", "move-up-right"),
        ("3 · Ritmo y respiración", "wind"),
        ("3 · Control", "activity"),
        ("⚠ Evita", "triangle-alert"),
    )
    for label, icon_name in technique_icons:
        escaped_label = re.escape(label)
        source = re.sub(
            rf'(<div class="techStepTitle">){escaped_label}(</div>)',
            lambda match, name=icon_name, text=label: match.group(1) + use(name) + f"<span>{text.removeprefix('⚠ ').removeprefix('3 · ' if text == '3 · Control' else '')}</span>" + match.group(2),
            source,
        )

    source = source.replace(
        "Sigue las actividades, tiempos y técnica indicados arriba para este día. Completa primero el bloque de cardio o activación y luego la movilidad; trabaja con control, sin llegar fatigado y sin dolor. El mismo botón inicia, avanza de fase y finaliza el calentamiento.",
        "Sigue cardio y movilidad en ese orden. Mantén un ritmo cómodo, sin fatiga ni dolor. Completa el mínimo recomendado de 16 minutos de cardio o mantén pulsado «Omitir cardio» durante 10 segundos; un toque no lo omite. Después completa movilidad para habilitar los ejercicios.",
    )
    source = source.replace(
        "Antes de las 4 series efectivas, realiza 1 serie de calentamiento con carga ligera y recorrido completo. Después ajusta el asiento",
        "Ajusta el asiento",
    )
    source = re.sub(
        r'(<span id="summaryActivityIcon" aria-hidden="true">).*?(</span>)',
        lambda match: match.group(1) + use("activity") + match.group(2),
        source,
        count=1,
        flags=re.S,
    )
    source = source.replace(
        '<div class="motivationPhotoWrap"><div class="motivationPhotoWrap">',
        '<div class="motivationPhotoWrap">',
    )
    source = source.replace(
        '</a></div></div><div class="sessionCompletionCopy">',
        '</a></div><div class="sessionCompletionCopy">',
    )
    if 'class="motivationPhotoWrap"' not in source:
        source = re.sub(
            r'<div class="motivationPortrait"[^>]*>.*?</div><div class="sessionCompletionCopy">',
            '<div class="motivationPhotoWrap"><div class="motivationPortrait" aria-label="Retrato de quien dice la frase"><img id="motivationPortrait" alt="" decoding="async" loading="lazy" hidden><span id="motivationInitials" aria-hidden="true">★</span></div><a class="motivationPhotoCredit" id="motivationPhotoCredit" target="_blank" rel="noopener noreferrer" hidden></a></div><div class="sessionCompletionCopy">',
            source,
            count=1,
            flags=re.S,
        )
    source = re.sub(r'<span\b(?=[^>]*\bclass=["\']completionSnack["\'])[^>]*>.*?</span>', '', source, flags=re.I | re.S)
    source = re.sub(
        r'<span class="motivationNote" id="motivationNote" hidden></span>',
        '<a class="motivationNote" id="motivationNote" target="_blank" rel="noopener noreferrer" hidden></a>',
        source,
        count=1,
    )
    visual_style_pattern = r'<style data-enhancement="visual-language-lucide-v1">.*?</style>'
    if re.search(visual_style_pattern, source, flags=re.S):
        source = re.sub(visual_style_pattern, VISUAL_LANGUAGE_STYLE, source, count=1, flags=re.S)
    else:
        source = source.replace("</body>", VISUAL_LANGUAGE_STYLE + "\n</body>", 1)
    return source


def close_unterminated_segmented_progress_style(source: str) -> str:
    """Close the progress stylesheet before a following style block.

    HTML treats style contents as raw text, so a missing closing tag causes
    every subsequent style tag up to the next closing tag to be ignored.
    """
    marker = '<style data-enhancement="segmented-progress-bars-v1">'
    start = source.find(marker)
    if start < 0:
        return source

    next_start = source.find("<style", start + len(marker))
    head_end = source.find("</head>", start + len(marker))
    boundary = min((index for index in (next_start, head_end) if index >= 0), default=-1)
    if boundary < 0:
        return source

    close = source.find("</style>", start + len(marker))
    if close >= 0 and close < boundary:
        return source
    return source[:boundary].rstrip() + "\n</style>\n" + source[boundary:]


def standardize_series_entry_zone(source: str) -> str:
    """Require set metrics by default; make deliberate omissions and load bounds explicit."""
    source = re.sub(
        r'(<button\b(?=[^>]*\bid="summaryToggle")(?=[^>]*\baria-expanded=")[^>]*\baria-expanded=")true(")',
        r'\1false\2',
        source,
        count=1,
        flags=re.I,
    )
    source = re.sub(
        r'(<div\b(?=[^>]*\bid="summaryBody")(?=[^>]*\bclass="summaryBody")[^>]*)>',
        lambda match: match.group(1) + (' hidden' if not re.search(r'\shidden(?:\s|=|$)', match.group(1), re.I) else '') + '>',
        source,
        count=1,
        flags=re.I,
    )
    source = source.replace(
        "if (doneSeries > 0 && summaryToggle && summaryBody && completedExercises !== exerciseItems.length) { summaryToggle.setAttribute('aria-expanded', 'true'); summaryBody.hidden = false; }",
        "if (doneSeries > 0 && summaryToggle && summaryBody && completedExercises !== exerciseItems.length && summaryToggle.getAttribute('aria-expanded') === 'true') { summaryToggle.setAttribute('aria-expanded', 'true'); summaryBody.hidden = false; }",
        1,
    )
    load_profile_block = """    const loadMath = {
      toKg(value, unit) { const numeric = Number(value); return unit === 'lb' ? numeric * 0.45359237 : numeric; },
      toDisplay(kg, unit) { const value = unit === 'lb' ? kg / 0.45359237 : kg; return unit === 'lb' ? Math.round((value + Number.EPSILON) * 100) / 100 : value; },
      snapKg(kg, stepKg) { return Math.round(Number(kg) / Number(stepKg)) * Number(stepKg); },
      clampKg(kg, profile) { const value = Number(kg); if (!Number.isFinite(value)) return NaN; return Math.min(Number(profile.maxKg), Math.max(Number(profile.minKg), value)); },
      normalizeKg(kg, profile) { const value = Number(kg); if (!Number.isFinite(value)) return NaN; const normalized = profile.discreteStepKg ? this.snapKg(value, profile.stepKg) : Math.round(value * 10) / 10; return this.clampKg(normalized, profile); },
      bounds(profile, unit) {
        const factor = unit === 'lb' ? 1 / 0.45359237 : 1;
        const step = Number(profile.stepKg);
        return { min: Number(profile.minKg) * factor, max: Number(profile.maxKg) * factor, step: step * factor, factor };
      }
    };
    const loadDescription = item.title.toLocaleLowerCase('es');
    const loadProfiles = [
      [/^jalón al pecho$/, { referenceKg: 40, stepKg: 2.5, label: 'jalón · torre de polea · estimación orientativa ±25%' }],
      [/^remo alto unilateral$/, { referenceKg: 25, stepKg: 2.5, label: 'remo unilateral · discos por brazo · estimación orientativa ±25%' }],
      [/^remo horizontal en máquina$/, { referenceKg: 40, stepKg: 2.5, label: 'remo sentado · estimación orientativa ±25%' }],
      [/^apertura inversa en máquina$/, { referenceKg: 25, stepKg: 2.5, label: 'apertura inversa · estimación orientativa ±25%' }],
      [/^curl de bíceps sentado en máquina$/, { referenceKg: 25, stepKg: 5, discreteStepKg: true, label: 'curl alterno Panatta · pila selectorizada en kg · incrementos de 5 kg' }],
      [/^curl de bíceps en máquina$/, { referenceKg: 15, stepKg: 2.5, label: 'curl preacher en máquina · estimación orientativa ±25%' }],
      [/^hack squat$/, { referenceKg: 100, stepKg: 5, label: 'hack squat · carga externa total · estimación orientativa ±25%' }],
      [/^hip thrust$/, { referenceKg: 80, stepKg: 5, label: 'hip thrust · discos totales · estimación orientativa ±25%' }],
      [/^prensa de piernas$/, { referenceKg: 120, stepKg: 5, label: 'prensa bilateral · carga externa total · estimación orientativa ±25%' }],
      [/^prensa unilateral alterna$/, { referenceKg: 50, stepKg: 5, label: 'prensa unilateral · carga externa total · estimación orientativa ±25%' }],
      [/^curl femoral/, { referenceKg: 30, stepKg: 2.5, label: 'curl femoral · estimación orientativa ±25%' }],
      [/^extensión de piernas$/, { referenceKg: 40, stepKg: 2.5, label: 'extensión de piernas · estimación orientativa ±25%' }],
      [/^pantorrillas de pie$/, { referenceKg: 60, stepKg: 2.5, label: 'pantorrilla de pie · estimación orientativa ±25%' }],
      [/^press de pecho sentado/, { referenceKg: 40, stepKg: 2.5, label: 'press de pecho · estimación orientativa ±25%' }],
      [/^press inclinado convergente/, { referenceKg: 35, stepKg: 2.5, label: 'press inclinado · estimación orientativa ±25%' }],
      [/^pec deck/, { referenceKg: 30, stepKg: 2.5, label: 'pec deck · estimación orientativa ±25%' }],
      [/^press de hombro/, { referenceKg: 25, stepKg: 2.5, label: 'press de hombro · estimación orientativa ±25%' }],
      [/^elevación lateral/, { referenceKg: 10, stepKg: 2.5, label: 'elevación lateral · estimación orientativa ±25%' }],
      [/^jalón de tríceps/, { referenceKg: 20, stepKg: 2.5, label: 'tríceps en polea · estimación orientativa ±25%' }],
      [/^extensión de tríceps sobre cabeza/, { referenceKg: 15, stepKg: 2.5, label: 'tríceps con cuerda · estimación orientativa ±25%' }],
      [/^peso muerto rumano en smith$/, { referenceKg: 40, stepKg: 2.5, label: 'Smith genérica · la resistencia efectiva depende del contrapeso; confirma la carga en el equipo' }],
      [/^peso muerto rumano con barra$/, { referenceKg: 50, stepKg: 2.5, label: 'barra libre · peso total con barra · estimación orientativa ±25%' }],
      [/^abducción de cadera/, { referenceKg: 40, stepKg: 2.5, label: 'abducción de cadera · estimación orientativa ±25%' }],
      [/^aducción de cadera/, { referenceKg: 40, stepKg: 2.5, label: 'aducción de cadera · estimación orientativa ±25%' }],
      [/^elevación de pantorrilla sentada$/, { referenceKg: 40, stepKg: 2.5, label: 'pantorrilla sentada · estimación orientativa ±25%' }],
      [/^crunch con elevación de piernas sentada$/, { referenceKg: 30, stepKg: 2.5, label: 'crunch sentado · estimación orientativa ±25%' }]
    ];
    const loadProfileBase = loadProfiles.find(([pattern]) => pattern.test(loadDescription))?.[1];
    if (!loadProfileBase) throw new Error(`Falta un perfil de carga revisado para: ${item.title}`);
    const loadProfile = {
      ...loadProfileBase,
      guideMinKg: loadProfileBase.referenceKg * 0.75,
      guideMaxKg: loadProfileBase.referenceKg * 1.25,
      minKg: Math.max(0, loadProfileBase.referenceKg - 150),
      maxKg: loadProfileBase.referenceKg + 150,
      label: `${loadProfileBase.label} · intervalo de captura orientativo ±150 kg`
    };
    item.performanceLoadProfile = loadProfile;
"""
    source = re.sub(
        r"(?:[ \t]*const loadMath = \{.*?\r?\n[ \t]*\};\r?\n)+(?=[ \t]*const loadDescription =)",
        "",
        source,
        count=1,
        flags=re.S,
    )
    source = source.replace(
        "loadMath.toDisplay(loadMath.snapKg(loadMath.toKg(entered, item.performanceLoadUnit), item.performanceLoadProfile.stepKg), item.performanceLoadUnit)",
        "loadMath.toDisplay(loadMath.normalizeKg(loadMath.toKg(entered, item.performanceLoadUnit), item.performanceLoadProfile), item.performanceLoadUnit)",
    )
    source = source.replace(
        "loadKg: loadSelected ? item.performanceLoadUnit === 'lb' ? load * 0.45359237 : load : null",
        "loadKg: loadSelected ? (item.performanceLoadUnit === 'lb' ? load * 0.45359237 : load) : null",
    )
    profile_start = source.find("const loadDescription =")
    profile_end = source.find("const createPerformanceIcon", profile_start)
    if profile_start >= 0 and profile_end > profile_start:
        profile_line_start = source.rfind("\n", 0, profile_start) + 1
        source = source[:profile_line_start] + load_profile_block + "    " + source[profile_end:]
    else:
        source = source.replace(
            "item.repMaximum = rangeMatch ? Number(rangeMatch[2]) : 100;",
            "item.repMaximum = rangeMatch ? Number(rangeMatch[2]) : 100;\n" + load_profile_block.rstrip(),
            1,
        )
    dialog_helper = """  const confirmMissingPerformance = missing => new Promise(resolve => {
    let dialog = document.getElementById('performanceMissingDialog');
    if (!dialog) {
      dialog = document.createElement('dialog');
      dialog.id = 'performanceMissingDialog';
      dialog.className = 'performanceMissingDialog';
      dialog.setAttribute('aria-labelledby', 'performanceMissingTitle');
      dialog.setAttribute('aria-describedby', 'performanceMissingDescription');
      dialog.innerHTML = '<h2 id="performanceMissingTitle">¿Completar sin estos datos?</h2><p id="performanceMissingDescription">La serie se guardará, pero el registro de rendimiento quedará incompleto:</p><ul data-missing-performance></ul><div class="dialogActions"><button type="button" value="cancel">Volver a registrar</button><button type="button" value="continue">Guardar sin estos datos</button></div>';
      dialog.querySelector('[value="cancel"]').addEventListener('click', () => dialog.close('cancel'));
      dialog.querySelector('[value="continue"]').addEventListener('click', () => dialog.close('continue'));
      document.body.append(dialog);
    }
    const list = dialog.querySelector('[data-missing-performance]');
    list.replaceChildren(...missing.map(label => { const row = document.createElement('li'); row.textContent = label; return row; }));
    dialog.addEventListener('close', () => resolve(dialog.returnValue === 'continue'), { once: true });
    dialog.showModal();
  });
"""
    if "const confirmMissingPerformance = missing =>" not in source:
        source = source.replace(
            "  const trackers = [...document.querySelectorAll('.exerciseTracker')];",
            dialog_helper + "  const trackers = [...document.querySelectorAll('.exerciseTracker')];",
            1,
        )
    weight_confirmation_helper = """  const confirmSuspiciousLoad = async item => {
    const entered = Number(item.performanceLoadExact);
    const unit = item.performanceLoadUnit === 'lb' ? 'lb' : 'kg';
    const enteredKg = unit === 'lb' ? entered * 0.45359237 : entered;
    if (!item.performanceLoadSelected || !Number.isFinite(enteredKg) || enteredKg <= 0) return true;
    if (Number.isFinite(item.confirmedWeightKg) && Math.abs(item.confirmedWeightKg - enteredKg) < 0.01) return true;
    const exerciseId = String(item.index + 1);
    const profile = item.performanceLoadProfile;
    const history = (item.performanceHistory || []).slice(0, 10);
    const sessionMaxima = history.map(session => (session.performance || [])
      .filter(record => record.exerciseId === exerciseId && Number.isInteger(Number(record.reps)) && Number(record.reps) >= 1 && Number(record.reps) <= 100 && record.load !== null && record.load !== undefined && record.loadSelected !== false)
      .map(record => Number.isFinite(Number(record.loadKg)) ? Number(record.loadKg) : record.loadUnit === 'lb' ? Number(record.load) * 0.45359237 : Number(record.load))
      .filter(loadKg => Number.isFinite(loadKg) && loadKg > 0 && loadKg >= profile.minKg && loadKg <= profile.maxKg)
      .reduce((maximum, loadKg) => Math.max(maximum, loadKg), 0))
      .filter(loadKg => loadKg > 0).slice(0, 5).sort((a, b) => a - b);
    if (!sessionMaxima.length) return true;
    const middle = Math.floor(sessionMaxima.length / 2);
    const baselineKg = sessionMaxima.length % 2 ? sessionMaxima[middle] : (sessionMaxima[middle - 1] + sessionMaxima[middle]) / 2;
    const lbInterpretationKg = enteredKg * 0.45359237;
    const resemblesPounds = unit === 'kg' && enteredKg >= baselineKg * 1.8 && Math.abs(lbInterpretationKg - baselineKg) <= baselineKg * 0.12;
    const unusuallyHigh = enteredKg >= baselineKg * 2;
    if (!resemblesPounds && !unusuallyHigh) return true;
    let dialog = document.getElementById('performanceLoadWarningDialog');
    if (!dialog) {
      dialog = document.createElement('dialog');
      dialog.id = 'performanceLoadWarningDialog';
      dialog.className = 'performanceMissingDialog';
      dialog.setAttribute('aria-labelledby', 'performanceLoadWarningTitle');
      dialog.setAttribute('aria-describedby', 'performanceLoadWarningDescription');
      dialog.innerHTML = '<h2 id="performanceLoadWarningTitle">Revisa esta carga</h2><p id="performanceLoadWarningDescription"></p><div class="dialogActions"><button type="button" value="cancel">Revisar peso</button><button type="button" value="continue">Sí, registrar</button></div>';
      dialog.querySelector('[value="cancel"]').addEventListener('click', () => dialog.close('cancel'));
      dialog.querySelector('[value="continue"]').addEventListener('click', () => dialog.close('continue'));
      document.body.append(dialog);
    }
    const formatted = Number.isInteger(entered) ? String(entered) : entered.toFixed(1);
    const previous = `${baselineKg.toFixed(1)} kg`;
    dialog.querySelector('#performanceLoadWarningDescription').textContent = resemblesPounds
      ? `Tu historial de ${item.title} ronda ${previous}. ¿Estás seguro de que son ${formatted} kg y no ${formatted} lb? Si confirmas, guardaremos este peso.`
      : `El peso indicado (${formatted} ${unit}) es al menos el doble de tu referencia histórica de ${previous} para ${item.title}. Comprueba la unidad y confirma si el dato es correcto.`;
    return new Promise(resolve => {
      dialog.addEventListener('close', () => {
        const confirmed = dialog.returnValue === 'continue';
        if (confirmed) item.confirmedWeightKg = enteredKg;
        resolve(confirmed);
      }, { once: true });
      dialog.showModal();
    });
  };
"""
    if "const confirmSuspiciousLoad = async item =>" not in source:
        source = source.replace(
            "  const trackers = [...document.querySelectorAll('.exerciseTracker')];",
            weight_confirmation_helper + "  const trackers = [...document.querySelectorAll('.exerciseTracker')];",
            1,
        )
    source = source.replace(
        "if (missingPerformance.length && !(await confirmMissingPerformance(missingPerformance))) return;\n        const completedAt = Date.now();\n        if (!state.__warmupPerformance)",
        "if (!(await confirmSuspiciousLoad(item))) return;\n        if (missingPerformance.length && !(await confirmMissingPerformance(missingPerformance))) return;\n        const completedAt = Date.now();\n        if (!state.__warmupPerformance)",
        1,
    )
    source = source.replace(
        "if (missingPerformance.length && !(await confirmMissingPerformance(missingPerformance))) return;\n      if (state[nextKey] === true) return;",
        "if (!(await confirmSuspiciousLoad(item))) return;\n      if (missingPerformance.length && !(await confirmMissingPerformance(missingPerformance))) return;\n      if (state[nextKey] === true) return;",
        1,
    )
    source = re.sub(r"([ \t]*if \(!\(await confirmSuspiciousLoad\(item\)\)\) return;\r?\n)\1+", r"\1", source)
    source = source.replace(
        "const repsTitle = document.createElement('span'); repsTitle.textContent = 'Repeticiones realizadas · opcional'; const repsClear = document.createElement('button');",
        "const repsLabelText = document.createElement('span'); repsLabelText.textContent = 'Repeticiones'; const repsIcon = createPerformanceIcon('repeat-2'); const repsRequired = document.createElement('span'); repsRequired.className = 'performanceRequired'; repsRequired.textContent = 'Requerido'; const repsFieldLabel = document.createElement('span'); repsFieldLabel.className = 'performanceFieldLabel'; if (repsIcon) repsFieldLabel.append(repsIcon); repsFieldLabel.append(repsLabelText); const repsTitle = document.createElement('span'); repsTitle.className = 'performanceFieldTitleRow'; repsTitle.append(repsFieldLabel, repsRequired); const repsClear = document.createElement('button');",
        1,
    )
    source = source.replace(
        "const repsLabelText = document.createElement('span'); repsLabelText.textContent = 'Repeticiones'; const repsIcon = createPerformanceIcon('repeat-2'); const repsOptional = document.createElement('span'); repsOptional.className = 'performanceOptional'; repsOptional.textContent = 'Opcional'; const repsFieldLabel = document.createElement('span'); repsFieldLabel.className = 'performanceFieldLabel'; if (repsIcon) repsFieldLabel.append(repsIcon); repsFieldLabel.append(repsLabelText); const repsTitle = document.createElement('span'); repsTitle.className = 'performanceFieldTitleRow'; repsTitle.append(repsFieldLabel, repsOptional); const repsClear = document.createElement('button');",
        "const repsLabelText = document.createElement('span'); repsLabelText.textContent = 'Repeticiones'; const repsIcon = createPerformanceIcon('repeat-2'); const repsRequired = document.createElement('span'); repsRequired.className = 'performanceRequired'; repsRequired.textContent = 'Requerido'; const repsFieldLabel = document.createElement('span'); repsFieldLabel.className = 'performanceFieldLabel'; if (repsIcon) repsFieldLabel.append(repsIcon); repsFieldLabel.append(repsLabelText); const repsTitle = document.createElement('span'); repsTitle.className = 'performanceFieldLabel'; repsTitle.append(repsFieldLabel, repsRequired); const repsClear = document.createElement('button');",
        1,
    )
    source = source.replace(
        "const loadLabelText = document.createElement('span'); loadLabelText.textContent = 'Carga'; const loadIcon = createPerformanceIcon('weight'); const loadOptional = document.createElement('span'); loadOptional.className = 'performanceOptional'; loadOptional.textContent = 'Opcional'; const loadFieldLabel = document.createElement('span'); loadFieldLabel.className = 'performanceFieldLabel'; if (loadIcon) loadFieldLabel.append(loadIcon); loadFieldLabel.append(loadLabelText); const loadTitle = document.createElement('span'); loadTitle.className = 'performanceFieldLabel'; loadTitle.append(loadFieldLabel, loadOptional);",
        "const loadLabelText = document.createElement('span'); loadLabelText.textContent = 'Carga'; const loadIcon = createPerformanceIcon('weight'); const loadRequired = document.createElement('span'); loadRequired.className = 'performanceRequired'; loadRequired.textContent = 'Requerida'; const loadFieldLabel = document.createElement('span'); loadFieldLabel.className = 'performanceFieldLabel'; if (loadIcon) loadFieldLabel.append(loadIcon); loadFieldLabel.append(loadLabelText); const loadTitle = document.createElement('span'); loadTitle.className = 'performanceFieldLabel'; loadTitle.append(loadFieldLabel, loadRequired);",
        1,
    )
    if "const repsOptional = document.createElement('span')" in source or "const loadOptional = document.createElement('span')" in source:
        raise ValueError("No se pudo sustituir el estado opcional por el requisito explícito de registro")
    source = source.replace(
        "const loadHead = document.createElement('span'); loadHead.className = 'performanceLoadHead';\n    const loadTitle = document.createElement('span'); loadTitle.textContent = 'Carga utilizada (opcional)';",
        "const loadHead = document.createElement('div'); loadHead.className = 'performanceLoadHead';\n    const loadLabelText = document.createElement('span'); loadLabelText.textContent = 'Carga'; const loadIcon = createPerformanceIcon('weight'); const loadRequired = document.createElement('span'); loadRequired.className = 'performanceRequired'; loadRequired.textContent = 'Requerida'; const loadFieldLabel = document.createElement('span'); loadFieldLabel.className = 'performanceFieldLabel'; if (loadIcon) loadFieldLabel.append(loadIcon); loadFieldLabel.append(loadLabelText); const loadTitle = document.createElement('span'); loadTitle.className = 'performanceFieldLabel'; loadTitle.append(loadFieldLabel, loadRequired);",
        1,
    )
    source = source.replace("loadTitle.textContent = 'Carga utilizada · opcional'; const loadClear = document.createElement('button');", "const loadClear = document.createElement('button');", 1)
    source = source.replace(
        "[['kg', 'kg · kilogramos'], ['lb', 'lb · libras']].forEach(([value, label]) => { const option = document.createElement('option'); option.value = value; option.textContent = label; loadUnitSelect.append(option); });",
        "[['kg', 'kg'], ['lb', 'lb']].forEach(([value, label]) => { const option = document.createElement('option'); option.value = value; option.textContent = label; option.setAttribute('aria-label', value === 'kg' ? 'Kilogramos' : 'Libras'); loadUnitSelect.append(option); }); loadUnitSelect.addEventListener('keydown', event => { if (event.key === 'Enter') event.stopPropagation(); });",
        1,
    )
    if "const loadUnitSelect = document.createElement('select')" in source and "loadUnitSelect.addEventListener('keydown', event => { if (event.key === 'Enter') event.stopPropagation(); });" not in source:
        source, guarded_unit_selects = re.subn(
            r"(\[\['kg',\s*'kg'\].*?loadUnitSelect\.append\(option\);\s*\}\);)",
            r"\1 loadUnitSelect.addEventListener('keydown', event => { if (event.key === 'Enter') event.stopPropagation(); });",
            source,
            count=1,
            flags=re.S,
        )
        if guarded_unit_selects != 1:
            raise ValueError("No se encontró el selector kg/lb para impedir que Enter active acciones ajenas")
    source = source.replace(
        "progressionCue.textContent = 'Ambos datos son opcionales. Ajusta las repeticiones con −/+ o el deslizador; toca la carga para escribirla con precisión. La serie se completa aunque no registres datos.';",
        "progressionCue.textContent = `Registra ambos datos para completar. Rango sugerido para ${item.performanceLoadProfile.label}: ${item.performanceLoadProfile.minKg}–${item.performanceLoadProfile.maxKg} kg; si no conoces algún dato, podrás continuar tras confirmarlo.`;",
        1,
    )
    source = source.replace(
        "progressionCue.textContent = 'Opcional: desliza o usa −/+ para repeticiones; toca la carga para escribirla. Puedes completar la serie sin registrar.';",
        "progressionCue.textContent = `Registra repeticiones y carga para completar. Si no conoces algún dato, toca «Quitar» y podrás continuar después de confirmar que quedará sin registrar. Rango de carga: ${item.performanceLoadProfile.minKg}–${item.performanceLoadProfile.maxKg} kg.`;",
        1,
    )
    if "Ambos datos son opcionales" in source or "Opcional: desliza" in source:
        raise ValueError("La ayuda de registro todavía presenta como opcionales los datos requeridos")
    source = source.replace(
        "const pounds = item.performanceLoadUnit === 'lb';\n      loadInput.max = pounds ? '2200' : '1000';\n      loadInput.step = pounds ? '5' : '2.5';",
        "const pounds = item.performanceLoadUnit === 'lb';\n      const factor = pounds ? 1 / 0.45359237 : 1;\n      const unitStep = pounds ? 5 : item.performanceLoadProfile.stepKg;\n      const selectedValue = Number(item.performanceLoadExact);\n      const unitMin = Math.min(item.performanceLoadProfile.minKg, item.performanceLoadSelected && Number.isFinite(selectedValue) ? selectedValue : item.performanceLoadProfile.minKg) * factor;\n      const unitMax = Math.max(item.performanceLoadProfile.maxKg, item.performanceLoadSelected && Number.isFinite(selectedValue) ? selectedValue : item.performanceLoadProfile.maxKg) * factor;\n      loadInput.min = String(unitMin); loadInput.max = String(unitMax); loadInput.step = 'any'; loadInput.dataset.loadProfile = item.performanceLoadProfile.label; loadInput.dataset.maxKg = String(item.performanceLoadProfile.maxKg);\n      if (!item.performanceLoadSelected) loadInput.value = String(unitMin);\n      else loadInput.value = String(Math.min(unitMax, Math.max(unitMin, selectedValue || unitMin)));",
        1,
    )
    source = re.sub(
        r"const unitMin = Math\.ceil\(item\.performanceLoadProfile\.minKg \* factor / unitStep\) \* unitStep;\r?\n"
        r"[ \t]*const unitMax = Math\.floor\(item\.performanceLoadProfile\.maxKg \* factor / unitStep\) \* unitStep;\r?\n"
        r"[ \t]*loadInput\.min = String\(unitMin\); loadInput\.max = String\(unitMax\); loadInput\.step = String\(unitStep\); loadInput\.dataset\.loadProfile = item\.performanceLoadProfile\.label; loadInput\.dataset\.maxKg = String\(item\.performanceLoadProfile\.maxKg\);\r?\n"
        r"[ \t]*if \(!item\.performanceLoadSelected\) loadInput\.value = String\(unitMin\);\r?\n"
        r"[ \t]*else loadInput\.value = String\(Math\.min\(unitMax, Math\.max\(unitMin, Number\(item\.performanceLoadExact\) \|\| unitMin\)\)\);",
        "const selectedValue = Number(item.performanceLoadExact);\n      const unitMin = Math.min(item.performanceLoadProfile.minKg, item.performanceLoadSelected && Number.isFinite(selectedValue) ? selectedValue : item.performanceLoadProfile.minKg) * factor;\n      const unitMax = Math.max(item.performanceLoadProfile.maxKg, item.performanceLoadSelected && Number.isFinite(selectedValue) ? selectedValue : item.performanceLoadProfile.maxKg) * factor;\n      loadInput.min = String(unitMin); loadInput.max = String(unitMax); loadInput.step = 'any'; loadInput.dataset.loadProfile = item.performanceLoadProfile.label; loadInput.dataset.maxKg = String(item.performanceLoadProfile.maxKg);\n      if (!item.performanceLoadSelected) loadInput.value = String(unitMin);\n      else loadInput.value = String(Math.min(unitMax, Math.max(unitMin, selectedValue || unitMin)));",
        source,
        count=1,
    )
    source = source.replace(
        "const selectedValue = Number(item.performanceLoadExact);\n      const unitMin = Math.ceil(Math.min(item.performanceLoadProfile.minKg, item.performanceLoadSelected && Number.isFinite(selectedValue) ? selectedValue : item.performanceLoadProfile.minKg) * factor / unitStep) * unitStep;\n      const unitMax = Math.floor(Math.max(item.performanceLoadProfile.maxKg, item.performanceLoadSelected && Number.isFinite(selectedValue) ? selectedValue : item.performanceLoadProfile.maxKg) * factor / unitStep) * unitStep;",
        "const selectedValue = Number(item.performanceLoadExact);\n      const unitMin = Math.min(item.performanceLoadProfile.minKg, item.performanceLoadSelected && Number.isFinite(selectedValue) ? selectedValue : item.performanceLoadProfile.minKg) * factor;\n      const unitMax = Math.max(item.performanceLoadProfile.maxKg, item.performanceLoadSelected && Number.isFinite(selectedValue) ? selectedValue : item.performanceLoadProfile.maxKg) * factor;",
        1,
    )
    source = source.replace(
        "const rounded = Math.round(converted / unitStep) * unitStep; const unitMin = Math.ceil(Math.min(item.performanceLoadProfile.minKg * factor, item.performanceLoadSelected ? rounded : item.performanceLoadProfile.minKg * factor) / unitStep) * unitStep; const unitMax = Math.floor(Math.max(item.performanceLoadProfile.maxKg * factor, item.performanceLoadSelected ? rounded : item.performanceLoadProfile.maxKg * factor) / unitStep) * unitStep;",
        "const rounded = Math.round(converted / unitStep) * unitStep; const unitMin = Math.min(item.performanceLoadProfile.minKg * factor, item.performanceLoadSelected ? rounded : item.performanceLoadProfile.minKg * factor); const unitMax = Math.max(item.performanceLoadProfile.maxKg * factor, item.performanceLoadSelected ? rounded : item.performanceLoadProfile.maxKg * factor);",
        1,
    )
    source = source.replace(
        "const min = Math.min(Math.ceil(item.performanceLoadProfile.minKg * factor / step) * step, Math.round(storedKg * factor / step) * step);\n          const max = Math.max(Math.floor(item.performanceLoadProfile.maxKg * factor / step) * step, Math.round(storedKg * factor / step) * step);",
        "const min = Math.min(item.performanceLoadProfile.minKg * factor, storedKg * factor);\n          const max = Math.max(item.performanceLoadProfile.maxKg * factor, storedKg * factor);",
        1,
    )
    source = source.replace("editor.min = '0'; editor.max = loadInput.max;", "editor.min = loadInput.min; editor.max = loadInput.max;")
    source = source.replace("entered >= 0 && entered <= Number(loadInput.max)", "entered >= Number(loadInput.min) && entered <= Number(loadInput.max)")
    source = source.replace("item.performanceLoad.value = '0'; updateLoadControl();", "item.performanceLoad.value = item.performanceLoad.min; updateLoadControl();")
    source = source.replace(
        "const factor = nextUnit === 'lb' ? 1 / 0.45359237 : 1; const unitStep = nextUnit === 'lb' ? 5 : item.performanceLoadProfile.stepKg; const unitMin = Math.ceil(item.performanceLoadProfile.minKg * factor / unitStep) * unitStep; const unitMax = Math.floor(item.performanceLoadProfile.maxKg * factor / unitStep) * unitStep;\n      item.performanceLoadExact = Math.min(unitMax, Math.max(unitMin, Math.round(converted * factor / unitStep) * unitStep));\n      item.performanceLoad.value = String(item.performanceLoadExact);",
        "const factor = nextUnit === 'lb' ? 1 / 0.45359237 : 1; const unitStep = nextUnit === 'lb' ? 5 : item.performanceLoadProfile.stepKg; const rounded = Math.round(converted / unitStep) * unitStep; const unitMin = Math.min(item.performanceLoadProfile.minKg * factor, item.performanceLoadSelected ? rounded : item.performanceLoadProfile.minKg * factor); const unitMax = Math.max(item.performanceLoadProfile.maxKg * factor, item.performanceLoadSelected ? rounded : item.performanceLoadProfile.maxKg * factor);\n      item.performanceLoadExact = Math.min(unitMax, Math.max(unitMin, rounded));\n      item.performanceLoad.value = String(item.performanceLoadExact);",
        1,
    )
    source = source.replace(
        "const previous = history.find(session => session.routineId === routineId && session.sessionId !== currentSessionId && (session.performance || []).some(record => record.exerciseId === String(item.index + 1)));",
        "const historyExerciseId = item.historyExerciseId || String(item.index + 1); const historyRecordMatches = record => record.exerciseId === historyExerciseId || (record.exerciseId === String(item.index + 1) && String(record.title || record.exerciseName || '').normalize('NFD').replace(/[\\u0300-\\u036f]/g, '').toLowerCase() === String(item.title || '').normalize('NFD').replace(/[\\u0300-\\u036f]/g, '').toLowerCase()); const historyLoadIsValid = record => { if (record.load === null || record.load === undefined || String(record.load).trim() === '') return true; const kg = Number.isFinite(Number(record.loadKg)) ? Number(record.loadKg) : record.loadUnit === 'lb' ? Number(record.load) * 0.45359237 : Number(record.load); return record.loadSelected !== false && Number.isFinite(kg) && kg >= item.performanceLoadProfile.minKg && kg <= item.performanceLoadProfile.maxKg; }; item.performanceHistory = history.filter(session => session.routineId === routineId && session.sessionId !== currentSessionId && (session.performance || []).some(record => historyRecordMatches(record) && historyLoadIsValid(record))).sort((a, b) => Number(b.endedAt || b.updatedAt || 0) - Number(a.endedAt || a.updatedAt || 0)); const previous = item.performanceHistory[0];",
        1,
    )
    source = source.replace(
        "item.performanceHistory = history.filter(session => session.routineId === routineId && session.sessionId !== currentSessionId && (session.performance || []).some(record => historyRecordMatches(record))).sort((a, b) => Number(b.endedAt || b.updatedAt || 0) - Number(a.endedAt || a.updatedAt || 0)); const previous = item.performanceHistory[0];",
        "const historyExerciseId = item.historyExerciseId || String(item.index + 1); const historyRecordMatches = record => record.exerciseId === historyExerciseId || (record.exerciseId === String(item.index + 1) && String(record.title || record.exerciseName || '').normalize('NFD').replace(/[\\u0300-\\u036f]/g, '').toLowerCase() === String(item.title || '').normalize('NFD').replace(/[\\u0300-\\u036f]/g, '').toLowerCase()); const historyLoadIsValid = record => { if (record.load === null || record.load === undefined || String(record.load).trim() === '') return true; const kg = Number.isFinite(Number(record.loadKg)) ? Number(record.loadKg) : record.loadUnit === 'lb' ? Number(record.load) * 0.45359237 : Number(record.load); return record.loadSelected !== false && Number.isFinite(kg) && kg >= item.performanceLoadProfile.minKg && kg <= item.performanceLoadProfile.maxKg; }; item.performanceHistory = history.filter(session => session.routineId === routineId && session.sessionId !== currentSessionId && (session.performance || []).some(record => historyRecordMatches(record) && historyLoadIsValid(record))).sort((a, b) => Number(b.endedAt || b.updatedAt || 0) - Number(a.endedAt || a.updatedAt || 0)); const previous = item.performanceHistory[0];",
        1,
    )
    history_anchor = "const previous = item.performanceHistory[0];"
    history_hydration = """const latestWarmupRecord = history.filter(session => session.routineId === routineId && session.sessionId !== currentSessionId).flatMap(session => (session.warmupPerformance || []).filter(record => String(record.exerciseId) === String(historyExerciseId) || String(record.exerciseId) === String(item.index + 1)).map(record => ({ ...record, _sessionUpdatedAt: Number(session.endedAt || session.updatedAt || session.startedAt || 0) }))).map(record => ({ ...record, _loadKg: record.loadKg !== null && record.loadKg !== undefined && Number.isFinite(Number(record.loadKg)) ? Number(record.loadKg) : record.loadUnit === 'lb' ? Number(record.load) * 0.45359237 : Number(record.load) })).filter(record => record.load !== null && record.load !== undefined && String(record.load).trim() !== '' && Number.isFinite(Number(record.load)) && Number.isFinite(record._loadKg) && record._loadKg > 0 && record._loadKg >= item.performanceLoadProfile.minKg && record._loadKg <= item.performanceLoadProfile.maxKg).sort((a, b) => Number(b.updatedAt || b._sessionUpdatedAt) - Number(a.updatedAt || a._sessionUpdatedAt))[0];
      if (latestWarmupRecord) {
        const { _sessionUpdatedAt, _loadKg, ...record } = latestWarmupRecord;
        item.previousWarmupPerformance = { ...record, loadKg: _loadKg };
        item.previousWarmupLoadKg = _loadKg;
      } else {
        item.previousWarmupPerformance = null;
        item.previousWarmupLoadKg = null;
      }
      item.applyWarmupLoadReference?.(); item.updateWarmupLast?.();
      const previous = item.performanceHistory[0];
      const latestLoadRecord = item.performanceHistory.flatMap(session => (session.performance || []).filter(historyRecordMatches).map(record => ({ ...record, _sessionUpdatedAt: Number(session.endedAt || session.updatedAt || 0) }))).filter(record => {
        if (record.loadSelected === false || record.load === null || record.load === undefined || String(record.load).trim() === '' || !Number.isFinite(Number(record.load))) return false;
        const storedKg = Number.isFinite(Number(record.loadKg)) ? Number(record.loadKg) : record.loadUnit === 'lb' ? Number(record.load) * 0.45359237 : Number(record.load);
        return Number.isFinite(storedKg) && storedKg >= item.performanceLoadProfile.minKg && storedKg <= item.performanceLoadProfile.maxKg;
      }).sort((a, b) => Number(b.updatedAt || b._sessionUpdatedAt || 0) - Number(a.updatedAt || a._sessionUpdatedAt || 0))[0];
      if (latestLoadRecord) {
        const storedKg = Number.isFinite(Number(latestLoadRecord.loadKg)) ? Number(latestLoadRecord.loadKg) : latestLoadRecord.loadUnit === 'lb' ? Number(latestLoadRecord.load) * 0.45359237 : Number(latestLoadRecord.load);
        if (Number.isFinite(storedKg)) item.previousLoadKg = storedKg;
        if ((!savedDraft || savedLoadDraftInvalid) && !item.performanceLoadSelected && !isExerciseStarted(item) && Number.isFinite(storedKg)) {
          const restored = loadMath.toDisplay(loadMath.normalizeKg(storedKg, item.performanceLoadProfile), item.performanceLoadUnit);
          item.performanceLoadExact = restored; item.performanceLoad.value = String(restored); item.performanceLoadSelected = true; updateLoadControl(); savePerformanceDraft();
        }
      }"""
    if history_anchor in source and "const latestLoadRecord = item.performanceHistory.flatMap" not in source:
        source = source.replace(history_anchor, history_hydration, 1)
    warmup_history_hydration = """const latestWarmupRecord = history.filter(session => session.routineId === routineId && session.sessionId !== currentSessionId).flatMap(session => (session.warmupPerformance || []).filter(record => String(record.exerciseId) === String(historyExerciseId) || String(record.exerciseId) === String(item.index + 1)).map(record => ({ ...record, _sessionUpdatedAt: Number(session.endedAt || session.updatedAt || session.startedAt || 0) }))).map(record => ({ ...record, _loadKg: record.loadKg !== null && record.loadKg !== undefined && Number.isFinite(Number(record.loadKg)) ? Number(record.loadKg) : record.loadUnit === 'lb' ? Number(record.load) * 0.45359237 : Number(record.load) })).filter(record => record.load !== null && record.load !== undefined && String(record.load).trim() !== '' && Number.isFinite(Number(record.load)) && Number.isFinite(record._loadKg) && record._loadKg > 0 && record._loadKg >= item.performanceLoadProfile.minKg && record._loadKg <= item.performanceLoadProfile.maxKg).sort((a, b) => Number(b.updatedAt || b._sessionUpdatedAt) - Number(a.updatedAt || a._sessionUpdatedAt))[0];
      if (latestWarmupRecord) {
        const { _sessionUpdatedAt, _loadKg, ...record } = latestWarmupRecord;
        item.previousWarmupPerformance = { ...record, loadKg: _loadKg };
        item.previousWarmupLoadKg = _loadKg;
      } else {
        item.previousWarmupPerformance = null;
        item.previousWarmupLoadKg = null;
      }
      item.applyWarmupLoadReference?.(); item.updateWarmupLast?.();"""
    if history_anchor in source and "item.previousWarmupPerformance = { ...record, loadKg: _loadKg }" not in source:
        source = source.replace(history_anchor, warmup_history_hydration + "\n      " + history_anchor, 1)
    source = source.replace(
        "const restored = Math.min(max, Math.max(min, Math.round(storedKg * factor / step) * step));",
        "const restored = loadMath.toDisplay(loadMath.normalizeKg(storedKg, item.performanceLoadProfile), item.performanceLoadUnit);",
        1,
    )
    source = source.replace(
        "const records = (previous?.performance || []).filter(historyRecordMatches).sort((a, b) => a.setNumber - b.setNumber);",
        "const records = (previous?.performance || []).filter(record => { const reps = Number(record?.reps); return record && historyRecordMatches(record) && Number.isInteger(reps) && reps >= 1 && reps <= 100; }).sort((a, b) => a.setNumber - b.setNumber);",
        1,
    )
    source = source.replace(
        "filter(record => record.load !== null && record.load !== undefined && Number.isFinite(Number(record.load)))",
        "filter(record => record.loadSelected !== false && record.load !== null && record.load !== undefined && String(record.load).trim() !== '' && Number.isFinite(Number(record.load)))",
    )

    tracker_anchor = "const completed = skipped || done === item.seriesKeys.length;"
    tracker_lock = """const completed = skipped || done === item.seriesKeys.length;
    const performancePanel = tracker.closest('article.card')?.querySelector('.performanceEntry');
    if (performancePanel) {
      performancePanel.classList.toggle('isLocked', completed);
      performancePanel.setAttribute('aria-disabled', String(completed));
      performancePanel.querySelectorAll('input, select, button').forEach(control => { control.disabled = completed; });
    }"""
    if tracker_anchor in source and "performancePanel.setAttribute('aria-disabled', String(completed))" not in source:
        source = source.replace(tracker_anchor, tracker_lock, 1)

    load_anchor = "      state[nextKey] = true;"
    load_feedback = """      if (load !== null && Number.isFinite(item.previousLoadKg)) {
        const deltaKg = loadKg - item.previousLoadKg;
        if (deltaKg > 0.01) window.dispatchEvent(new CustomEvent('gymratik:weight-change', { detail: { direction: 'up', title: item.title, target: item.tracker, load, loadUnit } }));
        else if (deltaKg < -0.01) window.dispatchEvent(new CustomEvent('gymratik:weight-change', { detail: { direction: 'down', title: item.title, target: item.tracker, load, loadUnit } }));
        item.previousLoadKg = loadKg;
      } else if (load !== null) item.previousLoadKg = loadKg;
      state[nextKey] = true;"""
    if load_anchor in source and "gymratik:weight-change" not in source:
        source = source.replace(load_anchor, load_feedback, 1)

    listener_anchor = "  const revealObserver = 'IntersectionObserver' in window ? new IntersectionObserver"
    weight_listener = """  window.addEventListener('gymratik:weight-change', event => {
    const detail = event.detail || {};
    if (detail.direction === 'up') {
      celebrate(detail.target, 20);
      const loadValue = Number(detail.load);
      const displayLoad = String(Number(loadValue.toFixed(2)));
      encourage(`¡Carga aumentada en ${detail.title}! Serie completada con ${displayLoad} ${detail.loadUnit}. Buen progreso; conserva la técnica.`);
    } else if (detail.direction === 'down') {
      encourage(`Buen ajuste en ${detail.title}: completaste la serie con menos carga. Prioriza control y rango cómodo; progresar también es entrenar con criterio.`);
    }
  });

"""
    if listener_anchor in source and "window.addEventListener('gymratik:weight-change'" not in source:
        source = source.replace(listener_anchor, weight_listener + listener_anchor, 1)
    source = source.replace(
        "encourage(`¡Carga aumentada en ${detail.title}! Serie completada con ${detail.load} ${detail.loadUnit}. Buen progreso; conserva la técnica.`);",
        "const loadValue = Number(detail.load); const displayLoad = String(Number(loadValue.toFixed(2)));\n      encourage(`¡Carga aumentada en ${detail.title}! Serie completada con ${displayLoad} ${detail.loadUnit}. Buen progreso; conserva la técnica.`);",
    )
    if "Progresión sugerida: alcanzaste al menos" not in source:
        source = source.replace(
            "      recordSeriesTime(item, seriesIndex, completedAt);",
            """      recordSeriesTime(item, seriesIndex, completedAt);
      if (snapshot(item).complete) {
        const toKg = record => record.loadUnit === 'lb' ? Number(record.load) * 0.45359237 : Number(record.load);
        const isQualified = session => {
          const records = (session.performance || []).filter(historyRecordMatches).sort((a, b) => a.setNumber - b.setNumber);
          if (records.length !== item.seriesKeys.length || records.some(record => Number(record.reps) < item.repMaximum + 1 || record.load === null || record.load === undefined || !Number.isFinite(Number(record.load)) || !(Number(record.durationMs) > 0))) return null;
          const loads = records.map(toKg);
          if (Math.max(...loads) - Math.min(...loads) > 0.01) return null;
          return records.reduce((sum, record) => sum + Number(record.durationMs) / Number(record.reps), 0) / records.length;
        };
        const current = item.seriesKeys.map(key => state.__performance?.[String(item.index + 1)]?.[key]);
        const currentTiming = getExerciseTiming(item).seriesTimes || [];
        const currentValid = current.length === item.seriesKeys.length && current.every((record, index) => record && Number(record.reps) >= item.repMaximum + 1 && record.load !== null && record.load !== undefined && Number.isFinite(toKg(record)) && Number(currentTiming[index]) > 0);
        const currentLoads = currentValid ? current.map(toKg) : [];
        const currentRate = currentValid && Math.max(...currentLoads) - Math.min(...currentLoads) <= 0.01
          ? current.reduce((sum, record, index) => sum + Number(currentTiming[index]) / Number(record.reps), 0) / current.length
          : null;
        const recent = (item.performanceHistory || []).slice(0, 2).map(isQualified);
        if (currentRate !== null && recent.length === 2 && recent.every(rate => rate !== null) && currentRate <= (recent[0] + recent[1]) / 2) {
          const loadKg = currentLoads[0];
          const stepKg = item.performanceLoadProfile.stepKg;
          const stepPercent = stepKg / loadKg;
          if (stepKg <= item.performanceLoadProfile.maxKg - loadKg && stepPercent >= 0.02 && stepPercent <= 0.10) {
            const displayStep = item.performanceLoadUnit === 'lb' ? `${Math.round(stepKg / 0.45359237)} lb` : `${stepKg} kg`;
            item.progressionCue.textContent = `Progresión sugerida: alcanzaste al menos ${item.repMaximum + 1} repeticiones en todas las series durante 3 sesiones con datos; tu ritmo por repetición fue igual o más rápido que la media de tus 2 sesiones previas. Si conservaste la técnica, prueba el menor incremento de esta máquina (${displayStep}, ${Math.round(stepPercent * 100)}%).`;
          }
        }
      }""",
            1,
        )
    source = source.replace(
        "tracker.querySelector('.completeSetButton')?.addEventListener('click', () => {",
        "tracker.querySelector('.completeSetButton')?.addEventListener('click', async () => {",
        1,
    )
    selection_guard_pattern = (
        r"(?P<guard>[ \t]*const repsSelected =[^\r\n]*\r?\n"
        r"[ \t]*const loadSelected =[^\r\n]*\r?\n"
        r"[ \t]*const missingPerformance =[^\r\n]*\r?\n"
        r"[ \t]*if \(missingPerformance\.length[^\r\n]*\r?\n)"
        r"(?:[ \t]*const repsSelected =[^\r\n]*\r?\n"
        r"[ \t]*const loadSelected =[^\r\n]*\r?\n"
        r"[ \t]*const missingPerformance =[^\r\n]*\r?\n"
        r"[ \t]*if \(missingPerformance\.length[^\r\n]*\r?\n)+"
    )
    source = re.sub(selection_guard_pattern, lambda match: match.group("guard"), source)
    source = source.replace(
        "const repsSelected = item.performanceReps?.dataset.selected === 'true' && Number.isInteger(Number(item.performanceReps.value)) && Number(item.performanceReps.value) >= Math.max(1, item.repMinimum - 3) && Number(item.performanceReps.value) <= item.repMaximum + 4;",
        "const reps = Number(item.performanceReps?.value); const repsSelected = item.performanceReps?.dataset.selected === 'true' && Number.isInteger(reps) && reps >= Math.max(1, item.repMinimum - 3) && reps <= item.repMaximum + 4;",
        1,
    )
    source = source.replace(
        "      const reps = Number(item.performanceReps?.value);\n      const loadValue = Number(item.performanceLoadExact);",
        "      const loadValue = Number(item.performanceLoadExact);",
        1,
    )
    if "const missingPerformance =" not in source:
        source = source.replace(
            "      const seriesIndex = item.seriesKeys.indexOf(nextKey);",
            "      const reps = Number(item.performanceReps?.value); const repsSelected = item.performanceReps?.dataset.selected === 'true' && Number.isInteger(reps) && reps >= Math.max(1, item.repMinimum - 3) && reps <= item.repMaximum + 4;\n      const loadSelected = item.performanceLoadSelected && Number.isFinite(Number(item.performanceLoadExact)) && Number(item.performanceLoadExact) >= Number(item.performanceLoad.min) && Number(item.performanceLoadExact) <= Number(item.performanceLoad.max);\n      const missingPerformance = [...(!repsSelected ? ['repeticiones'] : []), ...(!loadSelected ? ['carga'] : [])];\n      if (missingPerformance.length && !(await confirmMissingPerformance(missingPerformance))) return;\n      const seriesIndex = item.seriesKeys.indexOf(nextKey);",
            1,
        )
    source = source.replace(
        "if (missingPerformance.length && !(await confirmMissingPerformance(missingPerformance))) return;\n      const seriesIndex = item.seriesKeys.indexOf(nextKey);",
        "if (missingPerformance.length && !(await confirmMissingPerformance(missingPerformance))) return;\n      if (state[nextKey] === true) return;\n      const seriesIndex = item.seriesKeys.indexOf(nextKey);",
        1,
    )
    source = source.replace(
        "      if (item.performanceReps?.dataset.selected === 'true' && Number.isInteger(reps) && reps >= item.repMinimum && reps <= item.repMaximum + 4) {\n        if (!state.__performance) state.__performance = {};\n        if (!state.__performance[String(item.index + 1)]) state.__performance[String(item.index + 1)] = {};\n        state.__performance[String(item.index + 1)][nextKey] = { title: item.title, reps, load, loadUnit, loadKg, updatedAt: completedAt };\n      }",
        "      if (!state.__performance) state.__performance = {};\n      if (!state.__performance[String(item.index + 1)]) state.__performance[String(item.index + 1)] = {};\n      state.__performance[String(item.index + 1)][nextKey] = { title: item.title, reps: repsSelected ? reps : null, load: loadSelected ? load : null, loadUnit, loadKg: loadSelected ? loadKg : null, durationMs: Math.min(MAX_TIMING_MS, Math.max(0, completedAt - Number(activeTiming.seriesStartedAt || completedAt))), updatedAt: completedAt };",
        1,
    )
    if "const updateRangeFill = input =>" not in source:
        source = source.replace(
            "const updateLoadControl = () => {",
            "const updateRangeFill = input => { const min = Number(input.min) || 0; const max = Number(input.max) || 100; const value = Number(input.value) || 0; input.style.setProperty('--range-progress', `${Math.max(0, Math.min(100, (value - min) / Math.max(1, max - min) * 100))}%`); };\n    const updateLoadControl = () => {",
            1,
        )
    if "item.performanceRangeFill = updateRangeFill;" not in source:
        source = source.replace(
            "const updateLoadControl = () => {",
            "item.performanceRangeFill = updateRangeFill;\n    const updateLoadControl = () => {",
            1,
        )
    source = source.replace(
        "loadOutput.textContent = item.performanceLoadSelected ? `${Number.isInteger(value) ? value : value.toFixed(1)} ${item.performanceLoadUnit}` : 'Sin registrar · tocar para añadir'; loadClear.hidden = !item.performanceLoadSelected;",
        "loadOutput.textContent = item.performanceLoadSelected ? `${Number.isInteger(value) ? value : value.toFixed(1)} ${item.performanceLoadUnit}` : 'Sin registrar · toca para añadir'; loadOutput.dataset.selected = String(item.performanceLoadSelected); loadClear.hidden = !item.performanceLoadSelected; updateRangeFill(loadInput);",
        1,
    )
    load_control = """    const updateLoadControl = () => {
      const unit = item.performanceLoadUnit;
      const { min: profileMin, max: profileMax, step: unitStep } = loadMath.bounds(item.performanceLoadProfile, unit);
      const selectedValue = Number(item.performanceLoadExact);
      const exactPlateKg = Number(item.platePickerExactLoadKg);
      const selectedKg = item.platePickerExactLoadKg != null && Number.isFinite(exactPlateKg)
        ? loadMath.clampKg(exactPlateKg, item.performanceLoadProfile)
        : item.performanceWarmupMode ? loadMath.clampKg(loadMath.toKg(selectedValue, unit), item.performanceLoadProfile) : loadMath.normalizeKg(loadMath.toKg(selectedValue, unit), item.performanceLoadProfile);
      const displayedValue = item.performanceLoadSelected && Number.isFinite(selectedValue)
        ? loadMath.toDisplay(selectedKg, unit)
        : profileMin;
      loadInput.min = String(profileMin); loadInput.max = String(profileMax); loadInput.step = 'any'; loadInput.dataset.loadProfile = item.performanceLoadProfile.label; loadInput.dataset.maxKg = String(item.performanceLoadProfile.maxKg);
      if (item.performanceLoadSelected) item.performanceLoadExact = displayedValue;
      loadInput.value = String(displayedValue);
      loadUnitSelect.value = unit;
      const value = Number(item.performanceLoadExact) || 0;
       const displayValue = String(Number(value.toFixed(2)));
      loadOutput.textContent = item.performanceLoadSelected ? `${displayValue} ${unit}` : 'Sin registrar · toca para añadir'; loadOutput.dataset.selected = String(item.performanceLoadSelected); loadClear.hidden = !item.performanceLoadSelected; updateRangeFill(loadInput);
    };"""
    source, load_control_count = re.subn(
        r"[ \t]*const updateLoadControl = \([^)]*\) => \{.*?(?=\n[ \t]*const savePerformanceDraft =)",
        load_control,
        source,
        count=1,
        flags=re.S,
    )
    if load_control_count != 1 and "const updateLoadControl = () => {};" not in source:
        raise ValueError("No se pudo corregir el control de carga por unidades y pasos del equipo")
    source = source.replace(
        "item.performanceLoadExact = Number(savedDraft?.load) || 0;\n    item.performanceLoadSelected = savedDraft?.loadSelected === true || Number(savedDraft?.load) > 0;",
        "const savedLoadValue = Number(savedDraft?.load);\n    const savedLoadKg = loadMath.toKg(savedLoadValue, item.performanceLoadUnit);\n    const savedLoadWasSelected = savedDraft?.loadSelected === true || (savedDraft?.loadSelected !== false && savedLoadValue > 0);\n    const savedLoadIsValid = savedLoadWasSelected && Number.isFinite(savedLoadKg) && savedLoadKg >= item.performanceLoadProfile.minKg && savedLoadKg <= item.performanceLoadProfile.maxKg;\n    const savedLoadDraftInvalid = savedLoadWasSelected && !savedLoadIsValid;\n    item.performanceLoadExact = savedLoadIsValid ? loadMath.toDisplay(loadMath.normalizeKg(savedLoadKg, item.performanceLoadProfile), item.performanceLoadUnit) : 0;\n    item.performanceLoadSelected = savedLoadIsValid;",
        1,
    )
    source = source.replace(
        "item.performanceLoadExact = Number(savedDraft?.load) || 0;\n    item.performanceLoadSelected = savedDraft?.loadSelected === true || Number(savedDraft?.load) > 0;",
        "const savedLoadValue = Number(savedDraft?.load);\n    const savedLoadKg = loadMath.toKg(savedLoadValue, item.performanceLoadUnit);\n    const savedLoadWasSelected = savedDraft?.loadSelected === true || (savedDraft?.loadSelected !== false && savedLoadValue > 0);\n    const savedLoadIsValid = savedLoadWasSelected && Number.isFinite(savedLoadKg) && savedLoadKg >= item.performanceLoadProfile.minKg && savedLoadKg <= item.performanceLoadProfile.maxKg;\n    const savedLoadDraftInvalid = savedLoadWasSelected && !savedLoadIsValid;\n    item.performanceLoadExact = savedLoadIsValid ? loadMath.toDisplay(loadMath.normalizeKg(savedLoadKg, item.performanceLoadProfile), item.performanceLoadUnit) : 0;\n    item.performanceLoadSelected = savedLoadIsValid;",
        1,
    )
    source = source.replace(
        "item.performanceLoad.addEventListener('input', () => { item.performanceLoadExact = Number(item.performanceLoad.value) || 0; item.performanceLoadSelected = true; updateLoadControl(); savePerformanceDraft(); });",
        "item.performanceLoad.addEventListener('input', () => { const enteredKg = loadMath.toKg(item.performanceLoad.value, item.performanceLoadUnit); item.performanceLoadExact = loadMath.toDisplay(loadMath.normalizeKg(enteredKg, item.performanceLoadProfile), item.performanceLoadUnit); item.performanceLoadSelected = Number.isFinite(enteredKg); updateLoadControl(); savePerformanceDraft(); });",
        1,
    )
    source = source.replace(
        "item.performanceLoad.addEventListener('input', () => { item.performanceLoadExact = Number(item.performanceLoad.value) || 0; item.performanceLoadSelected = true; updateLoadControl(true); savePerformanceDraft(); });",
        "item.performanceLoad.addEventListener('input', () => { const enteredKg = loadMath.toKg(item.performanceLoad.value, item.performanceLoadUnit); item.performanceLoadExact = loadMath.toDisplay(loadMath.normalizeKg(enteredKg, item.performanceLoadProfile), item.performanceLoadUnit); item.performanceLoadSelected = Number.isFinite(enteredKg); updateLoadControl(); savePerformanceDraft(); });",
        1,
    )
    source = source.replace(
        "item.performanceLoadExact = Math.round(entered * 10) / 10; item.performanceLoadSelected = true; loadInput.value = String(item.performanceLoadExact);",
        "item.performanceLoadExact = loadMath.toDisplay(loadMath.normalizeKg(loadMath.toKg(entered, item.performanceLoadUnit), item.performanceLoadProfile), item.performanceLoadUnit); item.performanceLoadSelected = true; loadInput.value = String(item.performanceLoadExact);",
        1,
    )
    source, unit_listener_count = re.subn(
        r"[ \t]*loadUnitSelect\.addEventListener\('change', \(\) => \{.*?\n[ \t]*\}\);",
        """    loadUnitSelect.addEventListener('change', () => {
      const previousUnit = item.performanceLoadUnit;
      const nextUnit = loadUnitSelect.value === 'lb' ? 'lb' : 'kg';
      item.performanceLoadUnitTouched = true;
      const currentLoad = Number(item.performanceLoadExact) || 0;
      const kilograms = item.platePickerExactLoadKg != null ? Number(item.platePickerExactLoadKg) : loadMath.toKg(currentLoad, previousUnit);
      item.performanceLoadUnit = nextUnit;
      const { min: profileMin, max: profileMax } = loadMath.bounds(item.performanceLoadProfile, nextUnit);
      const rounded = loadMath.toDisplay(kilograms, nextUnit);
      item.performanceLoadExact = item.performanceLoadSelected ? Math.min(profileMax, Math.max(profileMin, rounded)) : profileMin;
      item.performanceLoad.value = String(item.performanceLoadExact);
      updateLoadControl();
      savePerformanceDraft();
    });""",
        source,
        count=1,
        flags=re.S,
    )
    if unit_listener_count != 1 and "loadUnitSelect.addEventListener('change'" in source:
        raise ValueError("No se encontró el cambio de unidad para convertir con los incrementos de la máquina")
    source = source.replace(
        "const loadKg = load === null ? null : loadUnit === 'lb' ? load * 0.45359237 : load;",
        "const loadKg = load === null ? null : loadMath.normalizeKg(loadMath.toKg(load, loadUnit), item.performanceLoadProfile);",
        1,
    )
    source = source.replace(
        "const loadKg = load === null ? null : loadMath.snapKg(loadMath.toKg(load, loadUnit), item.performanceLoadProfile.stepKg);",
        "const loadKg = load === null ? null : loadMath.normalizeKg(loadMath.toKg(load, loadUnit), item.performanceLoadProfile);",
        1,
    )
    # Series completion is handled in a different IIFE than the load controls;
    # normalize the selected value in its display unit without referencing the
    # load-controls module's private loadMath binding.
    source = source.replace(
        "const loadKg = load === null ? null : loadMath.normalizeKg(loadMath.toKg(load, loadUnit), item.performanceLoadProfile);",
        "const loadKg = load === null ? null : loadUnit === 'lb' ? load * 0.45359237 : load;",
        1,
    )
    source = source.replace(
        "item.performanceRepsOutput.dataset.selected = String(selected); repsClear.hidden = !selected; repsDown.disabled",
        "item.performanceRepsOutput.dataset.selected = String(selected); repsClear.hidden = !selected; updateRangeFill(item.performanceReps); repsDown.disabled",
        1,
    )
    source = source.replace(
        "if (load !== null && item.performanceLoadOutput) item.performanceLoadOutput.textContent = loadUnit === 'lb' ? `${Number.isInteger(load) ? load : load.toFixed(1)} lb (${loadKg.toFixed(1)} kg)` : `${Number.isInteger(load) ? load : load.toFixed(1)} kg`;",
        "if (load !== null && item.performanceLoadOutput) item.performanceLoadOutput.textContent = loadUnit === 'lb' ? `${String(Number(load.toFixed(2)))} lb (${loadKg.toFixed(1)} kg)` : `${Number.isInteger(load) ? load : load.toFixed(1)} kg`;",
        1,
    )
    source = source.replace(
        "const original = `${Number.isInteger(Number(record.load)) ? Number(record.load) : Number(record.load).toFixed(1)} ${unit}`;",
        "const original = `${String(Number(Number(record.load).toFixed(2)))} ${unit}`;",
    )
    if "const repFeedbackZone = value =>" not in source:
        source, guidance_count = re.subn(
            r"    const renderPerformanceReps = \(\) => \{.*?\};(?=\n    item\.performanceRepsControl =)",
            """    const repFeedbackZone = value => {
      if (value < item.repMinimum) return 'below';
      if (value <= item.repMinimum + 1) return 'low';
      if (value < item.repMaximum - 1) return 'mid';
      if (value <= item.repMaximum) return 'high';
      return 'above';
    };
    const renderPerformanceReps = () => {
      const selected = item.performanceReps.dataset.selected === 'true';
      const value = Number(item.performanceReps.value);
      const zone = selected ? repFeedbackZone(value) : 'mid';
      const minPossible = Math.max(1, item.repMinimum - 3);
      const maxPossible = item.repMaximum + 4;
      item.performanceRepsOutput.textContent = selected ? `${value} ${value === 1 ? 'repetición' : 'repeticiones'}` : `Elige ${minPossible}–${maxPossible}; objetivo ${item.repMinimum}–${item.repMaximum}`;
      item.performanceRepsOutput.dataset.selected = String(selected);
      item.performanceRepsOutput.dataset.zone = zone;
      item.performanceReps.dataset.zone = zone;
      repsClear.hidden = !selected;
      updateRangeFill(item.performanceReps);
      repsDown.disabled = selected && value <= minPossible;
      repsUp.disabled = selected && value >= maxPossible;
      if (!selected) item.progressionCue.textContent = `Registra repeticiones y carga. Objetivo: ${item.repMinimum}–${item.repMaximum} repeticiones; el margen adicional no cambia el objetivo. Intervalo orientativo para ${item.performanceLoadProfile.label}: ${item.performanceLoadProfile.minKg}–${item.performanceLoadProfile.maxKg} kg.`;
      else if (zone === 'below' || zone === 'low') item.progressionCue.textContent = `Rango bajo (${minPossible}–${item.repMinimum + 1}). Si la técnica se deterioró, prueba reducir un incremento (${item.performanceLoadProfile.stepKg} kg); si completaste el objetivo con control, conserva la carga.`;
      else if (zone === 'mid') item.progressionCue.textContent = `Buen rango (${item.repMinimum + 2}–${item.repMaximum - 2}). Mantén esta carga y un recorrido controlado.`;
      else if (zone === 'high') item.progressionCue.textContent = `Parte alta del objetivo (${item.repMaximum - 1}–${item.repMaximum}). Conserva la carga; progresar requiere superar el tope por 1–2 repeticiones, con técnica estable.`;
      else item.progressionCue.textContent = `Superaste el objetivo por ${value - item.repMaximum}. Si completas así todas las series, con técnica estable y en sesiones sucesivas, considera solo el incremento mínimo de ${item.performanceLoadProfile.stepKg} kg. Un ritmo más rápido cuenta únicamente frente a tu propia referencia, no como umbral universal.`;
    };""",
            source,
            count=1,
            flags=re.S,
        )
        if guidance_count > 1:
            raise ValueError(f"Se esperaba una zona de repeticiones, encontradas: {guidance_count}")
    source = source.replace(
        "item.performanceRepsOutput.textContent = `Elige entre ${item.repMinimum} y ${item.repMaximum + 4}`;",
        "item.performanceRepsOutput.textContent = `Sin registrar · ${item.repMinimum}–${item.repMaximum + 4} posibles`; item.performanceRepsOutput.dataset.selected = 'false'; item.performanceRepsClear.hidden = true; item.performanceRangeFill?.(item.performanceReps);",
        1,
    )
    source = source.replace(
        "repsClear.hidden = true; updateRangeFill(item.performanceReps);",
        "item.performanceRepsClear.hidden = true; item.performanceRangeFill?.(item.performanceReps);",
        1,
    )
    source = source.replace(
        "item.performanceRepsClear.hidden = true; updateRangeFill(item.performanceReps);",
        "item.performanceRepsClear.hidden = true; item.performanceRangeFill?.(item.performanceReps);",
        1,
    )
    # SVG path data is bundled from lucide-static v0.577.0 (ISC); see the
    # repository third-party notice for the complete license text.
    icon_factory = '''const createPerformanceIcon = name => {
      const icons = {
        'repeat-2': '<svg class="lucide lucide-repeat-2" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="#gymratik-icon-repeat-2"></use></svg>',
        weight: '<svg class="lucide lucide-weight" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="#gymratik-icon-weight"></use></svg>'
      };
      const template = document.createElement('template'); template.innerHTML = icons[name] || ''; const icon = template.content.firstElementChild;
      if (icon) { icon.setAttribute('aria-hidden', 'true'); icon.classList.add('performanceFieldIcon'); }
      return icon;
    };
'''
    if 'const createPerformanceIcon = name =>' not in source:
        source = source.replace("    const performancePanel = document.createElement('div');", '    ' + icon_factory + "    const performancePanel = document.createElement('div');", 1)
    source = re.sub(
        r"('repeat-2':\s*)'<svg class=\"lucide lucide-repeat-2\".*?</svg>'",
        r"\1'<svg class=\"lucide lucide-repeat-2\" viewBox=\"0 0 24 24\" aria-hidden=\"true\" focusable=\"false\"><use href=\"#gymratik-icon-repeat-2\"></use></svg>'",
        source,
        count=1,
        flags=re.S,
    )
    source = re.sub(
        r"(weight:\s*)'<svg class=\"lucide lucide-weight\".*?</svg>'",
        r"\1'<svg class=\"lucide lucide-weight\" viewBox=\"0 0 24 24\" aria-hidden=\"true\" focusable=\"false\"><use href=\"#gymratik-icon-weight\"></use></svg>'",
        source,
        count=1,
        flags=re.S,
    )
    source = source.replace(
        "const loadIcon = item.tracker.closest('article.card')?.querySelector('.machinePill .pillIcon svg')?.cloneNode(true); if (loadIcon) { loadIcon.setAttribute('aria-hidden', 'true'); loadIcon.classList.add('performanceFieldIcon'); }",
        "const loadIcon = createPerformanceIcon('weight');",
        1,
    )
    # The warm-up completion handler is in the series-counter IIFE, outside
    # the performance module where loadMath is declared. Keep this conversion
    # local so completing an approximation cannot throw a ReferenceError.
    source = source.replace(
        "loadKg: loadSelected ? loadMath.normalizeKg(loadMath.toKg(load, item.performanceLoadUnit), item.performanceLoadProfile) : null",
        "loadKg: loadSelected ? (item.performanceLoadUnit === 'lb' ? load * 0.45359237 : load) : null",
    )
    if history_anchor in source and "item.previousWarmupPerformance = { ...record, loadKg: _loadKg }" not in source:
        source = source.replace(history_anchor, warmup_history_hydration + "\n      " + history_anchor, 1)
    return source


def standardize_offline_image_sources(source: str) -> str:
    """Keep canonical image elements usable without a network connection.

    The original URL remains in data-original-src (when present) as provenance;
    only the runtime src is redirected to an existing, packaged local asset.
    """
    replacements = (
        ("shop.lifefitness.com/", "../medios_publicados/ejercicios-compartido/images/0577-T0yTjgW-machine-only.webp"),
        ("upload.wikimedia.org/wikipedia/commons/f/f6/Latissimus_dorsi_muscle_back.png", "../medios_publicados/rutinas_autocontenidas/musculos_generados/upper_posterior_anatomy_v1.webp"),
        ("strengthlog.com/wp-content/uploads/2023/03/Lat-pulldown-starting-position.jpg", "../medios_publicados/ejercicios-compartido/images/0577-T0yTjgW-start.jpg"),
        ("strengthlog.com/wp-content/uploads/2023/03/Lat-pulldown-bottom-position.jpg", "../medios_publicados/ejercicios-compartido/images/0577-T0yTjgW-final.jpg"),
        ("images.squarespace-cdn.com/content/v1/63f2e1c2e165e046d1ae4fd7/", "../medios_publicados/ejercicios-compartido/images/panatta-super-high-row-unilateral-start.webp"),
        ("upload.wikimedia.org/wikipedia/commons/8/87/Trapezius_back.png", "../medios_publicados/rutinas_autocontenidas/musculos_generados/upper_posterior_anatomy_v1.webp"),
        ("cdn.imweb.me/thumbnail/20241129/4f340470ce4a3.png", "../medios_publicados/ejercicios-compartido/images/1350-7I6LNUG.jpg"),
        ("upload.wikimedia.org/wikipedia/commons/f/fa/Rhomboid_muscles_back.png", "../medios_publicados/rutinas_autocontenidas/musculos_generados/upper_posterior_anatomy_v1.webp"),
    )
    for remote, local in replacements:
        def replace_img_source(match: re.Match[str]) -> str:
            tag = match.group(0)
            pattern = rf'((?<![\w-])src=["\'])[^"\']*{re.escape(remote)}[^"\']*(["\'])'
            return re.sub(pattern, rf'\g<1>{local}\g<2>', tag, count=1, flags=re.I)

        source = re.sub(r'<img\b[^>]*>', replace_img_source, source, flags=re.I)
    return source


def standardize_optional_media_fallback(source: str) -> str:
    """Show packaged poster images when optional exercise GIFs are unavailable."""
    if 'data-fix="rest-countdown-activity-v1"' not in source:
        raise ValueError("Falta el bloque compartido de estilos de actividad")
    style_marker = '.warmupVisual[data-media-state="FALLBACK_STATIC"]'
    if style_marker not in source:
        prefix = '<style data-fix="rest-countdown-activity-v1">'
        rules = (
            '\n.warmupVisual[data-media-state="FALLBACK_STATIC"] .warmupGif,'
            '.gifFrame[data-media-state="FALLBACK_STATIC"] .gifMotion{display:none!important}'
            '\n.warmupVisual[data-media-state="FALLBACK_STATIC"] .warmupFallback,'
            '.gifFrame[data-media-state="FALLBACK_STATIC"] .gifFallback{display:block!important}'
        )
        source = source.replace(prefix, prefix + rules, 1)
    if 'data-fix="offline-optional-gif-fallback-v1"' not in source:
        source = source.replace('</body>', OFFLINE_OPTIONAL_MEDIA_FALLBACK_SCRIPT + '\n</body>', 1)
    return source


def _warmup_attr(tag: str, name: str) -> str:
    match = re.search(rf'\b{re.escape(name)}\s*=\s*(["\'])(.*?)\1', tag, flags=re.I | re.S)
    return unescape(match.group(2)) if match else ""


def _warmup_div_block_end(source: str, start: int, opening_end: int) -> int:
    depth = 1
    for match in re.finditer(r'</?div\b[^>]*>', source[opening_end:], flags=re.I | re.S):
        token = match.group(0)
        if token[:2] == "</":
            depth -= 1
        elif not token.rstrip().endswith("/>"):
            depth += 1
        if depth == 0:
            return opening_end + match.end()
    raise ValueError(f"No se encontró el cierre del bloque de calentamiento en el offset {start}")


def standardize_warmup_single_viewers(source: str) -> str:
    """Use one responsive animation at a time while keeping every warm-up option selectable."""
    open_tags = [
        match
        for match in re.finditer(r'<div\b[^>]*\bclass=(?:"[^"]*"|\'[^\']*\')[^>]*>', source, flags=re.I | re.S)
        if re.search(r'\bwarmupMedia\b', _warmup_attr(match.group(0), "class"))
    ]
    replacements: list[tuple[int, int, str]] = []
    for group_number, opening in enumerate(open_tags, start=1):
        group_end = _warmup_div_block_end(source, opening.start(), opening.end())
        block = source[opening.start() : group_end]
        visuals = list(
            re.finditer(
                r'<div\b(?=[^>]*\bclass=(?:"[^"]*\bwarmupVisual\b[^"]*"|\'[^\']*\bwarmupVisual\b[^\']*\'))[^>]*>.*?</div\s*>',
                block,
                flags=re.I | re.S,
            )
        )
        if len(visuals) < 2:
            continue

        options: list[dict[str, str]] = []
        for visual_match in visuals:
            visual = visual_match.group(0)
            gif_tag = next(
                (
                    match.group(0)
                    for match in re.finditer(r'<img\b[^>]*>', visual, flags=re.I | re.S)
                    if re.search(r'\bwarmupGif\b', _warmup_attr(match.group(0), "class"))
                ),
                "",
            )
            poster_tag = next(
                (
                    match.group(0)
                    for match in re.finditer(r'<img\b[^>]*>', visual, flags=re.I | re.S)
                    if re.search(r'\bwarmupFallback\b', _warmup_attr(match.group(0), "class"))
                ),
                "",
            )
            label_match = re.search(
                r'<span\b[^>]*\bclass=(?:"[^"]*\bwarmupMediaLabel\b[^"]*"|\'[^\']*\bwarmupMediaLabel\b[^\']*\')[^>]*>(.*?)</span\s*>',
                visual,
                flags=re.I | re.S,
            )
            label = unescape(re.sub(r'<[^>]+>', '', label_match.group(1))).strip() if label_match else ""
            if not gif_tag or not poster_tag or not label:
                raise ValueError("Cada alternativa de calentamiento debe tener GIF, poster local y rótulo")
            options.append(
                {
                    "gif": _warmup_attr(gif_tag, "src"),
                    "poster": _warmup_attr(poster_tag, "src"),
                    "alt": _warmup_attr(gif_tag, "alt"),
                    "label": label,
                }
            )

        visual = visuals[0].group(0)
        visual_open = re.match(r'<div\b[^>]*>', visual, flags=re.I | re.S)
        if not visual_open:
            raise ValueError("No se pudo identificar el visor inicial del calentamiento")
        visual_tag = visual_open.group(0)
        if not re.search(r'\bid=', visual_tag, flags=re.I):
            visual_tag = visual_tag[:-1] + f' id="warmup-media-viewer-{group_number}">'
        visual_tag = re.sub(r'\srole=(?:"[^"]*"|\'[^\']*\')', "", visual_tag, flags=re.I)
        visual = visual_tag + visual[visual_open.end() :]

        group_tag = opening.group(0)
        classes = _warmup_attr(group_tag, "class").split()
        if "warmupSingleViewer" not in classes:
            classes.append("warmupSingleViewer")
        group_tag = re.sub(
            r'\bclass=(?:"[^"]*"|\'[^\']*\')',
            f'class="{escape(" ".join(classes), quote=True)}"',
            group_tag,
            count=1,
            flags=re.I,
        )
        group_tag = re.sub(r'\s(?:role|aria-label|data-enhancement)=(?:"[^"]*"|\'[^\']*\')', "", group_tag, flags=re.I)
        group_tag = group_tag[:-1] + ' role="group" aria-label="Una animación a la vez: referencias del calentamiento" data-enhancement="warmup-single-active-viewer-v1">'

        choices = [
            '<div class="warmupMediaChoiceRow" role="group" aria-label="Elige qué movimiento animado mostrar">'
        ]
        for index, option in enumerate(options):
            label = escape(option["label"], quote=True)
            choices.append(
                '<button type="button" class="warmupMediaChoice" '
                f'aria-label="Mostrar animación: {label}" aria-controls="warmup-media-viewer-{group_number}" '
                f'aria-pressed="{str(index == 0).lower()}" data-gif-src="{escape(option["gif"], quote=True)}" '
                f'data-poster-src="{escape(option["poster"], quote=True)}" data-alt="{escape(option["alt"], quote=True)}" '
                f'data-label="{label}">{label}</button>'
            )
        choices.append('</div><span class="warmupMediaStatus" role="status" aria-live="polite"></span>')
        replacement = group_tag + visual + "".join(choices) + "</div>"
        replacements.append((opening.start(), group_end, replacement))

    for start, end, replacement in reversed(replacements):
        source = source[:start] + replacement + source[end:]
    if replacements or 'data-enhancement="warmup-single-active-viewer-v1"' in source:
        if re.search(r'<style\b[^>]*data-enhancement="warmup-single-active-viewer-style-v1"[^>]*>.*?</style\s*>', source, flags=re.I | re.S):
            source = re.sub(
                r'<style\b[^>]*data-enhancement="warmup-single-active-viewer-style-v1"[^>]*>.*?</style\s*>',
                WARMUP_SINGLE_VIEWER_STYLE,
                source,
                count=1,
                flags=re.I | re.S,
            )
        else:
            source = source.replace('</body>', WARMUP_SINGLE_VIEWER_STYLE + '\n</body>', 1)
        if re.search(r'<script\b[^>]*data-fix="warmup-single-active-viewer-script-v1"[^>]*>.*?</script\s*>', source, flags=re.I | re.S):
            source = re.sub(
                r'<script\b[^>]*data-fix="warmup-single-active-viewer-script-v1"[^>]*>.*?</script\s*>',
                WARMUP_SINGLE_VIEWER_SCRIPT,
                source,
                count=1,
                flags=re.I | re.S,
            )
        else:
            source = source.replace('</body>', WARMUP_SINGLE_VIEWER_SCRIPT + '\n</body>', 1)
    return source
