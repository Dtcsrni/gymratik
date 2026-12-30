"""Ahorro de batería para animaciones y cronómetros de la PWA de rutinas."""

import re


BATTERY_MOTION_STYLE = r'''<style data-enhancement="battery-aware-motion-v1">
html.is-document-hidden,html.is-document-hidden *,html.is-document-hidden::before,html.is-document-hidden::after,html.is-document-hidden *::before,html.is-document-hidden *::after,
[data-motion-paused="true"],[data-motion-paused="true"] *,[data-motion-paused="true"]::before,[data-motion-paused="true"]::after,[data-motion-paused="true"] *::before,[data-motion-paused="true"] *::after{
  animation-play-state:paused!important
}
</style>'''

BATTERY_MOTION_SCRIPT = r'''<script data-enhancement="battery-aware-motion-v1">
(() => {
  const root = document.documentElement;
  const motionImages = new Set();
  const motionSources = new WeakMap();
  const intersecting = new WeakMap();
  const frameVisibility = new WeakMap();
  const imagesByFrame = new WeakMap();
  const reducedMotion = window.matchMedia?.('(prefers-reduced-motion: reduce)') || null;
  const posterFor = image => image.parentElement?.querySelector('.warmupFallback,.gifFallback');
  const posterSourceFor = image => posterFor(image)?.getAttribute('src') || image.dataset.staticSrc || image.getAttribute('data-static-src') || '';
  const sourceFor = image => motionSources.get(image) || image.dataset.batteryMotionSrc || image.getAttribute('src');
  const pauseImage = image => {
    if (image.closest('.warmupVisual,.gifFrame')?.dataset.mediaState === 'FALLBACK_STATIC') return;
    const posterSrc = posterSourceFor(image);
    image.dataset.batteryPaused = 'true';
    image.setAttribute('data-motion-paused', 'true');
    if (posterSrc && image.getAttribute('src') !== posterSrc) image.setAttribute('src', posterSrc);
  };
  const resumeImage = image => {
    if (image.closest('.warmupVisual,.gifFrame')?.dataset.mediaState === 'FALLBACK_STATIC') return;
    const source = sourceFor(image);
    if (!source) return;
    delete image.dataset.batteryPaused;
    image.setAttribute('data-motion-paused', 'false');
    if (image.getAttribute('src') !== source) image.setAttribute('src', source);
  };
  const syncImage = image => {
    if (document.hidden || reducedMotion?.matches || root.dataset.powerMode === 'lite' || !intersecting.get(image)) pauseImage(image);
    else resumeImage(image);
  };
  const syncVisibility = () => root.classList.toggle('is-document-hidden', document.hidden);
  const syncAllMotion = () => {
    syncVisibility();
    motionImages.forEach(syncImage);
  };
  document.addEventListener('visibilitychange', syncAllMotion, { passive: true });
  reducedMotion?.addEventListener?.('change', syncAllMotion);
  if (reducedMotion && !reducedMotion.addEventListener) reducedMotion.addListener?.(syncAllMotion);
  window.addEventListener('gymratik:display-mode-change', syncAllMotion, { passive: true });
  syncVisibility();

  const mediaObserver = 'IntersectionObserver' in window ? new IntersectionObserver(entries => {
    for (const entry of entries) {
      frameVisibility.set(entry.target, entry.isIntersecting);
      for (const image of imagesByFrame.get(entry.target) || []) {
        intersecting.set(image, entry.isIntersecting);
        syncImage(image);
      }
    }
  }, { rootMargin: '96px 0px' }) : null;
  if ('IntersectionObserver' in window) {
    const sections = document.querySelectorAll('.hero,.quickRules,.prep,.routineSummary,.sessionGamification,.sessionDashboard,.notePanel,.cards>.card,.sessionFooter');
    const observer = new IntersectionObserver(entries => {
      for (const entry of entries) entry.target.setAttribute('data-motion-paused', String(!entry.isIntersecting));
    }, { rootMargin: '96px 0px' });
    sections.forEach(section => observer.observe(section));
  }
  const observeMotionImage = image => {
    if (!(image instanceof HTMLImageElement) || !image.matches('img.gifMotion,img.warmupGif,img.day3ExerciseGif,img.day4ExerciseGif,img.routineExerciseGif') || motionImages.has(image)) return;
  const source = image.dataset.batteryMotionSrc || image.getAttribute('src');
    if (!source) return;
    const frame = image.closest('.warmupVisual,.gifFrame') || image;
    motionSources.set(image, source);
    image.dataset.batteryMotionSrc = source;
    motionImages.add(image);
    const frameImages = imagesByFrame.get(frame) || [];
    frameImages.push(image);
    imagesByFrame.set(frame, frameImages);
    if (frameVisibility.has(frame)) intersecting.set(image, frameVisibility.get(frame));
    else if (mediaObserver) mediaObserver.observe(frame);
    else intersecting.set(image, true);
    syncImage(image);
  };
  document.querySelectorAll('img.gifMotion,img.warmupGif,img.day3ExerciseGif,img.day4ExerciseGif,img.routineExerciseGif').forEach(observeMotionImage);
  const mediaMutationObserver = new MutationObserver(records => {
    records.forEach(record => record.addedNodes.forEach(node => {
      if (!(node instanceof Element)) return;
      if (node.matches('img.gifMotion,img.warmupGif,img.day3ExerciseGif,img.day4ExerciseGif,img.routineExerciseGif')) observeMotionImage(node);
      node.querySelectorAll('img.gifMotion,img.warmupGif,img.day3ExerciseGif,img.day4ExerciseGif,img.routineExerciseGif').forEach(observeMotionImage);
    }));
  });
  mediaMutationObserver.observe(document.documentElement, { childList: true, subtree: true });
  window.GymratikBatteryMotion = {
    setSource(image, source) {
      if (!(image instanceof HTMLImageElement) || !image.matches('.gifMotion,.warmupGif,.day3ExerciseGif,.day4ExerciseGif,.routineExerciseGif') || !source) return;
      motionSources.set(image, source);
      image.dataset.batteryMotionSrc = source;
      syncImage(image);
    }
  };
})();
</script>'''

BATTERY_TIMING_INTERVAL = '''  const refreshTimingDisplays = () => {
    if (document.hidden) return;
    renderTimingDisplays();
    renderWarmupTiming();
    exerciseItems.forEach(updateCompleteButton);
  };
  const hasActiveTimingWork = () => {
    const timing = state.__timing;
    if (!timing || timing.sessionEndedAt || timing.sessionAbandonedAt) return false;
    if (['preparing', 'cardio', 'mobility'].includes(timing.warmup?.phase)) return true;
    if (Number(timing.sessionStartedAt) > 0) return true;
    const now = Date.now();
    return exerciseItems.some(item => {
      const exerciseId = String(item.index + 1);
      const exerciseTiming = timing.exercises?.[exerciseId];
      if (!exerciseTiming) return false;
      const complete = state.__skippedExercises?.[exerciseId] === true || item.seriesKeys.every(key => state[key] === true);
      if (complete) return false;
      return Number(exerciseTiming.preparationEndsAt) > now
        || (Number(exerciseTiming.warmupStartedAt) > 0 && state[`w${exerciseId}`] !== true)
        || Number(exerciseTiming.seriesStartedAt) > 0
        || Number(exerciseTiming.restStartedAt) > 0;
    });
  };
  let timingInterval = 0;
  const syncTimingInterval = () => {
    if (document.hidden || !hasActiveTimingWork()) {
      window.clearInterval(timingInterval);
      timingInterval = 0;
      return;
    }
    if (timingInterval) return;
    timingInterval = window.setInterval(refreshTimingDisplays, 1000);
    window.setTimeout(refreshTimingDisplays, 0);
  };
  document.addEventListener('visibilitychange', syncTimingInterval, { passive: true });
  document.addEventListener('click', () => window.setTimeout(syncTimingInterval, 0), { passive: true });
  syncTimingInterval();'''


def _defer_dynamic_exercise_images(source: str) -> str:
    """Start generated exercise previews from posters and keep motion as metadata."""
    source = source.replace(
        '    motion.loading = "lazy";\n    motion.decoding = "async";\n    motion.alt = item.alt;\n    motion.src = item.gif;',
        '    motion.loading = "lazy";\n    motion.decoding = "async";\n    motion.alt = item.alt;\n    motion.dataset.batteryMotionSrc = item.gif;\n    motion.src = item.thumbnail;',
    )
    return source


def _defer_initial_motion_images(source: str) -> str:
    """Use local posters as initial src so Lite/offscreen media never starts animated."""
    image_pattern = re.compile(r'<img\b[^>]*>', re.I | re.S)
    class_pattern = re.compile(r'\bclass=("|\')([^"\']*)(\1)', re.I)
    attr_pattern = lambda name: re.compile(rf'(?<![\w-]){re.escape(name)}=("|\')([^"\']*)\1', re.I)
    source_attr = attr_pattern('src')
    poster_attr = attr_pattern('data-static-src')
    motion_attr = attr_pattern('data-battery-motion-src')
    target_classes = {'gifMotion', 'warmupGif', 'day3ExerciseGif', 'day4ExerciseGif', 'routineExerciseGif'}

    def defer_tag(tag: str, poster: str | None = None) -> str:
        classes = class_pattern.search(tag)
        current_src = source_attr.search(tag)
        if not classes or not current_src or motion_attr.search(tag):
            return tag
        if not (set(classes.group(2).split()) & target_classes):
            return tag
        static_match = poster_attr.search(tag)
        static_src = static_match.group(2) if static_match else poster
        if not static_src or static_src == current_src.group(2):
            return tag
        tag = source_attr.sub(lambda match: f'src={match.group(1)}{static_src}{match.group(1)}', tag, count=1)
        insertion = f' data-battery-motion-src="{current_src.group(2)}"'
        if tag.endswith('/>'):
            return tag[:-2] + insertion + '/>'
        return tag[:-1] + insertion + '>'

    warmup_block = re.compile(r'<div\b[^>]*class=("|\')[^"\']*\bwarmupVisual\b[^"\']*\1[^>]*>[\s\S]*?</div>', re.I)

    def defer_warmup(match: re.Match[str]) -> str:
        block = match.group(0)
        fallback = re.search(r'<img\b(?=[^>]*\bclass=("|\')[^"\']*\bwarmupFallback\b[^"\']*\1)[^>]*>', block, re.I | re.S)
        poster_match = source_attr.search(fallback.group(0)) if fallback else None
        if not poster_match:
            return block
        poster = poster_match.group(2)
        return image_pattern.sub(lambda image: defer_tag(image.group(0), poster), block)

    source = warmup_block.sub(defer_warmup, source)
    source = image_pattern.sub(lambda image: defer_tag(image.group(0)), source)
    return source


def _avoid_redundant_timer_dom_writes(source: str) -> str:
    """Skip unchanged timer/button DOM writes without changing refresh cadence."""
    replacements = (
        (
            '          chip.append(name, value);',
            '          chip.append(name, value);\n'
            '          chip.timerLabelNode = name;\n'
            '          chip.timerValueNode = value;',
        ),
        (
            '        chip.dataset.kind = entry.kind;',
            '        if (chip.dataset.kind !== entry.kind) chip.dataset.kind = entry.kind;',
        ),
        (
            '        if (entry.setStatus) chip.dataset.setStatus = entry.setStatus;\n'
            '        else delete chip.dataset.setStatus;',
            '        if (entry.setStatus) {\n'
            '          if (chip.dataset.setStatus !== entry.setStatus) chip.dataset.setStatus = entry.setStatus;\n'
            '        } else if (chip.dataset.setStatus !== undefined) delete chip.dataset.setStatus;',
        ),
        (
            '        if (entry.seriesIndex) chip.dataset.seriesIndex = String(entry.seriesIndex);\n'
            '        else delete chip.dataset.seriesIndex;',
            '        if (entry.seriesIndex) {\n'
            '          const seriesIndex = String(entry.seriesIndex);\n'
            '          if (chip.dataset.seriesIndex !== seriesIndex) chip.dataset.seriesIndex = seriesIndex;\n'
            '        } else if (chip.dataset.seriesIndex !== undefined) delete chip.dataset.seriesIndex;',
        ),
        (
            "        chip.querySelector('.exerciseTimerLabel').textContent = entry.label;",
            '        if (chip.timerLabelNode.textContent !== entry.label) chip.timerLabelNode.textContent = entry.label;',
        ),
        (
            "        chip.querySelector('.exerciseTimerValue').textContent = entry.value;",
            '        if (chip.timerValueNode.textContent !== entry.value) chip.timerValueNode.textContent = entry.value;',
        ),
        (
            '        chip.setAttribute(\'aria-label\', `${entry.label}: ${entry.value}`);',
            '        const timerAriaLabel = `${entry.label}: ${entry.value}`;\n'
            '        if (chip.getAttribute(\'aria-label\') !== timerAriaLabel) chip.setAttribute(\'aria-label\', timerAriaLabel);',
        ),
        (
            "        if (Number.isFinite(entry.progress)) chip.style.setProperty('--timer-progress', String(Math.max(0, Math.min(1, entry.progress))));\n"
            "        else chip.style.removeProperty('--timer-progress');",
            "        if (Number.isFinite(entry.progress)) {\n"
            "          const timerProgress = String(Math.max(0, Math.min(1, entry.progress)));\n"
            "          if (chip.style.getPropertyValue('--timer-progress') !== timerProgress) chip.style.setProperty('--timer-progress', timerProgress);\n"
            "        } else if (chip.style.getPropertyValue('--timer-progress')) chip.style.removeProperty('--timer-progress');",
        ),
        (
            "      display.setAttribute('aria-label', label);",
            "      if (display.getAttribute('aria-label') !== label) display.setAttribute('aria-label', label);",
        ),
        (
            '    if (warmupHint) warmupHint.hidden = !warmupDue;',
            '    if (warmupHint && warmupHint.hidden !== !warmupDue) warmupHint.hidden = !warmupDue;',
        ),
        (
            '    if (approximationValue && warmupDue && warmupStartedAt) approximationValue.textContent = `En curso · ${formatElapsed(Date.now() - warmupStartedAt)}`;',
            '    if (approximationValue && warmupDue && warmupStartedAt) {\n'
            '      const approximationText = `En curso · ${formatElapsed(Date.now() - warmupStartedAt)}`;\n'
            '      if (approximationValue.textContent !== approximationText) approximationValue.textContent = approximationText;\n'
            '    }',
        ),
        (
            '    button.hidden = false;\n'
            '    button.disabled = complete || !globalWarmupComplete || preparing;\n'
            '    button.textContent = label;\n'
            "    button.setAttribute('aria-label', label);",
            '    if (button.hidden) button.hidden = false;\n'
            '    const buttonDisabled = complete || !globalWarmupComplete || preparing;\n'
            '    if (button.disabled !== buttonDisabled) button.disabled = buttonDisabled;\n'
            '    if (button.textContent !== label) button.textContent = label;\n'
            "    if (button.getAttribute('aria-label') !== label) button.setAttribute('aria-label', label);",
        ),
        (
            '    if (item.skipExerciseButton) item.skipExerciseButton.disabled = !globalWarmupComplete || complete;',
            '    if (item.skipExerciseButton) {\n'
            '      const skipDisabled = !globalWarmupComplete || complete;\n'
            '      if (item.skipExerciseButton.disabled !== skipDisabled) item.skipExerciseButton.disabled = skipDisabled;\n'
            '    }',
        ),
    )
    def replace_block(block: str, block_replacements: tuple[tuple[str, str], ...]) -> str:
        for original, optimized in block_replacements:
            if optimized not in block:
                block = block.replace(original, optimized)
        return block

    source = re.sub(
        r"(?ms)^    const renderExerciseTimer = \(.*?^    \};",
        lambda match: replace_block(match.group(0), replacements[:9]),
        source,
        count=1,
    )
    source = re.sub(
        r"(?ms)^  const updateCompleteButton = item => \{.*?^  \};",
        lambda match: replace_block(match.group(0), replacements[9:]),
        source,
        count=1,
    )
    return source


def apply_battery_motion(source: str, newline: str = "\n") -> str:
    """Pausa medios fuera de vista y cronómetros en segundo plano; conserva EOL."""
    source = source.replace("\r\n", "\n")
    source = _defer_initial_motion_images(source)
    style_tag = '<style data-enhancement="battery-aware-motion-v1">'
    if style_tag in source:
        source = re.sub(
            r'<style data-enhancement="battery-aware-motion-v1">.*?</style>',
            BATTERY_MOTION_STYLE,
            source,
            count=1,
            flags=re.S,
        )
    else:
        source = source.replace("</head>", BATTERY_MOTION_STYLE + "\n</head>", 1)
    script_tag = '<script data-enhancement="battery-aware-motion-v1">'
    if script_tag in source:
        source = re.sub(
            r'<script data-enhancement="battery-aware-motion-v1">.*?</script>',
            BATTERY_MOTION_SCRIPT,
            source,
            count=1,
            flags=re.S,
        )
    else:
        source = source.replace("</body>", BATTERY_MOTION_SCRIPT + "\n</body>", 1)
    if "if (image.dataset.batteryPaused === 'true') return;" not in source:
        source = source.replace(
            "const showLoadedImage = expectedSrc => {\n",
            "const showLoadedImage = expectedSrc => {\n      if (image.dataset.batteryPaused === 'true') return;\n",
            1,
        )
    source = source.replace(
        "      image.src = gifSrc;",
        "      if (window.GymratikBatteryMotion) window.GymratikBatteryMotion.setSource(image, gifSrc);\n      else image.src = gifSrc;",
        1,
    )
    source, replaced = re.subn(
        r"(?ms)^  const refreshTimingDisplays = \(\) => \{.*?^  timingInterval = window\.setInterval\(refreshTimingDisplays, 1000\);$",
        BATTERY_TIMING_INTERVAL,
        source,
        count=1,
    )
    if not replaced:
        source = re.sub(
            r"(?m)^  const timingInterval = window\.setInterval\(\(\) => \{.*?\}, 1000\);$",
            BATTERY_TIMING_INTERVAL,
            source,
            count=1,
        )
    source = re.sub(r"(?m)^  document\.addEventListener\('visibilitychange', renderTimingDisplays\);\r?\n", "", source)
    source = _defer_dynamic_exercise_images(source)
    source = _avoid_redundant_timer_dom_writes(source)
    return source.replace("\n", newline) if newline == "\r\n" else source
