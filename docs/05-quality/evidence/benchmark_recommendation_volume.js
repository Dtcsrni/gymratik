#!/usr/bin/env node

const fs = require('node:fs');
const vm = require('node:vm');
const { execFileSync } = require('node:child_process');
const { performance } = require('node:perf_hooks');

const ROOT = require('node:path').resolve(__dirname, '../../..');
const baselineRef = process.argv[2];
const sessionCount = Number(process.argv[3] || 10000);
const iterations = Number(process.argv[4] || 21);

if (!baselineRef || !Number.isInteger(sessionCount) || sessionCount < 1
  || !Number.isInteger(iterations) || iterations < 3) {
  process.stderr.write('Uso: node docs/05-quality/evidence/benchmark_recommendation_volume.js <baseline-ref> [sesiones=10000] [iteraciones=21]\n');
  process.exit(2);
}

const baselineHtml = execFileSync('git', ['show', `${baselineRef}:index.html`], {
  cwd: ROOT,
  encoding: 'utf8',
});
const currentHtml = fs.readFileSync(require('node:path').join(ROOT, 'index.html'), 'utf8');

function algorithmSource(html) {
  const start = html.indexOf('function addMuscleVolume(');
  const end = html.indexOf('\n    function muscleVolumeTargets', start);
  if (start < 0 || end < 0) throw new Error('No se pudo localizar el algoritmo de volumen muscular.');
  return html.slice(start, end);
}

function createContext(html, profileData) {
  const context = {
    routineMuscleProfiles: profileData.routines,
    routineCatalog: Object.keys(profileData.routines).map(routineId => ({ routineId })),
    MUSCLE_VOLUME_LOOKBACK_MS: 7 * 86400000,
    MUSCLE_RECOVERY_CAUTION_MS: 48 * 60 * 60 * 1000,
    INDIRECT_SET_WEIGHT: 0.5,
  };
  vm.createContext(context);
  vm.runInContext(algorithmSource(html), context);
  return context;
}

function median(values) {
  const sorted = [...values].sort((left, right) => left - right);
  return sorted[Math.floor((sorted.length - 1) / 2)];
}

const profileMatch = currentHtml.match(/<script type="application\/json" id="routineMuscleProfileData">([\s\S]*?)<\/script>/);
if (!profileMatch) throw new Error('No se encontró routineMuscleProfileData.');
const profileData = JSON.parse(profileMatch[1]);
const baseline = createContext(baselineHtml, profileData);
const current = createContext(currentHtml, profileData);
if ((typeof baseline.measuredMuscleVolume !== 'function'
    && typeof baseline.measuredMuscleVolumes !== 'function')
  || typeof current.measuredMuscleVolumes !== 'function') {
  throw new Error('La referencia y el checkout deben exponer algoritmos de volumen compatibles.');
}

const now = new Date(2026, 11, 31, 12);
const exercise = profileData.routines.day1[0];
const performanceRecord = {
  exerciseId: exercise.exerciseId,
  setKey: `e${exercise.exerciseId}s1`,
};
const history = Array.from({ length: sessionCount }, (_, index) => ({
  sessionId: `synthetic-${index}`,
  routineId: 'day1',
  startedAt: now.getTime() - index * 8 * 60 * 1000,
  completedSeries: 1,
  performance: [performanceRecord],
}));

function runBaseline() {
  if (typeof baseline.measuredMuscleVolumes === 'function') {
    return baseline.measuredMuscleVolumes(history, now);
  }
  return {
    sevenDay: baseline.measuredMuscleVolume(history, now),
    recent: baseline.measuredMuscleVolume(history, now, baseline.MUSCLE_RECOVERY_CAUTION_MS),
  };
}

function runCurrent() {
  return current.measuredMuscleVolumes(history, now);
}

function equivalentOutputs(left, right) {
  return ['sevenDay', 'recent'].every(window => ['volume', 'reliable', 'recordedSets']
    .every(field => JSON.stringify(left[window][field]) === JSON.stringify(right[window][field])));
}

const baselineOutput = runBaseline();
const currentOutput = runCurrent();
if (!equivalentOutputs(baselineOutput, currentOutput)) {
  throw new Error('El resultado del algoritmo cambió respecto a la referencia.');
}

for (let index = 0; index < 5; index += 1) {
  runBaseline();
  runCurrent();
}
const baselineTimes = [];
const currentTimes = [];
for (let index = 0; index < iterations; index += 1) {
  let started = performance.now();
  runBaseline();
  baselineTimes.push(performance.now() - started);
  started = performance.now();
  runCurrent();
  currentTimes.push(performance.now() - started);
}

const baselineMedianMs = median(baselineTimes);
const currentMedianMs = median(currentTimes);
process.stdout.write(`${JSON.stringify({
  baselineRef,
  sessionCount,
  performanceRecords: sessionCount,
  iterations,
  warmupRunsPerAlgorithm: 5,
  baselineMedianMs: Number(baselineMedianMs.toFixed(3)),
  currentMedianMs: Number(currentMedianMs.toFixed(3)),
  changePercent: Number(((currentMedianMs - baselineMedianMs) / baselineMedianMs * 100).toFixed(2)),
  outputsEquivalent: true,
  environment: { node: process.version, platform: process.platform, arch: process.arch },
}, null, 2)}\n`);
