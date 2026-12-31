#!/usr/bin/env node
'use strict';

const { execFileSync } = require('node:child_process');
const { performance } = require('node:perf_hooks');

function extractFunction(source, name) {
  const start = source.indexOf(`function ${name}(`);
  if (start < 0) throw new Error(`No se encontró function ${name}`);
  const open = source.indexOf('{', start);
  if (open < 0) throw new Error(`No se encontró el cuerpo de ${name}`);
  let depth = 0;
  let quote = '';
  let lineComment = false;
  let blockComment = false;
  for (let index = open; index < source.length; index += 1) {
    const char = source[index];
    const next = source[index + 1];
    if (lineComment) { if (char === '\n') lineComment = false; continue; }
    if (blockComment) { if (char === '*' && next === '/') { blockComment = false; index += 1; } continue; }
    if (quote) {
      if (char === '\\') { index += 1; continue; }
      if (char === quote) quote = '';
      continue;
    }
    if (char === '/' && next === '/') { lineComment = true; index += 1; continue; }
    if (char === '/' && next === '*') { blockComment = true; index += 1; continue; }
    if (char === "'" || char === '"' || char === '`') { quote = char; continue; }
    if (char === '{') depth += 1;
    if (char === '}' && --depth === 0) return source.slice(start, index + 1);
  }
  throw new Error(`El cuerpo de ${name} no cerró`);
}

function compileHelper(declaration, parameterNames) {
  return new Function(...parameterNames, `return (${declaration});`)(
    value => Math.max(0, Math.round(Number(value) || 0)),
    session => Number(session?.startedAt) || Number(session?.updatedAt) || Number(session?.endedAt) || 0,
    session => Array.isArray(session?.performance) ? session.performance.filter(item => item && typeof item === 'object') : [],
  );
}

function median(values) {
  const ordered = [...values].sort((left, right) => left - right);
  return ordered[Math.floor(ordered.length / 2)];
}

const args = process.argv.slice(2);
const option = (name, fallback) => {
  const index = args.indexOf(name);
  return index >= 0 && args[index + 1] ? args[index + 1] : fallback;
};
const baseRef = option('--base-ref', 'HEAD');
const sessionCount = Number(option('--sessions', '10000'));
const recordsPerSession = Number(option('--records-per-session', '12'));
const iterations = Number(option('--iterations', '21'));
if (![sessionCount, recordsPerSession, iterations].every(Number.isSafeInteger) || sessionCount < 1 || recordsPerSession < 0 || iterations < 3) {
  throw new Error('Parámetros inválidos: sesiones >= 1, registros >= 0 e iteraciones >= 3');
}

const baselineSource = execFileSync('git', ['show', `${baseRef}:records.js`], { encoding: 'utf8' });
const currentSource = require('node:fs').readFileSync('records.js', 'utf8');
const oldStatsInRange = compileHelper(extractFunction(baselineSource, 'statsInRange'), ['number', 'dateOf', 'safeRecords']);
const currentAggregate = compileHelper(extractFunction(currentSource, 'aggregatePeriodStats'), ['number', 'dateOf', 'safeRecords']);
const now = Date.UTC(2026, 11, 31, 12);
const day = 24 * 60 * 60 * 1000;
const ranges = {
  currentWeek: { from: now - 7 * day, through: now },
  previousWeek: { from: now - 14 * day, through: now - 7 * day },
  currentMonth: { from: now - 30 * day, through: now },
  previousMonth: { from: now - 60 * day, through: now - 30 * day },
};
const sessions = Array.from({ length: sessionCount }, (_, index) => ({
  sessionId: `period-bench:${index}`,
  startedAt: now - index * Math.floor(90 * day / sessionCount),
  updatedAt: now - index * Math.floor(90 * day / sessionCount),
  completedSeries: index % 17 === 0 ? 0 : (index % 6) + 1,
  performance: Array.from({ length: recordsPerSession }, (_, record) => ({ reps: (index + record) % 15 + 1 })),
}));
const oldResult = () => Object.fromEntries(Object.entries(ranges).map(([key, range]) => [
  key,
  oldStatsInRange(sessions, new Date(range.from), new Date(range.through)),
]));
const newResult = () => currentAggregate(sessions, ranges);
if (JSON.stringify(oldResult()) !== JSON.stringify(newResult())) throw new Error('Las salidas de los algoritmos difieren');
for (let warmup = 0; warmup < 5; warmup += 1) { oldResult(); newResult(); }
const oldTimes = [];
const newTimes = [];
for (let index = 0; index < iterations; index += 1) {
  const order = index % 2 ? [[newResult, newTimes], [oldResult, oldTimes]] : [[oldResult, oldTimes], [newResult, newTimes]];
  for (const [run, samples] of order) {
    const started = performance.now();
    run();
    samples.push(performance.now() - started);
  }
}
const oldMedian = median(oldTimes);
const newMedian = median(newTimes);
console.log(JSON.stringify({
  status: 'RECORD_PERIOD_BENCHMARK_OK', baseRef, sessionCount, recordsPerSession, iterations,
  oldMedianMs: Number(oldMedian.toFixed(3)), newMedianMs: Number(newMedian.toFixed(3)),
  deltaPercent: Number(((newMedian / oldMedian - 1) * 100).toFixed(2)),
  outputsEquivalent: true,
}, null, 2));
