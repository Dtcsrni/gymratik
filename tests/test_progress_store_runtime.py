import json
import os
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).parents[1]
STORE = ROOT / "progress-store.js"


FAKE_INDEXEDDB = r"""
function createFakeIndexedDB(initialVersion = 0, initialStoreNames = []) {
  const stores = new Map();
  let version = initialVersion;
  let failNextTransaction = false;
  const transactionModes = [];
  let beforeTransaction = null;
  function makeStore(name, keyPath) {
    const records = new Map();
    const indexes = new Set();
    let getAllCalls = 0;
    let getCalls = 0;
    const store = {
      name, keyPath, records,
      getAllCalls: () => getAllCalls,
      getCalls: () => getCalls,
      indexNames: { contains: index => indexes.has(index) },
      createIndex(index) { indexes.add(index); return { name: index }; },
      put(value) { records.set(value[keyPath], structuredClone(value)); return { result: value[keyPath] }; },
      get(key) { getCalls += 1; const value = structuredClone(records.get(key)); const request = { result: value }; setTimeout(() => request.onsuccess?.(), 0); return request; },
      getAll() { getAllCalls += 1; const request = { result: [] }; setTimeout(() => { request.result = [...records.values()].map(value => structuredClone(value)); request.onsuccess?.(); }, 0); return request; },
      clear() { records.clear(); }, delete(key) { records.delete(key); },
      index(indexName) {
        return { openCursor(range, direction = 'next') {
          const rows = [...records.entries()].filter(([, value]) => range === null || range === undefined || value[indexName] === range.value);
          rows.sort(([leftKey, left], [rightKey, right]) => {
            const leftValue = left[indexName], rightValue = right[indexName];
            const byIndex = leftValue < rightValue ? -1 : leftValue > rightValue ? 1 : 0;
            const byPrimaryKey = String(leftKey).localeCompare(String(rightKey));
            const order = byIndex || byPrimaryKey;
            return direction === 'prev' ? -order : order;
          });
          const request = { result: null };
          let position = 0;
          const next = () => queueMicrotask(() => {
            if (position >= rows.length) { request.result = null; request.onsuccess?.(); return; }
            const [key, value] = rows[position++];
            request.result = { value: structuredClone(value), delete() { records.delete(key); }, continue: next };
            request.onsuccess?.();
          }, 0);
          next();
          return request;
        } };
      },
      openCursor() {
        const rows = [...records.entries()];
        const request = { result: null };
        let position = 0;
        const next = () => setTimeout(() => {
          if (position >= rows.length) { request.result = null; request.onsuccess?.(); return; }
          const [key, value] = rows[position++];
          request.result = { value: structuredClone(value), update(nextValue) { records.set(key, structuredClone(nextValue)); }, continue: next };
          request.onsuccess?.();
        }, 0);
        next();
        return request;
      }
    };
    return store;
  }
  initialStoreNames.forEach(name => stores.set(name, makeStore(name, 'key')));
  const db = {
    get objectStoreNames() { return { contains: name => stores.has(name), [Symbol.iterator]: function* () { yield* stores.keys(); } }; },
    createObjectStore(name, options = {}) { const store = makeStore(name, options.keyPath); stores.set(name, store); return store; },
    deleteObjectStore(name) { stores.delete(name); },
    transaction(names, mode = 'readonly') {
      transactionModes.push(mode);
      beforeTransaction?.(names, mode);
      const snapshot = mode === 'readwrite'
        ? new Map([...stores].map(([name, store]) => [name, new Map([...store.records].map(([key, value]) => [key, structuredClone(value)]))]))
        : null;
      const rollback = () => {
        if (!snapshot) return;
        snapshot.forEach((records, name) => {
          const store = stores.get(name);
          if (!store) return;
          store.records.clear();
          records.forEach((value, key) => store.records.set(key, structuredClone(value)));
        });
      };
      const tx = { objectStore(name) { if (!stores.has(name)) throw new Error(`missing ${name}`); return stores.get(name); }, abort() { rollback(); tx.error = new Error('aborted'); tx.onabort?.(); } };
      const shouldFail = failNextTransaction;
      failNextTransaction = false;
      setTimeout(() => {
        if (shouldFail) {
          rollback();
          tx.error = new Error('simulated transaction failure');
          tx.onerror?.();
          tx.onabort?.();
          return;
        }
        tx.oncomplete?.();
      }, 100);
      return tx;
    }, close() {}
  };
  return {
    _stores: stores,
    _transactionModes: transactionModes,
    _setBeforeTransactionHook(hook) { beforeTransaction = hook; },
    failNextTransaction() { failNextTransaction = true; },
    open(_name, requestedVersion) {
      const request = { result: db, error: null };
      setTimeout(() => {
        const oldVersion = version;
        if (requestedVersion > version) {
          version = requestedVersion;
          request.transaction = { objectStore(name) { return stores.get(name); } };
          request.onupgradeneeded?.({ oldVersion, newVersion: requestedVersion });
        }
        setTimeout(() => request.onsuccess?.(), 0);
      }, 0);
      return request;
    }
  };
}
"""


def run_node(command, *args, **kwargs):
    if isinstance(command, list) and len(command) >= 3 and command[0] == "node" and command[1] == "-e":
        script = command[2]
        script = FAKE_INDEXEDDB + "\n" + script.replace(
            "vm.runInNewContext(source,",
            "if (!window.indexedDB) window.indexedDB = createFakeIndexedDB();\nif (!window.IDBKeyRange) window.IDBKeyRange = { only(value) { return { value }; } };\nvm.runInNewContext(source,",
        )
        command = [command[0], command[1], script, *command[3:]]
    return subprocess.run(command, *args, **kwargs)


class ProgressStoreRuntimeTests(unittest.TestCase):
    def test_home_snapshot_reads_dashboard_and_recent_history_together(self):
        script = r"""
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
const indexedDB = createFakeIndexedDB();
const localStorage = { getItem() { return null; }, setItem() {}, removeItem() {} };
const window = {
  indexedDB,
  GymratikInstallGate: { isInstalled() { return true; } },
  CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } },
  dispatchEvent() {}, localStorage
};
const delayedTransactionCompletion = (callback, delay = 0, ...args) => setTimeout(callback, delay === 10 ? 300 : delay, ...args);
vm.runInNewContext(source, { window, CustomEvent: window.CustomEvent, localStorage, navigator: {}, console, Date, Math, setTimeout: delayedTransactionCompletion, clearTimeout });
(async () => {
  const startedAt = Date.now() - 1000;
  await window.TrainingProgressStore.capture({ routineId: 'day1', state: {
    e1s1: true,
    __performance: { '1': { e1s1: { reps: 10, load: 40, loadUnit: 'kg' } } },
    __timing: { sessionStartedAt: startedAt, warmup: { phase: 'done' } }
  } });
  const cutoff = Date.now() - 56 * 24 * 60 * 60 * 1000;
  const sessions = indexedDB._stores.get('sessions').records;
  const summaries = indexedDB._stores.get('sessionDashboardSummary').records;
  const analysis = indexedDB._stores.get('sessionAnalysisSummary').records;
  const addCompactRows = session => {
    summaries.set(session.sessionId, { sessionId: session.sessionId, routineId: session.routineId, startedAt: session.startedAt, endedAt: session.endedAt, updatedAt: session.updatedAt || session.endedAt || session.startedAt, historySortAt: -(session.updatedAt || session.endedAt || session.startedAt), status: session.status, completionKind: session.completionKind, completedSeries: session.completedSeries, totalSeries: session.totalSeries, warmupCompleted: session.warmupCompleted === true });
    analysis.set(session.sessionId, { sessionId: session.sessionId, routineId: session.routineId, startedAt: session.startedAt, startedSortAt: -session.startedAt, endedAt: session.endedAt, status: session.status, completionKind: session.completionKind, completedSeries: session.completedSeries, totalSeries: session.totalSeries, warmupCompleted: session.warmupCompleted === true, analysisExerciseIds: [], analysisSetCount: 0, analysisReliable: false });
  };
  for (let index = 0; index < 105; index += 1) {
    const updatedAt = Date.now() - index * 60 * 60 * 1000;
    const sessionId = `recent-${index}`;
    const session = { sessionId, routineId: 'day2', startedAt: updatedAt, endedAt: updatedAt, updatedAt, historySortAt: -updatedAt, startedSortAt: -updatedAt, status: 'completed', completionKind: 'complete', completedSeries: 1, totalSeries: 23 };
    sessions.set(sessionId, structuredClone(session));
    addCompactRows(session);
  }
  const oldUpdatedAt = Date.now() - 70 * 24 * 60 * 60 * 1000;
  sessions.set('outside-window', { sessionId: 'outside-window', routineId: 'day3', startedAt: oldUpdatedAt, updatedAt: oldUpdatedAt, historySortAt: -oldUpdatedAt, startedSortAt: -oldUpdatedAt, status: 'completed', completionKind: 'complete', completedSeries: 22, totalSeries: 22 });
  addCompactRows({ sessionId: 'outside-window', routineId: 'day3', startedAt: oldUpdatedAt, endedAt: oldUpdatedAt, status: 'completed', completionKind: 'complete', completedSeries: 22, totalSeries: 22 });
  const recentStart = Date.now() - 3 * 24 * 60 * 60 * 1000;
  sessions.set('late-update', { sessionId: 'late-update', routineId: 'day4', startedAt: recentStart, endedAt: recentStart + 3600000, updatedAt: oldUpdatedAt, historySortAt: -oldUpdatedAt, startedSortAt: -recentStart, status: 'completed', completionKind: 'complete', completedSeries: 1, totalSeries: 22 });
  addCompactRows({ sessionId: 'late-update', routineId: 'day4', startedAt: recentStart, endedAt: recentStart + 3600000, updatedAt: oldUpdatedAt, status: 'completed', completionKind: 'complete', completedSeries: 1, totalSeries: 22 });
  const recentEdit = Date.now();
  sessions.set('recent-update-old-session', { sessionId: 'recent-update-old-session', routineId: 'day3', startedAt: oldUpdatedAt, endedAt: oldUpdatedAt + 3600000, updatedAt: recentEdit, historySortAt: -recentEdit, startedSortAt: -oldUpdatedAt, status: 'completed', completionKind: 'complete', completedSeries: 1, totalSeries: 22 });
  addCompactRows({ sessionId: 'recent-update-old-session', routineId: 'day3', startedAt: oldUpdatedAt, endedAt: oldUpdatedAt + 3600000, updatedAt: recentEdit, status: 'completed', completionKind: 'complete', completedSeries: 1, totalSeries: 22 });
  const reads = [];
  indexedDB._setBeforeTransactionHook((names, mode) => { if (mode === 'readonly') reads.push([...names].sort()); });
  const snapshot = await window.TrainingProgressStore.getHomeSnapshot(cutoff);
  assert.strictEqual(snapshot.dashboard.recordedSeries, 130, 'dashboard snapshot still includes all completed and active records');
  assert.strictEqual(snapshot.history.length, 100, 'display history remains bounded to 100 recent rows');
  assert.strictEqual(snapshot.history.slice(0, 8).some(session => session.performance?.length === 1), true, 'visible home cards retain detailed performance records');
  assert.strictEqual(snapshot.history.slice(8).every(session => !Object.prototype.hasOwnProperty.call(session, 'performance')), true, 'history summaries beyond the visible cards stay compact');
  assert.strictEqual(snapshot.analysisHistory.length, 107, 'recommendation history includes every session started in the requested time window');
  assert.strictEqual(snapshot.analysisHistory.some(session => session.sessionId === 'recent-104'), true, 'rows beyond display limit remain available to the algorithm');
  assert.strictEqual(snapshot.analysisHistory.some(session => session.sessionId === 'late-update'), true, 'session start time, not a stale update time, defines the recommendation window');
  assert.strictEqual(snapshot.analysisHistory.some(session => session.sessionId === 'recent-update-old-session'), false, 'a recent edit does not make an older workout part of the recommendation window');
  assert.strictEqual(snapshot.history.length, 100, 'visible history remains independently bounded by the update-time index');
  assert.strictEqual(snapshot.history.some(session => session.sessionId === 'recent-update-old-session'), true, 'recent edits still appear in the visible update-ordered history');
  assert.strictEqual(snapshot.history.some(session => session.sessionId === 'late-update'), false, 'old update time does not move a recent workout into the visible history order');
  assert.strictEqual(snapshot.analysisHistory.some(session => session.sessionId === 'outside-window'), false, 'older rows stop at the IndexedDB history index cutoff');
  assert.strictEqual(snapshot.analysisHistory.every(session => !Object.prototype.hasOwnProperty.call(session, 'performance')), true, 'recommendation reads contain compact analysis metadata instead of full session details');
  assert.strictEqual(snapshot.analysisHistory.some(session => session.analysisReliable && session.analysisExerciseIds.length === 1), true, 'the compact migration projection retains valid exercise attribution');
  assert.strictEqual(snapshot.history[0].status, 'completed');
  const aggregate = reads.find(names => names.includes('sessionDashboardSummary') && names.includes('sessions'));
  assert.ok(aggregate, 'dashboard summary and detailed history share one readonly transaction');
  assert.deepStrictEqual(aggregate, ['activity', 'routineProgress', 'sessionAnalysisSummary', 'sessionDashboardSummary', 'sessions']);
  console.log(JSON.stringify({ ok: true, readonlyTransactions: reads.length }));
})().catch(error => { console.error(error); process.exit(1); });
"""
        result = run_node(["node", "-e", script, str(STORE)], cwd=ROOT, check=False, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["ok"], True)

    def test_session_projections_stay_in_sync_across_capture_edit_import_and_clear(self):
        script = r"""
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
const indexedDB = createFakeIndexedDB();
const window = {
  indexedDB,
  GymratikInstallGate: { isInstalled() { return true; } },
  CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } },
  dispatchEvent() {},
  localStorage: { getItem() { return null; }, setItem() {}, removeItem() {} }
};
vm.runInNewContext(source, { window, CustomEvent: window.CustomEvent, localStorage: window.localStorage, navigator: {}, console, Date, Math, setTimeout, clearTimeout });
const stores = () => Object.fromEntries(['sessions', 'sessionDashboardSummary', 'sessionAnalysisSummary'].map(name => [name, indexedDB._stores.get(name).records]));
const state = (startedAt, keys) => ({
  ...Object.fromEntries(keys.map(key => [key, true])),
  __timing: { sessionStartedAt: startedAt, warmup: { phase: 'done' } },
  __performance: { '1': Object.fromEntries(keys.map((setKey, index) => [setKey, { title: 'Jalón', reps: 10 + index, load: 40, loadUnit: 'kg' }])) }
});
(async () => {
  const startedAt = Date.now() - 1000;
  await window.TrainingProgressStore.capture({ routineId: 'day1', state: state(startedAt, ['e1s1']) });
  let db = stores();
  const sessionId = [...db.sessions.keys()][0];
  assert.strictEqual(db.sessions.size, 1);
  assert.strictEqual(db.sessionDashboardSummary.size, 1);
  assert.strictEqual(db.sessionAnalysisSummary.size, 1);
  assert.strictEqual(db.sessionAnalysisSummary.get(sessionId).analysisReliable, true);
  assert.strictEqual(db.sessionAnalysisSummary.get(sessionId).analysisSetCount, 1);

  await window.TrainingProgressStore.capture({ routineId: 'day1', state: state(startedAt, ['e1s1', 'e1s2']) });
  db = stores();
  assert.strictEqual(db.sessions.size, 1, 'editing a session updates its canonical row instead of duplicating it');
  assert.strictEqual(db.sessionDashboardSummary.get(sessionId).completedSeries, 2);
  assert.strictEqual(db.sessionAnalysisSummary.get(sessionId).analysisSetCount, 2);
  assert.deepStrictEqual(Array.from(db.sessionAnalysisSummary.get(sessionId).analysisExerciseIds), ['1', '1']);

  const backup = await window.TrainingProgressStore.exportData();
  await window.TrainingProgressStore.importData(backup);
  db = stores();
  assert.strictEqual(db.sessions.size, 1);
  assert.strictEqual(db.sessionDashboardSummary.get(sessionId).completedSeries, 2);
  assert.strictEqual(db.sessionAnalysisSummary.get(sessionId).analysisSetCount, 2, 'import rebuilds the derived recommendation projection');

  await window.TrainingProgressStore.clearAll();
  db = stores();
  assert.strictEqual(db.sessions.size, 0);
  assert.strictEqual(db.sessionDashboardSummary.size, 0);
  assert.strictEqual(db.sessionAnalysisSummary.size, 0);
  console.log(JSON.stringify({ ok: true }));
})().catch(error => { console.error(error); process.exit(1); });
"""
        result = run_node(["node", "-e", script, str(STORE)], cwd=ROOT, check=False, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_history_window_uses_started_index_without_the_display_limit(self):
        script = r"""
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
const indexedDB = createFakeIndexedDB();
const localStorage = { getItem() { return null; }, setItem() {}, removeItem() {} };
const window = {
  indexedDB,
  GymratikInstallGate: { isInstalled() { return true; } },
  CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } },
  dispatchEvent() {}, localStorage
};
vm.runInNewContext(source, { window, CustomEvent: window.CustomEvent, localStorage, navigator: {}, console, Date, Math, setTimeout, clearTimeout });
(async () => {
  await window.TrainingProgressStore.getDashboard();
  const cutoff = Date.now() - 180 * 24 * 60 * 60 * 1000;
  const now = Date.now();
  const sessions = indexedDB._stores.get('sessions').records;
  for (let index = 0; index < 65; index += 1) {
    const startedAt = now - index * 24 * 60 * 60 * 1000;
    const sessionId = `window-${index}`;
    sessions.set(sessionId, { sessionId, routineId: 'day1', startedAt, updatedAt: startedAt, historySortAt: -startedAt, startedSortAt: -startedAt, status: 'completed', completionKind: 'complete', completedSeries: 1 });
  }
  const olderStart = now - 220 * 24 * 60 * 60 * 1000;
  sessions.set('edited-old-session', { sessionId: 'edited-old-session', routineId: 'day2', startedAt: olderStart, updatedAt: now, historySortAt: -now, startedSortAt: -olderStart, status: 'completed', completionKind: 'complete', completedSeries: 2 });
  const result = await window.TrainingProgressStore.getHistoryWindow(cutoff);
  const rows = result.window;
  assert.strictEqual(rows.length, 65, 'the date-window query returns every matching session beyond the 50-row display limit');
  assert.ok(rows.every(session => session.startedAt >= cutoff && session.startedAt <= now), 'rows are bounded by workout start, not later update time');
  assert.ok(rows.every(session => !Object.prototype.hasOwnProperty.call(session, 'startedSortAt') && !Object.prototype.hasOwnProperty.call(session, 'historySortAt')), 'internal index keys stay private');
  assert.strictEqual(result.recent.length, 50, 'the general history API keeps its current limit');
  console.log(JSON.stringify({ ok: true, windowRows: rows.length, visibleRows: result.recent.length }));
})().catch(error => { console.error(error); process.exit(1); });
"""
        result = run_node(["node", "-e", script, str(STORE)], cwd=ROOT, check=False, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True, "windowRows": 65, "visibleRows": 50})

    def test_storage_status_reports_persistence_support_and_granted_state(self):
        script = r"""
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
async function loadStatus(storage) {
  const window = { GymratikInstallGate: { isInstalled() { return true; } }, localStorage: { getItem() { return null; }, setItem() {}, removeItem() {} } };
  vm.runInNewContext(source, { window, navigator: { storage }, localStorage: window.localStorage, console, Date, Math, setTimeout, clearTimeout });
  return window.TrainingProgressStore.storageStatus();
}
(async () => {
  const active = await loadStatus({ persist: async () => true, persisted: async () => true });
  assert.strictEqual(active.indexedDB, true);
  assert.strictEqual(active.persistenceSupported, true);
  assert.strictEqual(active.persistent, true);
  const unsupported = await loadStatus({});
  assert.strictEqual(unsupported.persistenceSupported, false);
  assert.strictEqual(unsupported.persistent, false);
  console.log(JSON.stringify({ ok: true }));
})().catch(error => { console.error(error); process.exit(1); });
"""
        result = run_node(["node", "-e", script, str(STORE)], cwd=ROOT, check=False, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_dashboard_uses_readonly_expiry_check_without_stale_active_sessions(self):
        script = r"""
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
const indexedDB = createFakeIndexedDB();
const localStorage = { getItem() { return null; }, setItem() {}, removeItem() {} };
const window = {
  indexedDB,
  GymratikInstallGate: { isInstalled() { return true; } },
  CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } },
  dispatchEvent() {}, localStorage
};
vm.runInNewContext(source, { window, CustomEvent: window.CustomEvent, localStorage, navigator: {}, console, Date, Math, setTimeout, clearTimeout });
(async () => {
  await window.TrainingProgressStore.getDashboard();
  await window.TrainingProgressStore.getHistory(5);
  await window.TrainingProgressStore.getRoutineState('day1');
  assert.ok(indexedDB._transactionModes.length > 0);
  assert.ok(indexedDB._transactionModes.every(mode => mode === 'readonly'), 'dashboard reads must not open a write transaction when there is no stale active session');
  console.log(JSON.stringify({ ok: true, transactionModes: indexedDB._transactionModes }));
})().catch(error => { console.error(error); process.exit(1); });
"""
        result = run_node(["node", "-e", script, str(STORE)], cwd=ROOT, check=False, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["ok"], True)

    def test_expiry_revalidates_concurrent_session_replacement_and_updates_old_summary(self):
        script = r"""
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
const indexedDB = createFakeIndexedDB();
const localStorage = { getItem() { return null; }, setItem() {}, removeItem() {} };
const window = {
  indexedDB,
  GymratikInstallGate: { isInstalled() { return true; } },
  CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } },
  dispatchEvent() {}, localStorage
};
vm.runInNewContext(source, { window, CustomEvent: window.CustomEvent, localStorage, navigator: {}, console, Date, Math, setTimeout, clearTimeout });
(async () => {
  await window.TrainingProgressStore.getDashboard();
  const oldStartedAt = Date.now() - 2 * 24 * 60 * 60 * 1000;
  const oldSessionId = `day1:${oldStartedAt}`;
  const oldProgress = { routineId:'day1', sessionId:oldSessionId, sessionStartedAt:oldStartedAt, sessionEndedAt:0, sessionEndReason:'active', doneSeries:2, totalSeries:23, updatedAt:oldStartedAt, snapshot:{__timing:{sessionStartedAt:oldStartedAt}} };
  const oldSession = { sessionId:oldSessionId, routineId:'day1', startedAt:oldStartedAt, endedAt:0, status:'active', completionKind:'active', completedSeries:2, totalSeries:23, updatedAt:oldStartedAt };
  indexedDB._stores.get('routineProgress').records.set('day1', structuredClone(oldProgress));
  indexedDB._stores.get('sessions').records.set(oldSessionId, structuredClone(oldSession));
  indexedDB._stores.get('sessionDashboardSummary').records.set(oldSessionId, structuredClone(oldSession));
  indexedDB._setBeforeTransactionHook((names, mode) => {
    if (mode !== 'readwrite' || !names.includes('routineProgress')) return;
    indexedDB._setBeforeTransactionHook(null);
    const now = Date.now();
    const newSessionId = `day1:${now}`;
    const current = { ...oldProgress, sessionId:newSessionId, sessionStartedAt:now, updatedAt:now, snapshot:{__timing:{sessionStartedAt:now}} };
    const newSession = { ...oldSession, sessionId:newSessionId, startedAt:now, updatedAt:now };
    indexedDB._stores.get('routineProgress').records.set('day1', structuredClone(current));
    indexedDB._stores.get('sessions').records.set(newSessionId, structuredClone(newSession));
    indexedDB._stores.get('sessionDashboardSummary').records.set(newSessionId, structuredClone(newSession));
  });
  await window.TrainingProgressStore.getDashboard();
  const current = indexedDB._stores.get('routineProgress').records.get('day1');
  const oldStored = indexedDB._stores.get('sessions').records.get(oldSessionId);
  const oldSummary = indexedDB._stores.get('sessionDashboardSummary').records.get(oldSessionId);
  assert.notStrictEqual(current.sessionId, oldSessionId, 'concurrent current progress must not be overwritten by expiry');
  assert.strictEqual(current.sessionEndReason, 'active');
  assert.strictEqual(oldStored.status, 'expired');
  assert.strictEqual(oldSummary.status, 'expired', 'the old summary follows its canonical session');
  console.log(JSON.stringify({ ok: true }));
})().catch(error => { console.error(error); process.exit(1); });
"""
        result = run_node(["node", "-e", script, str(STORE)], cwd=ROOT, check=False, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["ok"], True)

    def test_warmup_load_history_round_trips_in_v3_backup_and_accepts_older_v3_sessions(self):
        script = r"""
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
const values = new Map();
const localStorage = {
  getItem(key) { return values.has(key) ? values.get(key) : null; },
  setItem(key, value) { values.set(key, String(value)); },
  removeItem(key) { values.delete(key); }
};
const window = {
  GymratikInstallGate: { isInstalled() { return true; } },
  CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } },
  dispatchEvent() {}, localStorage
};
vm.runInNewContext(source, { window, CustomEvent: window.CustomEvent, localStorage, navigator: {}, console, Date, Math, setTimeout, clearTimeout });
(async () => {
  const startedAt = Date.now() - 60_000;
  await window.TrainingProgressStore.capture({ routineId: 'day1', state: {
    __timing: { sessionStartedAt: startedAt },
    __warmupPerformance: {
      '1': { load: 17.89, loadUnit: 'kg', completedAt: startedAt + 1 },
      '2': { load: 35, loadUnit: 'lb', loadKg: 999, completedAt: startedAt + 2 },
      '3': { load: 2501, loadUnit: 'kg', completedAt: startedAt + 3 },
      '4': { load: null, loadUnit: 'kg', completedAt: startedAt + 4 }
    }
  } });
  const captured = await window.TrainingProgressStore.getHistory(100);
  assert.strictEqual(captured.length, 1);
  assert.deepStrictEqual(JSON.parse(JSON.stringify(captured[0].warmupPerformance.map(record => [record.exerciseId, record.load, record.loadUnit]))), [
    ['1', 17.89, 'kg'], ['2', 35, 'lb']
  ], 'only valid selected approximation weights are kept');
  assert.ok(Math.abs(captured[0].warmupPerformance[1].loadKg - 35 * 0.45359237) < 1e-10, 'lb values are converted from the selected amount');
  const backup = await window.TrainingProgressStore.exportData();
  assert.strictEqual(backup.schemaVersion, 5);
  assert.strictEqual(backup.data.sessions[0].warmupPerformance.length, 2);
  await window.TrainingProgressStore.importData(backup);
  const restored = await window.TrainingProgressStore.getHistory(100);
  assert.deepStrictEqual(JSON.parse(JSON.stringify(restored[0].warmupPerformance.map(record => [record.exerciseId, record.load, record.loadUnit]))), [
    ['1', 17.89, 'kg'], ['2', 35, 'lb']
  ], 'import restores approximation history without changing the selected values');
  const olderV3 = JSON.parse(JSON.stringify(backup));
  olderV3.schemaVersion = 3;
  delete olderV3.data.sessions[0].warmupPerformance;
  await window.TrainingProgressStore.importData(olderV3);
  const olderRestored = await window.TrainingProgressStore.getHistory(100);
  assert.deepStrictEqual(JSON.parse(JSON.stringify(olderRestored[0].warmupPerformance)), [], 'older schema-v3 sessions without approximation history remain importable');
  console.log(JSON.stringify({ ok: true }));
})().catch(error => { console.error(error); process.exit(1); });
"""
        result = run_node(["node", "-e", script, str(STORE)], cwd=ROOT, check=False, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_storage_health_probe_round_trips_and_removes_only_its_temporary_meta_record(self):
        script = r"""
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
const records = new Map(), stores = new Map();
function makeStore(name) {
  return {
    name, indexNames: { contains() { return false; } }, createIndex() {},
    put(value) { records.set(`${name}:${value.key || value.routineId || value.sessionId || value.activityKey || value.profileId}`, value); },
    get(key) { const request = { result: records.get(`${name}:${key}`) }; return request; },
    delete(key) { records.delete(`${name}:${key}`); }, clear() {}, getAll() { return { result: [] }; },
    openCursor() { const request = { result: null }; setTimeout(() => request.onsuccess?.(), 0); return request; },
    index() { return { openCursor() { return { result: null }; } }; }
  };
}
const db = {
  get objectStoreNames() { return { contains: name => stores.has(name), [Symbol.iterator]: function* () { yield* stores.keys(); } }; },
  createObjectStore(name) { stores.set(name, makeStore(name)); return stores.get(name); },
  transaction(names) { const tx = { objectStore(name) { if (!stores.has(name)) throw new Error(`missing ${name}`); return stores.get(name); } }; setTimeout(() => tx.oncomplete?.(), 0); return tx; }, close() {}
};
const window = {
  GymratikInstallGate: { isInstalled() { return true; } },
  CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } }, dispatchEvent() {},
  localStorage: { getItem() { return null; }, setItem() {}, removeItem() {} },
  indexedDB: { open() { const request = { result: db, transaction: { objectStore(name) { return stores.get(name); } } }; setTimeout(() => { request.onupgradeneeded({ oldVersion: 0 }); setTimeout(() => request.onsuccess(), 0); }, 0); return request; } }
};
vm.runInNewContext(source, { window, CustomEvent: window.CustomEvent, localStorage: window.localStorage, navigator: {}, console, Date, Math, setTimeout, clearTimeout });
(async () => {
  const result = await window.TrainingProgressStore.checkStorage();
  assert.strictEqual(result.indexedDB, true);
  assert.strictEqual([...records.keys()].some(key => key.includes('health-check-')), false, 'temporary check record must be removed in the same transaction');
  assert.deepStrictEqual([...stores.keys()].sort(), ['activity', 'meta', 'profiles', 'routineArchive', 'routineProgress', 'sessionAnalysisSummary', 'sessionDashboardSummary', 'sessions']);
  console.log(JSON.stringify({ ok: true }));
})().catch(error => { console.error(error); process.exit(1); });
"""
        result = run_node(["node", "-e", script, str(STORE)], cwd=ROOT, check=False, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_legacy_snapshot_without_date_is_archived_in_indexeddb_and_removed_from_local_storage(self):
        script = r"""
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
const storage = new Map([['fitlovers-day3-series-v1', JSON.stringify({ e1s1: true, __timing: { sessionStartedAt: 0, sessionEndedAt: 0 } })]]);
const window = { GymratikInstallGate: { isInstalled() { return true; } },
  CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } }, dispatchEvent() {},
  localStorage: { getItem(key) { return storage.get(key) ?? null; }, setItem(key, value) { storage.set(key, String(value)); }, removeItem(key) { storage.delete(key); } }
};
const context = { window, CustomEvent: window.CustomEvent, localStorage: window.localStorage, navigator: {}, console, Date, setTimeout, clearTimeout };
vm.runInNewContext(source, context);
(async () => {
  const dashboard = await window.TrainingProgressStore.getDashboard();
  assert.strictEqual(storage.has('fitlovers-day3-series-v1'), false, 'legacy snapshot must be removed only after its database migration');
  const archive = (await window.TrainingProgressStore.exportData()).data.archives;
  assert.strictEqual(archive.find(item => item.routineId === 'day3')?.snapshot.e1s1, true, 'ambiguous legacy data must be archived in IndexedDB');
  assert.strictEqual(dashboard.routines.find(row => row.routineId === 'day3').doneSeries, 0);
  storage.set('fitlovers-day3-series-v1', JSON.stringify({ e1s2: true, __skippedExercises: {}, __timing: { sessionStartedAt: 0 } }));
  await window.TrainingProgressStore.getDashboard();
  await window.TrainingProgressStore.getDashboard();
  const repeatedArchive = (await window.TrainingProgressStore.exportData()).data.archives.filter(item => item.routineId === 'day3');
  assert.strictEqual(repeatedArchive.length, 2, 'later snapshots append without replacing retained data');
  assert.strictEqual(repeatedArchive.some(item => item.snapshot.e1s1 === true), true);
  assert.strictEqual(repeatedArchive.some(item => item.snapshot.e1s2 === true), true);
  console.log(JSON.stringify({ ok: true }));
})().catch(error => { console.error(error); process.exit(1); });
"""
        result = run_node(["node", "-e", script, str(STORE)], cwd=ROOT, check=False, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_migration_keeps_active_full_snapshot_and_archives_completed_previous_week_session(self):
        script = r"""
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
const today = Date.now();
const oldStartedAt = today - 8 * 24 * 60 * 60 * 1000;
const oldSessionId = `day2:${oldStartedAt}`;
const week = new Date(); week.setHours(0,0,0,0); week.setDate(week.getDate()-((week.getDay()+6)%7));
const currentWeek = `${week.getFullYear()}-${String(week.getMonth()+1).padStart(2,'0')}-${String(week.getDate()).padStart(2,'0')}`;
const snapshots = {
  'fitlovers-day2-series-v1': JSON.stringify({ e1s1: true, __routineWeek: currentWeek, __timing: { sessionStartedAt: oldStartedAt, sessionEndedAt: oldStartedAt + 3600000, warmup: { phase: 'done' } } }),
  'fitlovers-day3-series-v1': JSON.stringify({ e1s1: true, e1s2: true, __routineWeek: '2026-09-28', __performance: { '1': { e1s1: { reps: 10, load: 40, loadUnit: 'kg' } } }, __timing: { sessionStartedAt: today, sessionEndedAt: 0, warmup: { phase: 'done' }, exercises: { '1': { startedAt: today, seriesTimes: [45000] } } } })
};
let fallback = JSON.stringify({ progress: {
  day2: { routineId: 'day2', doneSeries: 20, totalSeries: 20, sessionStartedAt: oldStartedAt, sessionEndedAt: oldStartedAt + 3600000, updatedAt: oldStartedAt + 3600000 },
  day3: { routineId: 'day3', weekKey: currentWeek, doneSeries: 15, totalSeries: 22, sessionStartedAt: oldStartedAt, sessionEndedAt: 0, updatedAt: Date.now() }
}, sessions: { [oldSessionId]: { sessionId: oldSessionId, routineId: 'day2', startedAt: oldStartedAt, endedAt: oldStartedAt + 3600000, completedSeries: 20, totalSeries: 20, status: 'completed', updatedAt: oldStartedAt + 3600000 } }, activity: {} });
const window = { GymratikInstallGate: { isInstalled() { return true; } },
  CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } }, dispatchEvent() {},
  localStorage: { getItem(key) { return key === 'entrenamiento-progress-fallback-v3' ? fallback : snapshots[key] ?? null; }, setItem(key, value) { if (key === 'entrenamiento-progress-fallback-v3') fallback = value; else snapshots[key] = value; }, removeItem(key) { if (key === 'entrenamiento-progress-fallback-v3') fallback = null; else delete snapshots[key]; } }
};
const context = { window, CustomEvent: window.CustomEvent, localStorage: window.localStorage, navigator: {}, console, Date, setTimeout, clearTimeout };
vm.runInNewContext(source, context);
(async () => {
  const dashboard = await window.TrainingProgressStore.getDashboard();
  assert.strictEqual(snapshots['fitlovers-day2-series-v1'], undefined, 'migrated source snapshot is removed from localStorage');
  assert.strictEqual(snapshots['fitlovers-day3-series-v1'], undefined, 'migrated active snapshot is removed from localStorage');
  const exported = await window.TrainingProgressStore.exportData();
  const archive = exported.data.archives.find(item => item.routineId === 'day2');
  assert.strictEqual(archive.snapshot.e1s1, true, 'completed prior-week snapshot must be archived before its current view rolls off');
  assert.strictEqual(archive.recordedWeek < currentWeek, true, 'archive retains the originating week');
  const todaySnapshot = await window.TrainingProgressStore.getRoutineState('day3');
  assert.strictEqual(todaySnapshot.e1s1, true, 'a session started today must be preserved');
  assert.strictEqual(todaySnapshot.e1s2, true, 'all completed sets from today must survive migration');
  assert.strictEqual(todaySnapshot.__performance['1'].e1s1.load, 40, 'saved performance must survive migration');
  assert.strictEqual(todaySnapshot.__timing.exercises['1'].seriesTimes[0], 45000, 'timings must survive migration');
  assert.strictEqual(dashboard.routines.find(row => row.routineId === 'day2').doneSeries, 0);
  const todayProgress = dashboard.routines.find(row => row.routineId === 'day3');
  assert.strictEqual(todayProgress.doneSeries, 2);
  assert.strictEqual(todayProgress.sessionStartedAt, today, 'the local today timestamp must override a stale central summary');
  assert.ok((await window.TrainingProgressStore.exportData()).data.sessions.some(session => session.sessionId === oldSessionId), 'completed history must remain intact');
  console.log(JSON.stringify({ ok: true }));
})().catch(error => { console.error(error); process.exit(1); });
"""
        result = run_node(["node", "-e", script, str(STORE)], cwd=ROOT, check=False, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_active_previous_date_session_expires_but_keeps_its_saved_state(self):
        script = r"""
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
const startedAt = Date.now() - 8 * 24 * 60 * 60 * 1000;
const currentStartedAt = Date.now() - 60 * 1000;
const endedAt = startedAt + 60 * 60 * 1000;
const oldSession = `day1:${startedAt}`;
const currentWeek = new Date(); currentWeek.setHours(0,0,0,0); currentWeek.setDate(currentWeek.getDate() - ((currentWeek.getDay()+6)%7));
const weekKey = `${currentWeek.getFullYear()}-${String(currentWeek.getMonth()+1).padStart(2,'0')}-${String(currentWeek.getDate()).padStart(2,'0')}`;
const fallback = JSON.stringify({
  progress: {
    day1: { routineId: 'day1', sessionId: oldSession, weekKey, doneSeries: 20, totalSeries: 20, sessionStartedAt: startedAt, sessionEndedAt: endedAt, updatedAt: Date.now() },
    day2: { routineId: 'day2', weekKey, doneSeries: 2, totalSeries: 20, sessionStartedAt: currentStartedAt, sessionEndedAt: 0, updatedAt: Date.now() },
    day3: { routineId: 'day3', sessionId: `day3:${startedAt}`, weekKey, doneSeries: 1, totalSeries: 20, sessionStartedAt: startedAt, sessionEndedAt: 0, updatedAt: Date.now() }
  },
  sessions: { [oldSession]: { sessionId: oldSession, routineId: 'day1', startedAt, endedAt, status: 'completed', completedSeries: 20, totalSeries: 20, updatedAt: endedAt } },
  activity: {}
});
const window = { GymratikInstallGate: { isInstalled() { return true; } },
  CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } }, dispatchEvent() {},
  localStorage: { getItem() { return fallback; }, setItem() {} }
};
const context = { window, CustomEvent: window.CustomEvent, localStorage: window.localStorage, navigator: {}, console, Date, setTimeout, clearTimeout };
vm.runInNewContext(source, context);
window.TrainingProgressStore.getDashboard().then(async dashboard => {
  assert.strictEqual(dashboard.routines.find(row => row.routineId === 'day1').doneSeries, 0);
  assert.strictEqual(dashboard.routines.find(row => row.routineId === 'day2').doneSeries, 2);
  assert.strictEqual(dashboard.routines.find(row => row.routineId === 'day3').doneSeries, 0, 'an unfinished session from a previous date is not current progress');
  assert.strictEqual(dashboard.currentSeries, 2);
  assert.strictEqual(dashboard.sessionsCompleted, 1);
  assert.strictEqual(dashboard.recordedSeries, 22, 'old incomplete work does not count as a current session');
  assert.strictEqual(await window.TrainingProgressStore.getRoutineState('day3'), null, 'a previous-date session cannot be continued');
  const expired = (await window.TrainingProgressStore.getHistory(10)).find(session => session.routineId === 'day3');
  assert.strictEqual(expired.status, 'expired', 'the previous-date session remains in history as expired');
  const expiredSummary = window.indexedDB._stores.get('sessionDashboardSummary').records.get(`day3:${startedAt}`);
  assert.strictEqual(expiredSummary.status, 'expired', 'expiration updates the summary in the same transaction as canonical session history');
  console.log(JSON.stringify({ ok: true }));
}).catch(error => { console.error(error); process.exit(1); });
"""
        result = run_node(["node", "-e", script, str(STORE)], cwd=ROOT, check=False, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_unstarted_previous_date_snapshot_is_saved_but_not_resumable(self):
        script = r"""
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
const window = { GymratikInstallGate: { isInstalled() { return true; } },
  CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } }, dispatchEvent() {},
  localStorage: { getItem() { return null; }, setItem() {}, removeItem() {} } };
vm.runInNewContext(source, { window, CustomEvent: window.CustomEvent, localStorage: window.localStorage, navigator: {}, console, Date, Math, setTimeout, clearTimeout });
(async () => {
  await window.TrainingProgressStore.capture({ routineId: 'day4', state: { e1s1: true, __performance: { '1': { e1s1: { reps: 10, load: 80, loadUnit: 'kg' } } } } });
  const db = await new Promise((resolve, reject) => { const request = window.indexedDB.open('entrenamiento-progress', 4); request.onsuccess = () => resolve(request.result); request.onerror = () => reject(request.error); });
  const yesterday = new Date(); yesterday.setDate(yesterday.getDate() - 1); yesterday.setHours(12, 0, 0, 0);
  await new Promise((resolve, reject) => { const tx = db.transaction(['routineProgress'], 'readwrite'); const store = tx.objectStore('routineProgress'); const request = store.get('day4'); request.onsuccess = () => { const record = request.result; record.updatedAt = yesterday.getTime(); record.capturedAt = yesterday.getTime(); store.put(record); }; tx.oncomplete = resolve; tx.onerror = () => reject(tx.error); });
  assert.strictEqual(await window.TrainingProgressStore.getRoutineState('day4'), null, 'week metadata cannot extend resume eligibility into another date');
  const saved = (await window.TrainingProgressStore.exportData()).data.progress.find(record => record.routineId === 'day4');
  assert.strictEqual(saved.snapshot.e1s1, true, 'the dated snapshot remains preserved in IndexedDB');
  assert.strictEqual(saved.performance[0].load, 80);
  console.log(JSON.stringify({ ok: true }));
})().catch(error => { console.error(error); process.exit(1); });
"""
        result = run_node(["node", "-e", script, str(STORE)], cwd=ROOT, check=False, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_legacy_activity_without_start_uses_linked_session_date(self):
        script = r"""
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
const currentWeekStart = new Date();
currentWeekStart.setHours(0, 0, 0, 0);
currentWeekStart.setDate(currentWeekStart.getDate() - ((currentWeekStart.getDay() + 6) % 7));
const startedAt = currentWeekStart.getTime() - 12 * 60 * 60 * 1000;
const today = new Date();
const todayKey = `${today.getFullYear()}-${String(today.getMonth()+1).padStart(2,'0')}-${String(today.getDate()).padStart(2,'0')}`;
const sessionId = `day1:${startedAt}`;
const fallback = JSON.stringify({
  progress: { day1: { routineId: 'day1', sessionId, doneSeries: 22, warmupCompleted: true, sessionStartedAt: startedAt, sessionEndedAt: startedAt + 3600000, updatedAt: Date.now() } },
  sessions: { [sessionId]: { sessionId, routineId: 'day1', startedAt, endedAt: startedAt + 3600000, completedSeries: 22, warmupCompleted: true, status: 'completed', updatedAt: Date.now() } },
  activity: { legacy: { activityKey: 'day1:legacy', routineId: 'day1', sessionId, dayKey: todayKey, capturedAt: Date.now(), completedSeries: 22, warmupCompleted: true, updatedAt: Date.now() } }
});
const window = { GymratikInstallGate: { isInstalled() { return true; } },
  CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } },
  dispatchEvent() {}, localStorage: { getItem() { return fallback; }, setItem() {} }
};
const context = { window, CustomEvent: window.CustomEvent, localStorage: window.localStorage, navigator: {}, console, Date, setTimeout, clearTimeout };
vm.runInNewContext(source, context);
window.TrainingProgressStore.getDashboard().then((dashboard) => {
  assert.strictEqual(dashboard.todaySeries, 0, 'legacy activity must inherit the linked historical session date');
  assert.strictEqual(dashboard.routines[0].doneSeries, 0, 'last-week progress must not appear in this-week routine status');
  assert.strictEqual(dashboard.temporal.otherDay, true, 'latest activity must use its linked session timestamp');
  assert.strictEqual(dashboard.lastActivity, startedAt + 3600000, 'legacy rows must retain the linked session end timestamp');
  console.log(JSON.stringify({ ok: true }));
}).catch((error) => { console.error(error); process.exit(1); });
"""
        result = run_node(
            ["node", "-e", script, str(STORE)], cwd=ROOT, check=False, capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_old_session_recaptured_today_does_not_count_as_training_today(self):
        script = r"""
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
const currentWeekStart = new Date();
currentWeekStart.setHours(0, 0, 0, 0);
currentWeekStart.setDate(currentWeekStart.getDate() - ((currentWeekStart.getDay() + 6) % 7));
const startedAt = currentWeekStart.getTime() - 12 * 60 * 60 * 1000;
const today = new Date();
const todayKey = `${today.getFullYear()}-${String(today.getMonth()+1).padStart(2,'0')}-${String(today.getDate()).padStart(2,'0')}`;
const fallback = JSON.stringify({
  progress: { day1: { routineId: 'day1', doneSeries: 22, warmupCompleted: true, sessionStartedAt: startedAt, sessionEndedAt: startedAt + 3600000, updatedAt: Date.now() } },
  sessions: {},
  activity: { old: { activityKey: 'day1:old', routineId: 'day1', sessionId: `day1:${startedAt}`, dayKey: todayKey, startedAt, capturedAt: Date.now(), completedSeries: 22, warmupCompleted: true, updatedAt: Date.now() } }
});
const window = { GymratikInstallGate: { isInstalled() { return true; } },
  CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } },
  dispatchEvent() {}, localStorage: { getItem() { return fallback; }, setItem() {} }
};
const context = { window, CustomEvent: window.CustomEvent, localStorage: window.localStorage, navigator: {}, console, Date, setTimeout, clearTimeout };
vm.runInNewContext(source, context);
window.TrainingProgressStore.getDashboard().then((dashboard) => {
  assert.strictEqual(dashboard.todaySeries, 0, 'a session started two days ago must not be attributed to today');
  assert.strictEqual(dashboard.routines[0].doneSeries, 0, 'last-week progress must not appear in this-week routine status');
  assert.strictEqual(dashboard.temporal.otherDay, true, 'the last-session label must use the workout date, not its recapture date');
  assert.strictEqual(dashboard.lastActivity, startedAt + 3600000, 'recapturing old progress must retain the original session end timestamp');
  console.log(JSON.stringify({ ok: true }));
}).catch((error) => { console.error(error); process.exit(1); });
"""
        result = run_node(
            ["node", "-e", script, str(STORE)], cwd=ROOT, check=False, capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_weekly_progress_rolls_over_at_local_monday_boundary(self):
        script = r"""
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
const fixedNow = Date.parse('2026-12-28T06:05:00.000Z');
const NativeDate = Date;
class FrozenDate extends NativeDate {
  constructor(...args) { super(...(args.length ? args : [fixedNow])); }
  static now() { return fixedNow; }
}
assert.strictEqual(new NativeDate(fixedNow).getDay(), 1, 'the fixed instant must be Monday in the selected local timezone');
assert.strictEqual(new NativeDate(fixedNow).getHours(), 0, 'the rollover instant must be just after local midnight');
const previousStarted = Date.parse('2026-12-28T05:00:00.000Z');
const previousEnded = Date.parse('2026-12-28T05:30:00.000Z');
const mondayStarted = Date.parse('2026-12-28T06:02:00.000Z');
const window = {
  GymratikInstallGate: { isInstalled() { return true; } },
  CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } },
  dispatchEvent() {},
  localStorage: { getItem() { return null; }, setItem() {}, removeItem() {} }
};
vm.runInNewContext(source, { window, CustomEvent: window.CustomEvent, localStorage: window.localStorage, navigator: {}, console, Date: FrozenDate, Math, setTimeout, clearTimeout });
(async () => {
  await window.TrainingProgressStore.capture({ routineId: 'day1', state: {
    e1s1: true, __timing: { sessionStartedAt: previousStarted, sessionEndedAt: previousEnded, warmup: { phase: 'done' } }
  } });
  await window.TrainingProgressStore.capture({ routineId: 'day2', state: {
    __timing: { sessionStartedAt: mondayStarted, warmup: { phase: 'started', startedAt: mondayStarted } }
  } });
  const exported = await window.TrainingProgressStore.exportData();
  assert.strictEqual(exported.data.progress.find(item => item.routineId === 'day1').weekKey, '2026-12-21', 'Sunday training stays in the prior local week');
  assert.strictEqual(exported.data.progress.find(item => item.routineId === 'day2').weekKey, '2026-12-28', 'Monday training starts the new local week');
  const dashboard = await window.TrainingProgressStore.getDashboard();
  assert.strictEqual(dashboard.routines.find(item => item.routineId === 'day1').doneSeries, 0, 'prior-week series do not roll into Monday');
  assert.strictEqual(dashboard.routines.find(item => item.routineId === 'day2').sessionStartedAt, mondayStarted, 'today session remains current even with zero series');
  assert.strictEqual(await window.TrainingProgressStore.getRoutineState('day1'), null, 'a prior-date workout is not resumable');
  assert.strictEqual((await window.TrainingProgressStore.getHistory(10)).some(item => item.routineId === 'day1' && item.status === 'completed'), true, 'weekly rollover preserves history');
  console.log(JSON.stringify({ ok: true }));
})().catch(error => { console.error(error); process.exit(1); });
"""
        environment = os.environ.copy()
        environment["TZ"] = "America/Mexico_City"
        result = run_node(
            ["node", "-e", script, str(STORE)], cwd=ROOT, env=environment,
            check=False, capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_active_session_started_today_with_zero_sets_is_restored(self):
        script = r"""
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
const window = {
  GymratikInstallGate: { isInstalled() { return true; } },
  CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } },
  dispatchEvent() {},
  localStorage: { getItem() { return null; }, setItem() {}, removeItem() {} }
};
vm.runInNewContext(source, { window, CustomEvent: window.CustomEvent, localStorage: window.localStorage, navigator: {}, console, Date, Math, setTimeout, clearTimeout });
(async () => {
  const startedAt = Date.now() - 60_000;
  await window.TrainingProgressStore.capture({ routineId: 'day3', state: {
    e1s1: false,
    __timing: { sessionStartedAt: startedAt, warmup: { phase: 'done' }, exercises: { '1': { startedAt, seriesTimes: [] } } }
  } });
  const restored = await window.TrainingProgressStore.getRoutineState('day3');
  assert.ok(restored, 'a current-day session can resume before the first work set');
  assert.strictEqual(restored.e1s1, false, 'resume must not invent a completed set');
  assert.strictEqual(restored.__timing.sessionStartedAt, startedAt);
  const dashboard = await window.TrainingProgressStore.getDashboard();
  const row = dashboard.routines.find(item => item.routineId === 'day3');
  assert.strictEqual(row.doneSeries, 0);
  assert.strictEqual(row.sessionStartedAt, startedAt);
  assert.strictEqual(dashboard.currentSeries, 0);
  const session = (await window.TrainingProgressStore.getHistory(10)).find(item => item.routineId === 'day3');
  assert.strictEqual(session.status, 'active');
  assert.strictEqual(session.completedSeries, 0);
  console.log(JSON.stringify({ ok: true }));
})().catch(error => { console.error(error); process.exit(1); });
"""
        result = run_node(
            ["node", "-e", script, str(STORE)], cwd=ROOT,
            check=False, capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_capture_of_historical_session_keeps_its_original_activity_day(self):
        script = r"""
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
let persisted = null;
const window = { GymratikInstallGate: { isInstalled() { return true; } },
  CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } },
  dispatchEvent() {}, localStorage: { getItem() { return persisted; }, setItem(_key, value) { persisted = value; } }
};
const context = { window, CustomEvent: window.CustomEvent, localStorage: window.localStorage, navigator: {}, console, Date, setTimeout, clearTimeout };
vm.runInNewContext(source, context);
(async () => {
  const startedAt = Date.now() - 48 * 60 * 60 * 1000;
  const day = new Date(startedAt);
  const expectedDay = `${day.getFullYear()}-${String(day.getMonth()+1).padStart(2,'0')}-${String(day.getDate()).padStart(2,'0')}`;
  await window.TrainingProgressStore.capture({ routineId: 'day2', state: { e1s1: true, __timing: { sessionStartedAt: startedAt, sessionEndedAt: startedAt + 3600000, sessionEndReason: 'complete', warmup: { phase: 'done' } } } });
  const backup = await window.TrainingProgressStore.exportData();
  assert.strictEqual(backup.data.activity[0].dayKey, expectedDay);
  assert.strictEqual((await window.TrainingProgressStore.getDashboard()).todaySeries, 0);
  console.log(JSON.stringify({ ok: true }));
})().catch((error) => { console.error(error); process.exit(1); });
"""
        result = run_node(
            ["node", "-e", script, str(STORE)], cwd=ROOT, check=False, capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_activity_requires_completed_warmup_and_at_least_one_work_set_for_all_routines(self):
        script = r"""
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
let persisted = null;
const window = { GymratikInstallGate: { isInstalled() { return true; } },
  CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } },
  dispatchEvent() {},
  localStorage: { getItem() { return persisted; }, setItem(_key, value) { persisted = value; } }
};
const context = { window, CustomEvent: window.CustomEvent, localStorage: window.localStorage, navigator: {}, console, Date, setTimeout, clearTimeout };
vm.runInNewContext(source, context);
const store = window.TrainingProgressStore;
(async () => {
  for (const routineId of ['day1', 'day2', 'day3', 'day4']) {
    const start = Date.now();
    const activityCountBefore = (await store.exportData()).data.activity.length;
    await store.capture({ routineId, state: { __timing: { sessionStartedAt: start, warmup: { phase: 'idle' } }, e1s1: true } });
    assert.strictEqual((await store.exportData()).data.activity.length, activityCountBefore, `${routineId}: no activity before warm-up`);
    await store.capture({ routineId, state: { __timing: { sessionStartedAt: start, warmup: { phase: 'done' } } } });
    assert.strictEqual((await store.exportData()).data.activity.length, activityCountBefore, `${routineId}: warm-up alone is not activity`);
    await store.capture({ routineId, state: { __timing: { sessionStartedAt: start, warmup: { phase: 'done' } }, e1s1: true } });
  }
  const backup = await store.exportData();
  assert.strictEqual(backup.data.activity.length, 4);
  assert.ok(backup.data.activity.every((item) => item.warmupCompleted === true && item.completedSeries >= 1));
  assert.strictEqual((await store.getDashboard()).activityDays, 1);
  console.log(JSON.stringify({ ok: true }));
})().catch((error) => { console.error(error); process.exit(1); });
"""
        result = run_node(
            ["node", "-e", script, str(STORE)], cwd=ROOT, check=False, capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_temporal_boundaries_are_classified_without_duplicate_contexts(self):
        script = r"""
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
const window = { GymratikInstallGate: { isInstalled() { return true; } },
  CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } },
  dispatchEvent() {},
  localStorage: { getItem() { return null; }, setItem() {} }
};
const context = { window, CustomEvent: window.CustomEvent, navigator: {}, console, Date, setTimeout, clearTimeout };
vm.runInNewContext(source, context);
const classify = window.TrainingProgressStore.classifyTemporalRelation;
const base = new Date(2026, 8, 19, 12, 34, 0).getTime();
assert.strictEqual(classify(base, base + 30 * 1000), 'same-minute');
assert.strictEqual(classify(base, base + 2 * 60 * 1000), 'same-hour');
assert.strictEqual(classify(base, base + 2 * 60 * 60 * 1000), 'same-day');
assert.strictEqual(classify(base, base + 24 * 60 * 60 * 1000), 'other-day');
console.log(JSON.stringify({ ok: true }));
"""
        result = run_node(
            ["node", "-e", script, str(STORE)],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_malformed_persisted_numbers_do_not_produce_nan_or_undefined_dashboard_values(self):
        script = r"""
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
const fallback = JSON.stringify({
  progress: {
    day1: { routineId: 'day1', doneSeries: 'invalid', completedExercises: undefined, sessionEndedAt: 0, updatedAt: 'invalid' }
  },
  sessions: {
    'day1:bad': { sessionId: 'day1:bad', status: 'completed', completedSeries: 'invalid', updatedAt: 'invalid' }
  },
  activity: {
    bad: { activityKey: 'bad', routineId: 'day1', dayKey: '2026-09-19', completedSeries: 'invalid', updatedAt: 'invalid' }
  }
});
const window = { GymratikInstallGate: { isInstalled() { return true; } },
  CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } },
  dispatchEvent() {},
  localStorage: { getItem() { return fallback; }, setItem() {} }
};
const context = { window, CustomEvent: window.CustomEvent, navigator: {}, console, Date, setTimeout, clearTimeout };
vm.runInNewContext(source, context);
window.TrainingProgressStore.getDashboard().then((dashboard) => {
  assert.strictEqual(dashboard.recordedSeries, 0);
  assert.strictEqual(dashboard.todaySeries, 0);
  assert.strictEqual(dashboard.routines.length, 4);
  assert.strictEqual(dashboard.routines.find((routine) => routine.routineId === 'day4').totalSeries, 22);
  assert.ok(dashboard.routines.every((routine) => Number.isFinite(routine.doneSeries)));
  assert.ok(dashboard.routines.every((routine) => !Object.values(routine).includes(undefined)));
  console.log(JSON.stringify({ ok: true }));
}).catch((error) => { console.error(error); process.exit(1); });
"""
        result = run_node(
            ["node", "-e", script, str(STORE)],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_store_exposes_explicit_reset_operations(self):
        script = r"""
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
const window = { GymratikInstallGate: { isInstalled() { return true; } },
  CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } },
  dispatchEvent() {},
  localStorage: { getItem() { return null; }, setItem() {}, removeItem() {} }
};
const context = { window, CustomEvent: window.CustomEvent, navigator: {}, console, Date, setTimeout, clearTimeout };
vm.runInNewContext(source, context);
assert.strictEqual(typeof window.TrainingProgressStore.clearAll, 'function');
assert.strictEqual(typeof window.TrainingProgressStore.clearRoutine, 'function');
console.log(JSON.stringify({ ok: true }));
"""
        result = run_node(
            ["node", "-e", script, str(STORE)],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_indexeddb_updates_notify_visible_tabs_without_broadcasting_personal_data(self):
        script = r"""
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
const database = createFakeIndexedDB();
const channels = new Set();
class FakeBroadcastChannel {
  constructor(name) { this.name = name; this.onmessage = null; channels.add(this); }
  postMessage(data) {
    for (const peer of channels) {
      if (peer !== this && peer.name === this.name) setTimeout(() => peer.onmessage?.({ data }), 0);
    }
  }
}
function createTab(hidden = false) {
  const events = [];
  const window = {
    indexedDB: database,
    BroadcastChannel: FakeBroadcastChannel,
    GymratikInstallGate: { isInstalled() { return true; } },
    CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } },
    localStorage: { getItem() { return null; }, removeItem() {}, setItem() {} },
    dispatchEvent(event) { events.push(event); }
  };
  const document = { hidden };
  vm.runInNewContext(source, { window, document, CustomEvent: window.CustomEvent, localStorage: window.localStorage, navigator: {}, console, Date, Math, setTimeout, clearTimeout });
  return { events, store: window.TrainingProgressStore };
}
(async () => {
  const sourceTab = createTab();
  const visibleTab = createTab();
  const hiddenTab = createTab(true);
  await sourceTab.store.saveProfile({ displayName: 'Perfil local' });
  await new Promise(resolve => setTimeout(resolve, 0));
  const profileUpdate = visibleTab.events.find(event => event.name === 'training-profile-updated');
  assert.strictEqual(profileUpdate?.detail?.source, 'indexeddb-cross-tab');
  assert.strictEqual(profileUpdate.detail.profile, undefined, 'broadcasts contain only an invalidation, never profile data');
  assert.strictEqual(hiddenTab.events.length, 0, 'hidden pages defer refresh until visibility returns');
  await sourceTab.store.clearAll();
  await new Promise(resolve => setTimeout(resolve, 0));
  assert.strictEqual(visibleTab.events.some(event => event.name === 'training-progress-updated' && event.detail?.source === 'indexeddb-cross-tab'), true);
  assert.strictEqual(hiddenTab.events.length, 0);
  for (const channel of channels) channel.close?.();
  console.log(JSON.stringify({ ok: true }));
})().catch(error => { console.error(error); process.exit(1); });
""";
        result = run_node(
            ["node", "-e", script, str(STORE)],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_routine_reset_archives_full_snapshot_and_closes_session_without_deleting_other_routines(self):
        script = r"""
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
const window = {
  GymratikInstallGate: { isInstalled() { return true; } },
  CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } },
  dispatchEvent() {},
  localStorage: { getItem() { return null; }, setItem() {}, removeItem() {} }
};
vm.runInNewContext(source, { window, CustomEvent: window.CustomEvent, localStorage: window.localStorage, navigator: {}, console, Date, Math, setTimeout, clearTimeout });
(async () => {
  const startedAt = Date.now() - 30_000;
  const current = { e1s1: true, __performance: { '1': { e1s1: { reps: 10, load: 42.5, loadUnit: 'kg' } } }, __timing: { sessionStartedAt: startedAt, warmup: { phase: 'done' }, exercises: { '1': { seriesStartedAt: Date.now() - 5_000, seriesTimes: [5000] } } } };
  await window.TrainingProgressStore.capture({ routineId: 'day1', state: current });
  await window.TrainingProgressStore.capture({ routineId: 'day2', state: { e2s1: true, __timing: { sessionStartedAt: startedAt + 1000, warmup: { phase: 'done' } } } });
  const result = await window.TrainingProgressStore.archiveAndResetRoutine({ routineId: 'day1', state: current });
  assert.strictEqual(result.source, 'indexeddb');
  assert.strictEqual(result.archived, true);
  assert.strictEqual(await window.TrainingProgressStore.getRoutineState('day1'), null, 'reset routine is no longer eligible for resume');
  const backup = await window.TrainingProgressStore.exportData();
  assert.strictEqual(backup.data.progress.some(record => record.routineId === 'day1'), false, 'operational progress is removed');
  assert.strictEqual(backup.data.progress.some(record => record.routineId === 'day2'), true, 'other routines remain untouched');
  const archived = backup.data.archives.find(record => record.routineId === 'day1' && record.sourceKey === 'user-reset');
  assert.strictEqual(archived.snapshot.e1s1, true, 'confirmed sets remain in the complete archived snapshot');
  assert.strictEqual(archived.snapshot.__performance['1'].e1s1.load, 42.5, 'load data remains in the snapshot');
  assert.strictEqual(archived.snapshot.__timing.sessionEndReason, 'partial');
  assert.ok(archived.snapshot.__timing.sessionEndedAt >= startedAt);
  const session = backup.data.sessions.find(item => item.routineId === 'day1');
  assert.strictEqual(session.completionKind, 'partial', 'closed session remains in history');
  assert.ok(session.endedAt > 0);
  assert.strictEqual(backup.data.sessions.some(item => item.routineId === 'day1' && item.status === 'active'), false);
  console.log(JSON.stringify({ ok: true }));
})().catch(error => { console.error(error); process.exit(1); });
"""
        result = run_node(["node", "-e", script, str(STORE)], cwd=ROOT, check=False, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_profile_is_saved_and_normalized_in_local_fallback(self):
        script = r"""
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
let persisted = null;
const window = { GymratikInstallGate: { isInstalled() { return true; } },
  CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } },
  dispatchEvent() {},
  localStorage: {
    getItem() { return persisted; },
    setItem(_key, value) { persisted = value; },
    removeItem() {}
  }
};
const context = { window, CustomEvent: window.CustomEvent, localStorage: window.localStorage, navigator: {}, console, Date, setTimeout, clearTimeout };
vm.runInNewContext(source, context);
window.TrainingProgressStore.saveProfile({ displayName: 'Eva', birthDate: '1990-05-12', sex: 'female', heightCm: '171.5', goal: 'hypertrophy', units: 'metric', cosmeticLoadout: { themeId: 'T003', accessoryId: 'A001', petId: 'E001' } }).then(() => window.TrainingProgressStore.getProfile()).then(async (profile) => {
  assert.strictEqual(profile.profileId, 'local-default');
  assert.strictEqual(profile.displayName, 'Eva');
  assert.strictEqual(profile.birthDate, '1990-05-12');
  assert.strictEqual(profile.heightCm, 171.5);
  assert.strictEqual(profile.goal, 'hypertrophy');
  assert.deepStrictEqual(JSON.parse(JSON.stringify(profile.cosmeticLoadout)), { themeId: 'T003', accessoryId: 'A001', petId: 'E001' });
  await window.TrainingProgressStore.saveProfile({ cosmeticLoadout: { themeId: 'A001', accessoryId: 'bad-id', petId: 'E999' } });
  assert.deepStrictEqual(JSON.parse(JSON.stringify((await window.TrainingProgressStore.getProfile()).cosmeticLoadout)), { themeId: null, accessoryId: null, petId: null });
  for (const birthDate of ['1900-02-29', '2024-02-30', '2024-04-31', '2024-13-01']) {
    await assert.rejects(window.TrainingProgressStore.saveProfile({ displayName: 'No guardar', birthDate }), /fecha de nacimiento no es válida/);
  }
  await window.TrainingProgressStore.saveProfile({ displayName: 'Eva', birthDate: '2000-02-29' });
  const tomorrow = new Date();
  tomorrow.setDate(tomorrow.getDate() + 1);
  const futureBirthDate = `${tomorrow.getFullYear()}-${String(tomorrow.getMonth() + 1).padStart(2, '0')}-${String(tomorrow.getDate()).padStart(2, '0')}`;
  await assert.rejects(window.TrainingProgressStore.saveProfile({ displayName: 'No guardar', birthDate: futureBirthDate }), /no puede estar en el futuro/);
  assert.strictEqual((await window.TrainingProgressStore.getProfile()).birthDate, '2000-02-29', 'invalid dates do not overwrite the last valid profile');
  await window.TrainingProgressStore.saveProfile({ displayName: 'Eva', reminderDays: [1, 1, 8, 5], remindersEnabled: true });
  const reminderProfile = await window.TrainingProgressStore.getProfile();
  assert.deepStrictEqual(Array.from(reminderProfile.reminderDays), [1, 5]);
  assert.strictEqual(reminderProfile.remindersEnabled, true);
  await window.TrainingProgressStore.saveProfile({ reminderDays: [], remindersEnabled: true });
  assert.strictEqual((await window.TrainingProgressStore.getProfile()).remindersEnabled, false);
  console.log(JSON.stringify({ ok: true }));
}).catch((error) => { console.error(error); process.exit(1); });
"""
        result = run_node(
            ["node", "-e", script, str(STORE)],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_backup_import_round_trip_preserves_profile_and_session_summary(self):
        script = r"""
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
let persisted = null;
const window = { GymratikInstallGate: { isInstalled() { return true; } },
  CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } },
  dispatchEvent() {},
  localStorage: { getItem() { return persisted; }, setItem(_key, value) { persisted = value; }, removeItem() {} }
};
const context = { window, CustomEvent: window.CustomEvent, localStorage: window.localStorage, navigator: {}, console, Date, setTimeout, clearTimeout };
vm.runInNewContext(source, context);
const payload = {
  format: 'gymratik-backup', schemaVersion: 3,
  profile: { schemaVersion: 3, displayName: 'Respaldo', birthDate: '1988-01-02', sex: 'male', heightCm: 180, goal: 'strength', units: 'metric' },
  data: {
    progress: [{ routineId: 'day1', doneSeries: 3, totalSeries: 20, updatedAt: 10 }],
    sessions: [{ sessionId: 'day1:10', routineId: 'day1', label: 'Día 1', status: 'completed', completedSeries: 3, totalSeries: 20, updatedAt: 10, performance: [{ exerciseId: '1', exerciseName: 'Jalón', setNumber: 1, reps: 12, load: 100, loadUnit: 'lb' }] }],
    activity: [{ activityKey: 'day1:day1:10:2026-09-21T10:00', routineId: 'day1', completedSeries: 3, dayKey: '2026-09-21', updatedAt: 10 }]
  }
};
window.TrainingProgressStore.importData(payload).then(() => Promise.all([window.TrainingProgressStore.getProfile(), window.TrainingProgressStore.getHistory(), window.TrainingProgressStore.exportData(), window.TrainingProgressStore.getDashboard()])).then(async ([profile, history, backup, dashboard]) => {
  assert.strictEqual(profile.displayName, 'Respaldo');
  assert.strictEqual(profile.schemaVersion, 4);
  assert.strictEqual(history.length, 1);
  assert.strictEqual(history[0].completedSeries, 3);
  assert.strictEqual(history[0].performance[0].reps, 12);
  assert.strictEqual(history[0].performance[0].load, 100);
  assert.strictEqual(history[0].performance[0].loadUnit, 'lb');
  assert.ok(Math.abs(history[0].performance[0].loadKg - 45.359237) < 1e-9);
  assert.strictEqual(backup.data.progress.length, 1);
  assert.strictEqual(backup.data.activity.length, 1);
  assert.strictEqual(backup.schemaVersion, 5);
  assert.strictEqual(dashboard.sessionsCompleted, 1, 'import atomically restores the compact session summary used by the dashboard');
  await window.TrainingProgressStore.saveProfile({ ...profile, cosmeticLoadout: { themeId: 'T003', accessoryId: 'A001', petId: 'E001' } });
  const cosmeticsBackup = await window.TrainingProgressStore.exportData();
  await window.TrainingProgressStore.importData(cosmeticsBackup);
  const restoredProfile = await window.TrainingProgressStore.getProfile();
  assert.deepStrictEqual(JSON.parse(JSON.stringify(restoredProfile.cosmeticLoadout)), { themeId: 'T003', accessoryId: 'A001', petId: 'E001' });
  console.log(JSON.stringify({ ok: true }));
}).catch((error) => { console.error(error); process.exit(1); });
"""
        result = run_node(
            ["node", "-e", script, str(STORE)],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_backup_import_rejects_older_schemas(self):
        script = r"""
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
const window = { GymratikInstallGate: { isInstalled() { return true; } },
  CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } },
  dispatchEvent() {},
  localStorage: { getItem() { return null; }, setItem() {}, removeItem() {} }
};
vm.runInNewContext(source, { window, CustomEvent: window.CustomEvent, localStorage: window.localStorage, navigator: {}, console, Date, setTimeout, clearTimeout });
const payload = { format: 'gymratik-backup', schemaVersion: 2, profile: {}, data: { progress: [], sessions: [], activity: [] } };
window.TrainingProgressStore.importData(payload).then(() => { throw new Error('Se aceptó un respaldo anterior a v3'); }).catch(error => {
  assert.match(error.message, /esquemas 3, 4 o 5/);
  console.log(JSON.stringify({ ok: true }));
}).catch(error => { console.error(error); process.exit(1); });
"""
        result = run_node(
            ["node", "-e", script, str(STORE)], cwd=ROOT, check=False, capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_history_reads_descending_index_with_limit_and_keeps_index_field_private(self):
        script = r"""
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
const window = {
  GymratikInstallGate: { isInstalled() { return true; } },
  CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } },
  dispatchEvent() {},
  localStorage: { getItem() { return null; }, setItem() {}, removeItem() {} }
};
vm.runInNewContext(source, { window, CustomEvent: window.CustomEvent, localStorage: window.localStorage, navigator: {}, console, Date, Math, setTimeout, clearTimeout });
(async () => {
  const sessions = [
    { sessionId: 'oldest', routineId: 'day1', updatedAt: 100, startedAt: 90, endedAt: 100, performance: [] },
    { sessionId: 'second', routineId: 'day1', updatedAt: 200, startedAt: 190, endedAt: 200, performance: [] },
    { sessionId: 'third', routineId: 'day1', updatedAt: 300, startedAt: 290, endedAt: 300, performance: [] },
    { sessionId: 'fallback-time', routineId: 'day1', startedAt: 320, endedAt: 350, performance: [] },
    { sessionId: 'fourth', routineId: 'day1', updatedAt: 400, startedAt: 390, endedAt: 400, performance: [] },
    { sessionId: 'newest', routineId: 'day1', updatedAt: 500, startedAt: 490, endedAt: 500, performance: [] },
    { sessionId: 'tie-b', routineId: 'day1', updatedAt: 600, startedAt: 590, endedAt: 600, performance: [] },
    { sessionId: 'tie-a', routineId: 'day1', updatedAt: 600, startedAt: 590, endedAt: 600, performance: [] }
  ];
  const startedAt = Date.now() - 1000;
  await window.TrainingProgressStore.importData({
    format: 'gymratik-backup', schemaVersion: 4, exportedAt: 500,
    profile: { schemaVersion: 3, units: 'metric' },
    data: { progress: [{ routineId: 'day1', sessionStartedAt: startedAt, updatedAt: startedAt, doneSeries: 1, totalSeries: 23, snapshot: { e1s1: true, __timing: { sessionStartedAt: startedAt, warmup: { phase: 'done' } } } }], sessions, activity: [], archives: [] }
  });
  const history = await window.TrainingProgressStore.getHistory(5);
  assert.deepStrictEqual(Array.from(history, session => session.sessionId), ['tie-a', 'tie-b', 'newest', 'fourth', 'fallback-time']);
  assert.strictEqual(Object.prototype.hasOwnProperty.call(history[0], 'historySortAt'), false, 'the database-only index key is not exposed by the store API');
  const stores = window.indexedDB._stores;
  assert.strictEqual(stores.get('sessions').getAllCalls(), 0, 'history does not materialize every stored session');
  assert.strictEqual(stores.get('activity').getAllCalls(), 0, 'history does not load the activity collection');
  assert.strictEqual(stores.get('routineArchive').getAllCalls(), 0, 'history does not load archived snapshots');
  const state = await window.TrainingProgressStore.getRoutineState('day1');
  assert.strictEqual(state?.e1s1, true, 'routine restoration reads the matching progress row');
  assert.strictEqual(stores.get('routineProgress').getCalls(), 1, 'routine restoration uses a primary-key lookup');
  assert.strictEqual(stores.get('sessions').getAllCalls(), 0, 'routine restoration does not scan sessions');
  assert.strictEqual(stores.get('activity').getAllCalls(), 0, 'routine restoration does not scan activity');
  assert.strictEqual(stores.get('routineArchive').getAllCalls(), 0, 'routine restoration does not scan archives');
  const sessionPayload = 'detail-preserved-in-export';
  stores.get('sessions').records.get('tie-a').status = 'completed';
  stores.get('sessions').records.get('tie-a').completionKind = 'complete';
  stores.get('sessions').records.get('tie-a').completedSeries = 3;
  stores.get('sessions').records.get('tie-a').startedAt = Date.now() - 1000;
  stores.get('sessions').records.get('tie-a').endedAt = Date.now();
  stores.get('sessions').records.get('tie-a').performance = [{ benchmarkPayload: sessionPayload }];
  stores.get('sessionDashboardSummary').put({sessionId:'tie-a',routineId:'day1',startedAt:Date.now()-1000,endedAt:Date.now(),status:'completed',completionKind:'complete',completedSeries:3});
  const today = new Date();
  const dayKey = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, '0')}-${String(today.getDate()).padStart(2, '0')}`;
  stores.get('activity').put({ activityKey: 'dashboard-activity', routineId: 'day1', sessionId: 'tie-a', dayKey, capturedAt: Date.now(), completedSeries: 3, warmupCompleted: true, performance: [{ detail: 'retained' }] });
  stores.get('routineArchive').put({ archiveId: 'dashboard-archive', routineId: 'day1', archivedAt: Date.now(), recordedWeek: '2026-12-28', snapshot: { e1s1: true } });
  const archiveReadsBeforeDashboard = stores.get('routineArchive').getAllCalls();
  const dashboard = await window.TrainingProgressStore.getDashboard();
  assert.strictEqual(stores.get('routineArchive').getAllCalls(), archiveReadsBeforeDashboard, 'the dashboard does not load archived snapshots it never displays');
  assert.strictEqual(dashboard.sessionsStarted, sessions.length, 'the dashboard preserves session counts');
  assert.strictEqual(dashboard.sessionsCompleted, 1, 'the dashboard preserves completion counts');
  assert.strictEqual(dashboard.recordedSeries, 4, 'the dashboard preserves recorded series');
  assert.strictEqual(dashboard.todaySeries, 3, 'the dashboard preserves today totals');
  assert.strictEqual(dashboard.activityDays, 1, 'the dashboard preserves day counts');
  const backup = await window.TrainingProgressStore.exportData();
  assert.ok(backup.data.archives.some(record => record.archiveId === 'dashboard-archive'), 'export still includes archived snapshots');
  assert.strictEqual(backup.data.sessions.find(session => session.sessionId === 'tie-a').performance[0].benchmarkPayload, sessionPayload, 'export keeps full session details');
  assert.strictEqual(backup.data.activity.find(record => record.activityKey === 'dashboard-activity').performance[0].detail, 'retained', 'export keeps full activity details');
  assert.strictEqual(stores.get('routineArchive').getAllCalls(), archiveReadsBeforeDashboard + 1, 'only a full export reads the archive store');
  console.log(JSON.stringify({ ok: true, historyIds: Array.from(history, session => session.sessionId) }));
})().catch(error => { console.error(error); process.exit(1); });
"""
        result = run_node(["node", "-e", script, str(STORE)], cwd=ROOT, check=False, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["historyIds"], ["tie-a", "tie-b", "newest", "fourth", "fallback-time"])

    def test_invalid_backup_does_not_mutate_existing_indexeddb_state(self):
        script = r"""
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
const storage = new Map();
const window = {
  GymratikInstallGate: { isInstalled() { return true; } },
  CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } },
  dispatchEvent() {},
  localStorage: { getItem(key) { return storage.get(key) ?? null; }, setItem(key, value) { storage.set(key, String(value)); }, removeItem(key) { storage.delete(key); } }
};
vm.runInNewContext(source, { window, CustomEvent: window.CustomEvent, localStorage: window.localStorage, navigator: {}, console, Date, Math, setTimeout, clearTimeout });
(async () => {
  const store = window.TrainingProgressStore;
  await store.saveProfile({ displayName: 'Perfil conservado', units: 'metric' });
  await store.capture({ routineId: 'day1', state: {
    e1s1: true,
    __timing: { sessionStartedAt: Date.now() - 30_000, warmup: { phase: 'done' } },
    __performance: { '1': { e1s1: { reps: 10, load: 40, loadUnit: 'kg' } } }
  } });
  const before = await store.exportData();
  const preview = store.previewImport(before);
  assert.strictEqual(preview.schemaVersion, 5);
  assert.deepStrictEqual({ ...preview.counts }, { routines: 1, sessions: 1, performanceRecords: 1, activity: 1, archives: 0 });
  const invalid = {
    format: 'gymratik-backup', schemaVersion: 4,
    profile: { schemaVersion: 3, displayName: 'No debe reemplazar', units: 'imperial' },
    data: { progress: [], sessions: [{ sessionId: 'invalid', routineId: 'day2', performance: {} }], activity: [], archives: [] }
  };
  await assert.rejects(store.importData(invalid), /registro de series inválido/);
  const duplicateCollections = [
    ['progress', { routineId: 'day2' }],
    ['sessions', { sessionId: 'duplicate-session', routineId: 'day2', performance: [] }],
    ['activity', { activityKey: 'duplicate-activity', routineId: 'day2' }],
    ['archives', { archiveId: 'duplicate-archive', routineId: 'day2' }]
  ];
  for (const [collection, record] of duplicateCollections) {
    const data = { progress: [], sessions: [], activity: [], archives: [] };
    data[collection] = [record, { ...record }];
    await assert.rejects(store.importData({
      format: 'gymratik-backup', schemaVersion: 4,
      profile: { schemaVersion: 3, displayName: 'No debe reemplazar', units: 'imperial' },
      data
    }), /clave primaria duplicada/);
  }
  const oversizedSnapshot = {
    format: 'gymratik-backup', schemaVersion: 4,
    profile: { schemaVersion: 3, displayName: 'No debe reemplazar', units: 'imperial' },
    data: { progress: [{ routineId: 'day2', snapshot: { payload: 'x'.repeat(1024 * 1024 + 1) } }], sessions: [], activity: [], archives: [] }
  };
  await assert.rejects(store.importData(oversizedSnapshot), /excede el tamaño permitido/);
  let deeplyNestedSnapshot = null;
  for (let depth = 0; depth < 20_000; depth += 1) deeplyNestedSnapshot = { child: deeplyNestedSnapshot };
  const deeplyNested = {
    format: 'gymratik-backup', schemaVersion: 4,
    profile: { schemaVersion: 3, displayName: 'No debe reemplazar', units: 'imperial' },
    data: { progress: [{ routineId: 'day2', snapshot: deeplyNestedSnapshot }], sessions: [], activity: [], archives: [] }
  };
  await assert.rejects(store.importData(deeplyNested));
  assert.throws(() => store.previewImport(deeplyNested));
  const after = await store.exportData();
  const withoutExportTimestamp = value => { const copy = JSON.parse(JSON.stringify(value)); delete copy.exportedAt; return copy; };
  assert.deepStrictEqual(withoutExportTimestamp(after), withoutExportTimestamp(before), 'invalid import must leave profile, progress, sessions, activity and archives unchanged');
  console.log(JSON.stringify({ ok: true }));
})().catch(error => { console.error(error); process.exit(1); });
"""
        result = run_node(
            ["node", "-e", script, str(STORE)], cwd=ROOT,
            check=False, capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_existing_indexeddb_v1_v2_or_v3_upgrade_preserves_existing_data_and_legacy_state(self):
        script = r"""
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
async function verify(oldVersion) {
  const storage = new Map([
    ['entrenamiento-progress-fallback-v1', JSON.stringify({ progress: { day1: { routineId: 'day1', doneSeries: 9 } } })],
    ['fitlovers-day1-series-v1', '{"e1s1":true}'],
    ['fitlovers-day2-series-v1', '{"e2s1":true}'],
    ['fitlovers-day3-series-v1', '{"e3s1":true}'],
    ['fitlovers-day4-series-v1', '{"e4s1":true}']
  ]);
  const events = [];
  const window = { GymratikInstallGate: { isInstalled() { return true; } },
    CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } },
    dispatchEvent(event) { events.push(event); },
    localStorage: { getItem(key) { return storage.get(key) ?? null; }, setItem(key, value) { storage.set(key, String(value)); }, removeItem(key) { storage.delete(key); } },
    indexedDB: createFakeIndexedDB(oldVersion, ['oldProgress', 'oldProfile']) };
  vm.runInNewContext(source, { window, CustomEvent: window.CustomEvent, localStorage: window.localStorage, navigator: {}, console, Date, Math, setTimeout, clearTimeout });
  const dashboard = await window.TrainingProgressStore.getDashboard();
  assert.strictEqual(dashboard.routines.every(routine => routine.doneSeries === 0), true, 'unscoped legacy state is retained without being attributed to today');
  assert.strictEqual(storage.size, 0, 'legacy localStorage keys are removed only after their migration transaction commits');
  const backup = await window.TrainingProgressStore.exportData();
  assert.ok(backup.data.archives.filter(item => item.routineId !== 'legacy').length >= 4, 'all four full snapshots survive in the IndexedDB archive');
  for (let day = 1; day <= 4; day += 1) {
    assert.strictEqual(backup.data.archives.some(item => item.routineId === `day${day}` && item.snapshot[`e${day}s1`] === true), true);
  }
  assert.deepStrictEqual([...window.indexedDB._stores.keys()].sort(), ['activity', 'meta', 'oldProfile', 'oldProgress', 'profiles', 'routineArchive', 'routineProgress', 'sessionAnalysisSummary', 'sessionDashboardSummary', 'sessions']);
  assert.strictEqual(events.some(event => event.name === 'training-database-upgraded' && event.detail.previousVersion === oldVersion && event.detail.preservedExistingStores === true), true);
}
async function verifyExistingV3Data() {
  const indexedDB = createFakeIndexedDB(3, ['routineProgress', 'sessions', 'activity', 'profiles', 'meta', 'oldCustom']);
  const now = Date.now();
  indexedDB._stores.get('routineProgress').records.set('day2', { routineId: 'day2', profileId: 'default', updatedAt: now, capturedAt: now, snapshot: { e2s1: true } });
  indexedDB._stores.get('sessions').records.set('v3-session', { sessionId: 'v3-session', routineId: 'day2', profileId: 'default', status: 'completed', startedAt: now - 60000, endedAt: now - 30000, updatedAt: now - 30000 });
  indexedDB._stores.get('oldCustom').records.set('preserved-record', { key: 'preserved-record', value: 'keep' });
  const window = { GymratikInstallGate: { isInstalled() { return true; } },
    CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } },
    dispatchEvent() {}, indexedDB,
    localStorage: { getItem() { return null; }, setItem() {}, removeItem() {} } };
  vm.runInNewContext(source, { window, CustomEvent: window.CustomEvent, localStorage: window.localStorage, navigator: {}, console, Date, Math, setTimeout, clearTimeout });
  const backup = await window.TrainingProgressStore.exportData();
  assert.strictEqual(backup.data.progress.find(record => record.routineId === 'day2')?.snapshot?.e2s1, true, 'v3 routine progress must remain readable after upgrade');
  assert.strictEqual(backup.data.sessions.some(session => session.sessionId === 'v3-session'), true, 'v3 history must remain readable after upgrade');
  assert.strictEqual(indexedDB._stores.get('oldCustom').records.get('preserved-record')?.value, 'keep', 'unknown stores and their rows must remain intact');
  assert.strictEqual(indexedDB._stores.has('routineArchive'), true, 'upgrade preserves or creates the archive store');
  assert.strictEqual(indexedDB._stores.get('sessions').indexNames.contains('historySortAt'), true, 'upgrade creates the indexed history ordering key');
  assert.strictEqual(indexedDB._stores.get('sessions').records.get('v3-session').historySortAt, -(now - 30000), 'upgrade backfills an inverse numeric sort key');
  const history = await window.TrainingProgressStore.getHistory(10);
  assert.strictEqual(history[0].sessionId, 'v3-session', 'upgraded sessions remain queryable through the descending index');
  assert.strictEqual(Object.prototype.hasOwnProperty.call(history[0], 'historySortAt'), false, 'the index key stays private to IndexedDB');
}
(async () => { await verify(1); await verify(2); await verifyExistingV3Data(); console.log(JSON.stringify({ ok: true })); })().catch(error => { console.error(error); process.exit(1); });
"""
        result = run_node(["node", "-e", script, str(STORE)], cwd=ROOT, check=False, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_legacy_local_snapshot_is_migrated_to_indexeddb_and_restored(self):
        script = r"""
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
const storage = new Map([['fitlovers-day1-series-v1', JSON.stringify({ e1s1: true, __timing: { sessionStartedAt: Date.now() - 120000, sessionEndedAt: 0, warmup: { phase: 'done' } } })]]);
const window = { GymratikInstallGate: { isInstalled() { return true; } },
  CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } },
  dispatchEvent() {}, localStorage: { getItem(key) { return storage.get(key) ?? null; }, setItem(key, value) { storage.set(key, value); }, removeItem(key) { storage.delete(key); } } };
vm.runInNewContext(source, { window, CustomEvent: window.CustomEvent, localStorage: window.localStorage, navigator: {}, console, Date, setTimeout, clearTimeout });
(async () => {
  const dashboard = await window.TrainingProgressStore.getDashboard();
  assert.strictEqual(dashboard.routines.find(row => row.routineId === 'day1').doneSeries, 1);
  const sessions = await window.TrainingProgressStore.getHistory(10);
  assert.strictEqual(sessions.filter(session => session.routineId === 'day1').length, 1);
  const restored = await window.TrainingProgressStore.getRoutineState('day1');
  assert.strictEqual(restored.e1s1, true);
  assert.strictEqual(storage.has('fitlovers-day1-series-v1'), false, 'legacy local snapshot is deleted only after IndexedDB contains its full state');
  console.log(JSON.stringify({ ok: true }));
})().catch(error => { console.error(error); process.exit(1); });
"""
        result = run_node(
            ["node", "-e", script, str(STORE)], cwd=ROOT, check=False, capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_failed_write_transaction_is_retryable_without_unhandled_rejection(self):
        script = r"""
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
const storage = new Map();
const indexedDB = createFakeIndexedDB();
const window = { GymratikInstallGate: { isInstalled() { return true; } },
  CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } },
  dispatchEvent() {}, indexedDB,
  localStorage: { getItem(key) { return storage.get(key) ?? null; }, setItem(key, value) { storage.set(key, String(value)); }, removeItem(key) { storage.delete(key); } } };
vm.runInNewContext(source, { window, CustomEvent: window.CustomEvent, localStorage: window.localStorage, navigator: {}, console, Date, Math, setTimeout, clearTimeout });
(async () => {
  const unhandled = [];
  const onUnhandled = error => unhandled.push(String(error?.message || error));
  process.on('unhandledRejection', onUnhandled);
  try {
    indexedDB.failNextTransaction();
    await assert.rejects(window.TrainingProgressStore.capture({ routineId: 'day1', state: { e1s1: true, __timing: { sessionStartedAt: Date.now(), warmup: { phase: 'done' } } } }), /simulated transaction failure/);
    for (const name of ['sessions', 'sessionDashboardSummary', 'sessionAnalysisSummary']) {
      assert.strictEqual(indexedDB._stores.get(name).records.size, 0, `${name} must not retain a partial failed write`);
    }
    await new Promise(resolve => setTimeout(resolve, 20));
    assert.deepStrictEqual(unhandled, [], 'a rejected write must not leave an unhandled promise in the write queue');
    const retried = await window.TrainingProgressStore.capture({ routineId: 'day1', state: { e1s1: true, e1s2: true, __timing: { sessionStartedAt: Date.now(), warmup: { phase: 'done' } } } });
    assert.strictEqual(retried.source, 'indexeddb');
    assert.strictEqual((await window.TrainingProgressStore.getRoutineState('day1')).e1s2, true, 'a later write must persist after a failed transaction');
    for (const name of ['sessions', 'sessionDashboardSummary', 'sessionAnalysisSummary']) {
      assert.strictEqual(indexedDB._stores.get(name).records.size, 1, `${name} must recover together after retry`);
    }
    console.log(JSON.stringify({ ok: true }));
  } finally {
    process.removeListener('unhandledRejection', onUnhandled);
  }
})().catch(error => { console.error(error); process.exit(1); });
"""
        result = run_node(["node", "-e", script, str(STORE)], cwd=ROOT, check=False, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_failed_legacy_migration_keeps_source_until_a_later_commit(self):
        script = r"""
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
const legacyKey = 'fitlovers-day1-series-v1';
const storage = new Map([[legacyKey, JSON.stringify({ e1s1: true, __timing: { sessionStartedAt: Date.now(), sessionEndedAt: 0, warmup: { phase: 'done' } } })]]);
const indexedDB = createFakeIndexedDB();
const window = { GymratikInstallGate: { isInstalled() { return true; } },
  CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } },
  dispatchEvent() {}, indexedDB,
  localStorage: { getItem(key) { return storage.get(key) ?? null; }, setItem(key, value) { storage.set(key, String(value)); }, removeItem(key) { storage.delete(key); } } };
vm.runInNewContext(source, { window, CustomEvent: window.CustomEvent, localStorage: window.localStorage, navigator: {}, console, Date, Math, setTimeout, clearTimeout });
(async () => {
  indexedDB.failNextTransaction();
  await assert.rejects(window.TrainingProgressStore.getDashboard(), /simulated transaction failure/);
  assert.strictEqual(storage.has(legacyKey), true, 'a failed destination transaction must leave its legacy source intact');
  await window.TrainingProgressStore.getDashboard();
  assert.strictEqual(storage.has(legacyKey), false, 'a successful retry may remove the migrated source');
  assert.strictEqual((await window.TrainingProgressStore.getRoutineState('day1')).e1s1, true);
  const backup = await window.TrainingProgressStore.exportData();
  assert.strictEqual(backup.data.progress.filter(item => item.routineId === 'day1').length, 1, 'retrying migration must not duplicate progress');
  console.log(JSON.stringify({ ok: true }));
})().catch(error => { console.error(error); process.exit(1); });
"""
        result = run_node(["node", "-e", script, str(STORE)], cwd=ROOT, check=False, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_central_routine_state_restores_completed_series_skips_and_performance(self):
        script = r"""
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
const storage = new Map();
const localStorage = { getItem(key) { return storage.get(key) ?? null; }, setItem(key, value) { storage.set(key, String(value)); }, removeItem(key) { storage.delete(key); } };
const window = {
  GymratikInstallGate: { isInstalled() { return true; } },
  CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } },
  dispatchEvent() {}, localStorage
};
vm.runInNewContext(source, { window, CustomEvent: window.CustomEvent, localStorage, navigator: {}, console, Date, setTimeout, clearTimeout });
(async () => {
  const startedAt = Date.now() - 30000;
  await window.TrainingProgressStore.capture({ routineId: 'day1', totalExercises: 7, totalSeries: 23, state: {
    e1s1: true, e1s2: true, e2s1: true,
    __skippedExercises: { '3': true },
    __progressUpdatedAt: startedAt + 1000,
    __timing: { sessionStartedAt: startedAt, warmup: { phase: 'done' } },
    __performance: {
      '1': { e1s1: { title: 'Jalón', reps: 12, load: 45, loadUnit: 'kg', durationMs: 20000 } },
      '2': { e2s1: { title: 'Remo', reps: 10, load: 40, loadUnit: 'kg', durationMs: 22000 } }
    },
    __warmupPerformance: { '1': { load: 20, loadUnit: 'kg' } }
  } });
  const restored = await window.TrainingProgressStore.getRoutineState('day1');
  assert.strictEqual(restored.e1s1, true);
  assert.strictEqual(restored.e1s2, true);
  assert.strictEqual(restored.e2s1, true);
  assert.strictEqual(restored.__skippedExercises['3'], true);
  assert.strictEqual(restored.__timing.sessionStartedAt, startedAt);
  assert.strictEqual(restored.__timing.warmup.phase, 'done');
  assert.strictEqual(restored.__performance['1'].e1s1.reps, 12);
  assert.strictEqual(restored.__performance['2'].e2s1.load, 40);
  assert.strictEqual(restored.__warmupPerformance['1'].load, 20);
  assert.strictEqual(restored.__timing.exercises['1'].startedAt, startedAt);
  assert.strictEqual(restored.__timing.exercises['2'].seriesTimes[0], 22000);
  const dashboard = await window.TrainingProgressStore.getDashboard();
  assert.strictEqual(dashboard.routines.find(item => item.routineId === 'day1').doneSeries, 3);
  assert.strictEqual(dashboard.routines.find(item => item.routineId === 'day1').totalSeries, 23);
  assert.strictEqual(dashboard.routines.find(item => item.routineId === 'day1').totalExercises, 7);
  const previousWeekStart = Date.now() - 8 * 24 * 60 * 60 * 1000;
  await window.TrainingProgressStore.capture({ routineId: 'day2', totalExercises: 7, totalSeries: 23, state: {
    e1s1: true,
    __timing: { sessionStartedAt: previousWeekStart, sessionEndedAt: previousWeekStart + 20000, sessionEndReason: 'complete', warmup: { phase: 'done' } }
  } });
  assert.strictEqual(await window.TrainingProgressStore.getRoutineState('day2'), null);
  const afterPreviousWeekCapture = await window.TrainingProgressStore.getDashboard();
  assert.strictEqual(afterPreviousWeekCapture.routines.find(item => item.routineId === 'day2').doneSeries, 0);
  console.log(JSON.stringify({ ok: true }));
})().catch(error => { console.error(error); process.exit(1); });
"""
        result = run_node(["node", "-e", script, str(STORE)], cwd=ROOT, check=False, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_skipped_exercise_advances_completion_without_fabricating_sets(self):
        script = r"""
const fs = require('fs'); const vm = require('vm'); const assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8'); const storage = new Map();
const window = { GymratikInstallGate: { isInstalled() { return true; } }, CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } }, dispatchEvent() {}, localStorage: { getItem(key) { return storage.get(key) ?? null; }, setItem(key, value) { storage.set(key, value); }, removeItem(key) { storage.delete(key); } } };
vm.runInNewContext(source, { window, CustomEvent: window.CustomEvent, localStorage: window.localStorage, navigator: {}, console, Date, setTimeout, clearTimeout });
(async () => { const started = Date.now() - 10000; await window.TrainingProgressStore.capture({ routineId: 'day1', state: { e1s1: false, __skippedExercises: { '1': true, '999': true }, __timing: { sessionStartedAt: started, warmup: { phase: 'done' } }, __performance: { '1': { e1s1: { reps: 10, load: 40 } } } } }); const data = await window.TrainingProgressStore.exportData(); const record = data.data.progress.find(item => item.routineId === 'day1'); const session = data.data.sessions.find(item => item.routineId === 'day1'); assert.strictEqual(record.doneSeries, 0); assert.strictEqual(record.completedExercises, 1); assert.strictEqual(record.skippedExercises, 1); assert.strictEqual(record.performance.length, 0); assert.strictEqual(session.completedSeries, 0); assert.strictEqual(session.skippedExercises, 1); console.log(JSON.stringify({ ok: true })); })().catch(error => { console.error(error); process.exit(1); });
"""
        result = run_node(
            ["node", "-e", script, str(STORE)], cwd=ROOT, check=False, capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_partial_session_capture_is_closed_and_distinguishable(self):
        script = r"""
const fs = require('fs'); const vm = require('vm'); const assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8'); const storage = new Map();
const window = { GymratikInstallGate: { isInstalled() { return true; } }, CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } }, dispatchEvent() {}, localStorage: { getItem(key) { return storage.get(key) ?? null; }, setItem(key, value) { storage.set(key, value); }, removeItem(key) { storage.delete(key); } } };
vm.runInNewContext(source, { window, CustomEvent: window.CustomEvent, localStorage: window.localStorage, navigator: {}, console, Date, setTimeout, clearTimeout });
(async () => {
  const startedAt = Date.now() - 60000; const endedAt = Date.now();
  await window.TrainingProgressStore.capture({ routineId: 'day1', state: { e1s1: true, e1s2: false, __timing: { sessionStartedAt: startedAt, sessionEndedAt: endedAt, sessionEndReason: 'partial', warmup: { phase: 'done' } }, __performance: { '1': { e1s1: { title: 'Jalón al pecho', reps: 10, load: 40, loadUnit: 'kg' } } } } });
  const history = await window.TrainingProgressStore.getHistory(10);
  assert.strictEqual(history.length, 1); assert.strictEqual(history[0].status, 'completed'); assert.strictEqual(history[0].completionKind, 'partial'); assert.strictEqual(history[0].completedSeries, 1); assert.strictEqual(history[0].performance.length, 1);
  const dashboard = await window.TrainingProgressStore.getDashboard();
  assert.strictEqual(dashboard.recordedSeries, 1); assert.strictEqual(dashboard.sessionsCompleted, 0);
  assert.strictEqual(storage.has('fitlovers-day1-series-v1'), false, 'capture must not create or remove routine snapshots');
  console.log(JSON.stringify({ ok: true }));
})().catch(error => { console.error(error); process.exit(1); });
"""
        result = run_node(
            ["node", "-e", script, str(STORE)], cwd=ROOT, check=False, capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_capture_persists_only_completed_sets_with_valid_repetitions(self):
        script = r"""
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
let persisted = null;
const window = { GymratikInstallGate: { isInstalled() { return true; } },
  CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } },
  dispatchEvent() {},
  localStorage: { getItem() { return persisted; }, setItem(_key, value) { persisted = value; }, removeItem() {} }
};
const context = { window, CustomEvent: window.CustomEvent, localStorage: window.localStorage, navigator: {}, console, Date, setTimeout, clearTimeout };
vm.runInNewContext(source, context);
const state = {
  e1s1: true, e1s2: true, e1s3: true,
  __timing: { sessionStartedAt: Date.now(), sessionEndedAt: 0 },
  __performance: { '1': {
    e1s1: { title: 'Jalón al pecho', reps: 12, load: '88.1849049', loadUnit: 'lb', durationMs: 24000, updatedAt: 124 },
    e1s2: { title: 'Jalón al pecho', reps: 9, load: null, loadUnit: 'kg', updatedAt: 125 },
    e1s3: { title: 'Jalón al pecho', reps: 10, load: 0, loadUnit: 'kg', updatedAt: 126 }
  } }
};
window.TrainingProgressStore.capture({ routineId: 'day1', state }).then(() => window.TrainingProgressStore.getHistory()).then(history => {
  assert.strictEqual(history.length, 1);
  assert.strictEqual(history[0].performance.length, 3);
  assert.strictEqual(history[0].performance[0].exerciseName, 'Jalón al pecho');
  assert.strictEqual(history[0].performance[0].reps, 12);
  assert.strictEqual(history[0].performance[0].load, 88.1849049);
  assert.strictEqual(history[0].performance[0].loadUnit, 'lb');
  assert.strictEqual(history[0].performance[0].durationMs, 24000);
  assert.ok(Math.abs(history[0].performance[0].loadKg - 40) < 1e-7);
  assert.strictEqual(history[0].performance.find(row => row.setKey === 'e1s2').load, null);
  assert.strictEqual(history[0].performance.find(row => row.setKey === 'e1s3').load, 0);
  console.log(JSON.stringify({ ok: true }));
}).catch(error => { console.error(error); process.exit(1); });
"""
        result = run_node(
            ["node", "-e", script, str(STORE)], cwd=ROOT, check=False, capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_uninstalled_browser_cannot_read_or_write_profile_or_progress(self):
        script = r"""
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
let writes = 0;
const window = {
  GymratikInstallGate: { isInstalled() { return false; } },
  CustomEvent: class CustomEvent { constructor(name, init) { this.name = name; this.detail = init?.detail; } },
  dispatchEvent() {},
  localStorage: { getItem() { return null; }, setItem() { writes += 1; }, removeItem() {} }
};
const context = { window, localStorage: window.localStorage, navigator: {}, console, Date, setTimeout, clearTimeout };
vm.runInNewContext(source, context);
const store = window.TrainingProgressStore;
const checks = [
  store.capture({ routineId: 'day1', state: {} }),
  store.getProfile(),
  store.saveProfile({ displayName: 'No guardar' }),
  store.getHistory(),
  store.getDashboard(),
  store.exportData(),
  store.importData({}),
  store.clearAll(),
  store.clearRoutine('day1'),
  store.requestPersistence()
];
Promise.all(checks.map(operation => assert.rejects(operation, /Instala Gymratik/))).then(() => {
  assert.strictEqual(writes, 0);
  console.log(JSON.stringify({ ok: true }));
}).catch(error => { console.error(error); process.exit(1); });
"""
        result = run_node(
            ["node", "-e", script, str(STORE)], cwd=ROOT, check=False, capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})


if __name__ == "__main__":
    unittest.main()
