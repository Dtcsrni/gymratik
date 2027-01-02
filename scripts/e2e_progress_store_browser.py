"""Prueba de navegador para actualizar IndexedDB heredado a v8 con datos existentes.

Uso: python scripts/e2e_progress_store_browser.py
Requiere Playwright para Python y Microsoft Edge disponible en el host.
"""

from __future__ import annotations

import json
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
STORE_SOURCE = (ROOT / 'progress-store.js').read_text(encoding='utf-8')
sys.path.insert(0, str(ROOT / "scripts"))
from e2e_routine_activity_check import create_isolated_server  # noqa: E402


def _database_fixture_html() -> str:
    return """<!doctype html><meta name=viewport content='width=device-width,initial-scale=1'><link rel=stylesheet href='/ui-system.css'><script>window.GymratikInstallGate={isInstalled:()=>true};</script><script src='/page-update-client.js'></script><script src='/progress-store.js'></script><title>Database version fixture</title>"""


def verify_open_tab_after_database_upgrade(context, base_url: str) -> dict[str, object]:
    legacy_source = STORE_SOURCE.replace('const DB_VERSION = 8;', 'const DB_VERSION = 6;', 1)
    if legacy_source == STORE_SOURCE:
        raise AssertionError('No se pudo construir el cliente sintético IndexedDB v6')
    serve_legacy = {'enabled': True}

    def serve_store(route):
        route.fulfill(status=200, content_type='text/javascript', body=legacy_source if serve_legacy['enabled'] else STORE_SOURCE)

    old_page = context.new_page()
    old_page.route('**/progress-store.js', serve_store)
    old_page.route('**/__gymratik_versionchange_fixture__', lambda route: route.fulfill(status=200, content_type='text/html', body=_database_fixture_html()))
    old_page.goto(f'{base_url}/__gymratik_versionchange_fixture__', wait_until='domcontentloaded')
    old_page.evaluate("() => window.TrainingProgressStore.getProfile()")
    old_page.evaluate("() => window.TrainingProgressStore.saveProfile({ displayName: 'Perfil conservado v6' })")
    old_page.set_viewport_size({'width': 320, 'height': 568})

    new_page = context.new_page()
    new_page.route('**/__gymratik_versionchange_fixture__', lambda route: route.fulfill(status=200, content_type='text/html', body=_database_fixture_html()))
    new_page.goto(f'{base_url}/__gymratik_versionchange_fixture__', wait_until='domcontentloaded')
    new_profile = new_page.evaluate("() => window.TrainingProgressStore.getProfile()")
    old_page.wait_for_selector('#gymratikDatabaseUpgradeNotice', timeout=5000)
    notice = old_page.locator('#gymratikDatabaseUpgradeNotice').inner_text()
    notice_layout = old_page.evaluate("""() => {
      const notice = document.querySelector('#gymratikDatabaseUpgradeNotice');
      const button = notice?.querySelector('button');
      const rect = notice?.getBoundingClientRect();
      return { fitsViewport: Boolean(rect && rect.left >= 0 && rect.right <= document.documentElement.clientWidth), buttonHeight: button?.getBoundingClientRect().height || 0, viewportWidth: document.documentElement.clientWidth, noticeWidth: rect?.width || 0, noticeScrollWidth: notice?.scrollWidth || 0 };
    }""")
    rejected = old_page.evaluate("async () => { try { await window.TrainingProgressStore.getProfile(); return ''; } catch (error) { return `${error.name}: ${error.message}`; } }")

    serve_legacy['enabled'] = False
    old_page.get_by_role('button', name='Recargar Gymratik para continuar con la base de datos actualizada').click()
    old_page.wait_for_load_state('domcontentloaded')
    restored = old_page.evaluate("() => window.TrainingProgressStore.getProfile()")
    result = {
        'upgradedProfile': new_profile.get('displayName') == 'Perfil conservado v6',
        'noticeExplainsReloadAndPreservation': 'Recarga' in notice and 'intactos' in notice,
        'staleClientErrorIsActionable': 'DatabaseUpgradeRequiredError' in rejected and 'intactos' in rejected,
        'reloadRestoresSavedProfile': restored.get('displayName') == 'Perfil conservado v6',
        'mobileNoticeFitsAndHasTouchTarget': notice_layout['fitsViewport'] and notice_layout['buttonHeight'] >= 44,
    }
    if not all(result.values()):
        raise AssertionError(f'La pestaña anterior no recuperó de forma segura tras el upgrade IndexedDB: {result!r}; notice={notice!r}; layout={notice_layout!r}; staleError={rejected!r}; client={old_page.evaluate("() => Boolean(window.__gymratikPageUpdateClient)")!r}')
    return result


def verify_blocked_upgrade_can_retry(context, base_url: str) -> dict[str, object]:
    blocker = context.new_page()
    blocker.route('**/__gymratik_blocking_fixture__', lambda route: route.fulfill(status=200, content_type='text/html', body="<!doctype html><title>IndexedDB blocker</title>"))
    blocker.goto(f'{base_url}/__gymratik_blocking_fixture__', wait_until='domcontentloaded')
    blocker.evaluate("""async () => {
      const request = indexedDB.open('entrenamiento-progress', 6);
      const db = await new Promise((resolve, reject) => { request.onsuccess = () => resolve(request.result); request.onerror = () => reject(request.error); });
      db.onversionchange = null;
      window.__blockingDb = db;
    }""")
    candidate = context.new_page()
    candidate.route('**/__gymratik_retry_fixture__', lambda route: route.fulfill(status=200, content_type='text/html', body=_database_fixture_html()))
    candidate.goto(f'{base_url}/__gymratik_retry_fixture__', wait_until='domcontentloaded')
    blocked = candidate.evaluate("async () => { try { await window.TrainingProgressStore.getProfile(); return ''; } catch (error) { return error.message; } }")
    blocker.evaluate('() => window.__blockingDb.close()')
    retried = candidate.evaluate("() => window.TrainingProgressStore.getProfile()")
    result = {
        'blockedMessage': 'bloqueada por otra' in blocked,
        'retryAfterClosingBlocker': retried.get('profileId') == 'local-default',
    }
    if not all(result.values()):
        raise AssertionError(f'La apertura IndexedDB bloqueada no pudo reintentarse después de liberar la pestaña: {result!r}; bloqueado={blocked!r}')
    return result


def verify_indexeddb_v4_upgrade(page, base_url: str) -> dict[str, object]:
    page.route(
        "**/__gymratik_idb_migration_fixture__",
        lambda route: route.fulfill(status=200, content_type="text/html", body="<!doctype html><title>IndexedDB fixture</title>"),
    )
    page.goto(f"{base_url}/__gymratik_idb_migration_fixture__", wait_until="domcontentloaded")
    seeded = page.evaluate("""async () => {
      const now = Date.now();
      const date = new Date(now);
      const dayKey = `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`;
      const hourKey = `${dayKey}T${String(date.getHours()).padStart(2, '0')}`;
      const minuteKey = `${hourKey}:${String(date.getMinutes()).padStart(2, '0')}`;
      const request = indexedDB.open('entrenamiento-progress', 4);
      await new Promise((resolve, reject) => {
        request.onupgradeneeded = () => {
          const db = request.result;
          const progress = db.createObjectStore('routineProgress', { keyPath: 'routineId' });
          progress.createIndex('updatedAt', 'updatedAt');
          progress.createIndex('profileId', 'profileId');
          const sessions = db.createObjectStore('sessions', { keyPath: 'sessionId' });
          sessions.createIndex('routineId', 'routineId');
          sessions.createIndex('status', 'status');
          sessions.createIndex('endedAt', 'endedAt');
          sessions.createIndex('profileId', 'profileId');
          const activity = db.createObjectStore('activity', { keyPath: 'activityKey' });
          activity.createIndex('routineId', 'routineId');
          activity.createIndex('dayKey', 'dayKey');
          activity.createIndex('hourKey', 'hourKey');
          activity.createIndex('minuteKey', 'minuteKey');
          activity.createIndex('updatedAt', 'updatedAt');
          activity.createIndex('profileId', 'profileId');
          const profiles = db.createObjectStore('profiles', { keyPath: 'profileId' });
          const meta = db.createObjectStore('meta', { keyPath: 'key' });
          const archive = db.createObjectStore('routineArchive', { keyPath: 'archiveId' });
          archive.createIndex('routineId', 'routineId');
          archive.createIndex('recordedWeek', 'recordedWeek');
          archive.createIndex('archivedAt', 'archivedAt');
          const futureData = db.createObjectStore('futureData', { keyPath: 'id' });
          const startedAt = now - 60000;
          const endedAt = now - 30000;
          progress.put({
            routineId: 'day2', profileId: 'local-default', sessionId: 'v4-day2-session',
            snapshot: { e2s1: true, __timing: { sessionStartedAt: startedAt, sessionEndedAt: endedAt, sessionEndReason: 'complete', warmup: { phase: 'done' } } },
            sessionStartedAt: startedAt, sessionEndedAt: endedAt, sessionEndReason: 'complete',
            stateUpdatedAt: endedAt, updatedAt: endedAt, capturedAt: endedAt, doneSeries: 1,
          });
          sessions.put({ sessionId: 'v4-day2-session', routineId: 'day2', profileId: 'local-default', status: 'completed', startedAt, endedAt, updatedAt: endedAt, performance: [], warmupPerformance: [] });
          sessions.put({ sessionId: 'v4-fallback-time', routineId: 'day1', profileId: 'local-default', status: 'completed', startedAt: now - 120000, endedAt: now - 60000, performance: [], warmupPerformance: [] });
          activity.put({ activityKey: 'v4-day2-activity', routineId: 'day2', profileId: 'local-default', dayKey, hourKey, minuteKey, updatedAt: endedAt, completedSeries: 1 });
          profiles.put({ profileId: 'local-default', displayName: 'Perfil v4', birthDate: '', sex: 'female', heightCm: 168, goal: 'hypertrophy', units: 'metric', reminderDays: [], remindersEnabled: false, createdAt: now - 86400000, updatedAt: now - 30000, schemaVersion: 3 });
          meta.put({ key: 'schemaVersion', value: 4, updatedAt: now - 30000 });
          futureData.put({ id: 'keep-me', value: 'desconocido-preservado' });
        };
        request.onerror = () => reject(request.error);
        request.onsuccess = () => { request.result.close(); resolve(); };
      });
      const state = { e4s1: true, __timing: { sessionStartedAt: now - 10000, sessionEndedAt: 0, warmup: { phase: 'done' } } };
      localStorage.setItem('fitlovers-day4-series-v1', JSON.stringify(state));
      return { version: 4, profileName: 'Perfil v4', seededKeys: ['day2', 'v4-day2-session', 'v4-day2-activity', 'keep-me'] };
    }""")

    page.evaluate("() => { window.GymratikInstallGate = { isInstalled: () => true }; }")
    page.add_script_tag(url=f"{base_url}/progress-store.js")
    migrated = page.evaluate("""async () => {
      const backup = await window.TrainingProgressStore.exportData();
      const recentHistory = await window.TrainingProgressStore.getHistory(10);
      const db = await new Promise((resolve, reject) => {
        const request = indexedDB.open('entrenamiento-progress', 8);
        request.onsuccess = () => resolve(request.result);
        request.onerror = () => reject(request.error);
      });
      const future = await new Promise((resolve, reject) => {
        const request = db.transaction(['futureData'], 'readonly').objectStore('futureData').get('keep-me');
        request.onsuccess = () => resolve(request.result);
        request.onerror = () => reject(request.error);
      });
      const fallbackSession = await new Promise((resolve, reject) => {
        const request = db.transaction(['sessions'], 'readonly').objectStore('sessions').get('v4-fallback-time');
        request.onsuccess = () => resolve(request.result);
        request.onerror = () => reject(request.error);
      });
      const summaryRows = await new Promise((resolve, reject) => {
        const request = db.transaction(['sessionDashboardSummary'], 'readonly').objectStore('sessionDashboardSummary').getAll();
        request.onsuccess = () => resolve(request.result);
        request.onerror = () => reject(request.error);
      });
      const analysisRows = await new Promise((resolve, reject) => {
        const request = db.transaction(['sessionAnalysisSummary'], 'readonly').objectStore('sessionAnalysisSummary').getAll();
        request.onsuccess = () => resolve(request.result);
        request.onerror = () => reject(request.error);
      });
      const progress = backup.data.progress;
      const sessions = backup.data.sessions;
      const activity = backup.data.activity;
      const sessionStore = db.transaction(['sessions'], 'readonly').objectStore('sessions');
      const dashboardStore = db.transaction(['sessionDashboardSummary'], 'readonly').objectStore('sessionDashboardSummary');
      const result = {
        version: db.version,
        stores: [...db.objectStoreNames].sort(),
        profileName: backup.profile.displayName,
        historyIndexPresent: sessionStore.indexNames.contains('historySortAt'),
        startedIndexPresent: sessionStore.indexNames.contains('startedSortAt'),
        recentSummaryIndexPresent: dashboardStore.indexNames.contains('historySortAt'),
        missingTimestampBackfilled: fallbackSession?.historySortAt === -fallbackSession?.endedAt,
        dashboardSummaryBackfilled: summaryRows.length >= 2 && summaryRows.some(row => row.sessionId === 'v4-day2-session') && summaryRows.some(row => row.sessionId === 'v4-fallback-time'),
        analysisSummaryBackfilled: analysisRows.length >= 2 && analysisRows.some(row => row.sessionId === 'v4-day2-session') && analysisRows.every(row => !Object.prototype.hasOwnProperty.call(row, 'performance')),
        backupHidesHistoryIndex: sessions.every(row => !Object.prototype.hasOwnProperty.call(row, 'historySortAt') && !Object.prototype.hasOwnProperty.call(row, 'startedSortAt')),
        historyOrderCorrect: recentHistory.some(row => row.sessionId === 'v4-day2-session') && recentHistory.some(row => row.sessionId === 'v4-fallback-time') && recentHistory.findIndex(row => row.sessionId === 'v4-day2-session') < recentHistory.findIndex(row => row.sessionId === 'v4-fallback-time'),
        historyApiHidesIndex: recentHistory.every(row => !Object.prototype.hasOwnProperty.call(row, 'historySortAt')),
        previousProgressPreserved: progress.some(row => row.routineId === 'day2' && row.snapshot?.e2s1 === true),
        previousSessionPreserved: sessions.some(row => row.sessionId === 'v4-day2-session'),
        previousActivityPreserved: activity.some(row => row.activityKey === 'v4-day2-activity'),
        unknownStorePreserved: future?.value === 'desconocido-preservado',
        legacySnapshotMigrated: progress.some(row => row.routineId === 'day4' && row.snapshot?.e4s1 === true),
        legacyKeyRemovedAfterCommit: localStorage.getItem('fitlovers-day4-series-v1') === null,
      };
      db.close();
      return result;
    }""")
    expected_stores = ['activity', 'futureData', 'meta', 'profiles', 'routineArchive', 'routineProgress', 'sessionAnalysisSummary', 'sessionDashboardSummary', 'sessions']
    required = (
        migrated['version'] == 8
        and migrated['stores'] == expected_stores
        and migrated['profileName'] == seeded['profileName']
        and migrated['historyIndexPresent']
        and migrated['startedIndexPresent']
        and migrated['recentSummaryIndexPresent']
        and migrated['missingTimestampBackfilled']
        and migrated['dashboardSummaryBackfilled']
        and migrated['analysisSummaryBackfilled']
        and migrated['backupHidesHistoryIndex']
        and migrated['historyOrderCorrect']
        and migrated['historyApiHidesIndex']
        and migrated['previousProgressPreserved']
        and migrated['previousSessionPreserved']
        and migrated['previousActivityPreserved']
        and migrated['unknownStorePreserved']
        and migrated['legacySnapshotMigrated']
        and migrated['legacyKeyRemovedAfterCommit']
    )
    if not required:
        raise AssertionError(f"La actualización real IndexedDB v4→v8 no conservó/migró el estado esperado: {migrated!r}")

    page.reload(wait_until="domcontentloaded")
    page.evaluate("() => { window.GymratikInstallGate = { isInstalled: () => true }; }")
    page.add_script_tag(url=f"{base_url}/progress-store.js")
    restored = page.evaluate("""async () => {
      const state = await window.TrainingProgressStore.getRoutineState('day4');
      const history = await window.TrainingProgressStore.getHistory(20);
      const backup = await window.TrainingProgressStore.exportData();
      return {
        restoredSeries: state?.e4s1 === true,
        restoredSessionStartedAt: state?.__timing?.sessionStartedAt || 0,
        day4SessionCount: history.filter(row => row.routineId === 'day4').length,
        day4ProgressCount: backup.data.progress.filter(row => row.routineId === 'day4').length,
        legacyKeyStillAbsent: localStorage.getItem('fitlovers-day4-series-v1') === null,
      };
    }""")
    if not (restored['restoredSeries'] and restored['restoredSessionStartedAt'] > 0 and restored['day4SessionCount'] == 1 and restored['day4ProgressCount'] == 1 and restored['legacyKeyStillAbsent']):
        raise AssertionError(f"La sesión migrada no sobrevivió una recarga de navegador: {restored!r}")
    return {'seeded': seeded, 'upgrade': migrated, 'reload': restored}


def verify_indexeddb_legacy_upgrade(page, base_url: str, legacy_version: int) -> dict[str, object]:
    """Seed the historical v1/v2 stores in Edge, upgrade to v8, and read them back."""
    if legacy_version not in {1, 2}:
        raise ValueError(f"Versión heredada no soportada: {legacy_version}")
    page.route(
        "**/__gymratik_idb_legacy_fixture__",
        lambda route: route.fulfill(status=200, content_type="text/html", body="<!doctype html><title>IndexedDB legacy fixture</title>"),
    )
    page.goto(f"{base_url}/__gymratik_idb_legacy_fixture__", wait_until="domcontentloaded")
    seeded = page.evaluate("""async legacyVersion => {
      const name = 'entrenamiento-progress';
      const now = Date.now();
      const startedAt = now - 120000;
      const endedAt = now - 30000;
      const updatedAt = now - 10000;
      const sessionId = `day1:${startedAt}`;
      const capturedAt = now - 10000;
      const date = new Date(capturedAt);
      const dayKey = `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`;
      const hourKey = `${dayKey}T${String(date.getHours()).padStart(2, '0')}`;
      const minuteKey = `${hourKey}:${String(date.getMinutes()).padStart(2, '0')}`;
      const activityKey = `day1:${sessionId}:${minuteKey}`;
      const request = indexedDB.open(name, legacyVersion);
      const db = await new Promise((resolve, reject) => {
        request.onupgradeneeded = () => {
          const database = request.result;
          const progress = database.createObjectStore('routineProgress', { keyPath: 'routineId' });
          progress.createIndex('updatedAt', 'updatedAt');
          const sessions = database.createObjectStore('sessions', { keyPath: 'sessionId' });
          sessions.createIndex('routineId', 'routineId');
          sessions.createIndex('status', 'status');
          sessions.createIndex('endedAt', 'endedAt');
          if (legacyVersion === 2) {
            const activity = database.createObjectStore('activity', { keyPath: 'activityKey' });
            activity.createIndex('routineId', 'routineId');
            activity.createIndex('dayKey', 'dayKey');
            activity.createIndex('hourKey', 'hourKey');
            activity.createIndex('minuteKey', 'minuteKey');
            activity.createIndex('updatedAt', 'updatedAt');
          }
        };
        request.onerror = () => reject(request.error);
        request.onsuccess = () => resolve(request.result);
      });
      const historicalStores = [...db.objectStoreNames].sort();
      const expectedHistoricalStores = legacyVersion === 1
        ? ['routineProgress', 'sessions']
        : ['activity', 'routineProgress', 'sessions'];
      if (JSON.stringify(historicalStores) !== JSON.stringify(expectedHistoricalStores)) {
        db.close();
        throw new Error(`El esquema v${legacyVersion} sembrado no coincide con los stores históricos: ${historicalStores}`);
      }
      const transaction = db.transaction(expectedHistoricalStores, 'readwrite');
      transaction.objectStore('routineProgress').put({
        routineId: 'day1', label: 'Día 1 · Espalda + Bíceps', totalExercises: 6, totalSeries: 20,
        doneSeries: 1, completedExercises: 0, sessionStartedAt: startedAt, sessionEndedAt: endedAt,
        sessionId, updatedAt,
      });
      transaction.objectStore('sessions').put({
        sessionId, routineId: 'day1', label: 'Día 1 · Espalda + Bíceps', startedAt, endedAt,
        status: 'completed', completedSeries: 1, completedExercises: 0, totalSeries: 20, updatedAt,
      });
      if (legacyVersion === 2) {
        transaction.objectStore('activity').put({
          activityKey, routineId: 'day1', sessionId, label: 'Día 1 · Espalda + Bíceps',
          dayKey, hourKey, minuteKey, capturedAt, completedSeries: 1, totalSeries: 20,
          startedAt, endedAt, updatedAt,
        });
      }
      await new Promise((resolve, reject) => {
        transaction.oncomplete = resolve;
        transaction.onerror = () => reject(transaction.error);
        transaction.onabort = () => reject(transaction.error || new Error('La fixture IndexedDB heredada se abortó'));
      });
      db.close();
      const legacyState = { e1s1: true, __timing: { sessionStartedAt: now - 60000, sessionEndedAt: 0, warmup: { phase: 'idle' } } };
      localStorage.setItem('fitlovers-day2-series-v1', JSON.stringify(legacyState));
      return { version: legacyVersion, stores: historicalStores, sessionId, activityKey };
    }""", legacy_version)

    page.evaluate("() => { window.GymratikInstallGate = { isInstalled: () => true }; }")
    page.add_script_tag(url=f"{base_url}/progress-store.js")
    migrated = page.evaluate("""async ({ legacyVersion, sessionId, activityKey }) => {
      const state = await window.TrainingProgressStore.getRoutineState('day2');
      const history = await window.TrainingProgressStore.getHistory(10);
      const backup = await window.TrainingProgressStore.exportData();
      const db = await new Promise((resolve, reject) => {
        const request = indexedDB.open('entrenamiento-progress', 8);
        request.onsuccess = () => resolve(request.result);
        request.onerror = () => reject(request.error);
      });
      const read = (storeName, key) => new Promise((resolve, reject) => {
        const request = db.transaction([storeName], 'readonly').objectStore(storeName).get(key);
        request.onsuccess = () => resolve(request.result);
        request.onerror = () => reject(request.error);
      });
      const oldProgress = await read('routineProgress', 'day1');
      const oldSession = await read('sessions', sessionId);
      const oldActivity = legacyVersion === 2 ? await read('activity', activityKey) : null;
      const summary = await read('sessionDashboardSummary', sessionId);
      const analysis = await read('sessionAnalysisSummary', sessionId);
      const sessionIndex = db.transaction(['sessions'], 'readonly').objectStore('sessions').indexNames;
      const result = {
        version: db.version,
        stores: [...db.objectStoreNames].sort(),
        legacyProgressPreserved: backup.data.progress.some(row => row.routineId === 'day1' && row.doneSeries === 1),
        legacySessionPreserved: history.some(row => row.sessionId === sessionId && row.status === 'completed'),
        legacyActivityPreserved: legacyVersion === 1 ? oldActivity === null : oldActivity?.activityKey === activityKey,
        profileIdBackfilled: oldProgress?.profileId === 'local-default' && oldSession?.profileId === 'local-default',
        historyIndexBackfilled: sessionIndex.contains('historySortAt') && oldSession?.historySortAt === -oldSession?.updatedAt,
        startedIndexBackfilled: sessionIndex.contains('startedSortAt') && oldSession?.startedSortAt === -oldSession?.startedAt,
        dashboardSummaryBackfilled: summary?.sessionId === sessionId && summary?.routineId === 'day1' && summary?.status === 'completed',
        analysisSummaryBackfilled: analysis?.sessionId === sessionId && analysis?.analysisReliable === false && !Object.prototype.hasOwnProperty.call(analysis, 'performance'),
        historyApiHidesIndex: history.every(row => !Object.prototype.hasOwnProperty.call(row, 'historySortAt') && !Object.prototype.hasOwnProperty.call(row, 'startedSortAt')),
        legacySnapshotRestored: state?.e1s1 === true && backup.data.progress.some(row => row.routineId === 'day2' && row.snapshot?.e1s1 === true),
        legacyKeyRemovedAfterCommit: localStorage.getItem('fitlovers-day2-series-v1') === null,
        schemaMetaUpdated: (await read('meta', 'schemaVersion'))?.value === 8,
      };
      db.close();
      return result;
    }""", {"legacyVersion": legacy_version, "sessionId": seeded["sessionId"], "activityKey": seeded["activityKey"]})
    expected_stores = ['activity', 'meta', 'profiles', 'routineArchive', 'routineProgress', 'sessionAnalysisSummary', 'sessionDashboardSummary', 'sessions']
    required = (
        migrated['version'] == 8
        and migrated['stores'] == expected_stores
        and migrated['legacyProgressPreserved']
        and migrated['legacySessionPreserved']
        and migrated['legacyActivityPreserved']
        and migrated['profileIdBackfilled']
        and migrated['historyIndexBackfilled']
        and migrated['startedIndexBackfilled']
        and migrated['dashboardSummaryBackfilled']
        and migrated['analysisSummaryBackfilled']
        and migrated['historyApiHidesIndex']
        and migrated['legacySnapshotRestored']
        and migrated['legacyKeyRemovedAfterCommit']
        and migrated['schemaMetaUpdated']
    )
    if not required:
        raise AssertionError(f"La actualización real IndexedDB v{legacy_version}→v8 no conservó/migró el estado esperado: {migrated!r}")

    page.reload(wait_until="domcontentloaded")
    page.evaluate("() => { window.GymratikInstallGate = { isInstalled: () => true }; }")
    page.add_script_tag(url=f"{base_url}/progress-store.js")
    restored = page.evaluate("""async sessionId => {
      const state = await window.TrainingProgressStore.getRoutineState('day2');
      const history = await window.TrainingProgressStore.getHistory(10);
      return {
        restoredSeries: state?.e1s1 === true,
        historyCount: history.length,
        oldSessionStillAvailable: history.some(row => row.sessionId === sessionId),
        legacyKeyStillAbsent: localStorage.getItem('fitlovers-day2-series-v1') === null,
      };
    }""", seeded["sessionId"])
    if not (restored['restoredSeries'] and restored['historyCount'] == 2 and restored['oldSessionStillAvailable'] and restored['legacyKeyStillAbsent']):
        raise AssertionError(f"El estado migrado desde IndexedDB v{legacy_version} no sobrevivió una recarga: {restored!r}")
    return {'seeded': seeded, 'upgrade': migrated, 'reload': restored}


def verify_indexeddb_upgrade(page, base_url: str, legacy_version: int) -> dict[str, object]:
    """Verify direct v5/v6/v7→v8 upgrades, including the compact-analysis backfill."""
    if legacy_version not in {5, 6, 7}:
        raise ValueError(f"Versión base no soportada: {legacy_version}")
    page.route(
        f"**/__gymratik_idb_v{legacy_version}_fixture__",
        lambda route: route.fulfill(status=200, content_type="text/html", body=f"<!doctype html><title>IndexedDB v{legacy_version} fixture</title>"),
    )
    page.goto(f"{base_url}/__gymratik_idb_v{legacy_version}_fixture__", wait_until="domcontentloaded")
    seeded = page.evaluate("""async legacyVersion => {
      const request = indexedDB.open('entrenamiento-progress', legacyVersion);
      const now = Date.now();
      const session = {
        sessionId: 'v5-day3-session', routineId: 'day3', profileId: 'local-default',
        status: 'completed', completionKind: 'complete', startedAt: now - 60000,
        endedAt: now - 1000, updatedAt: now - 1000, historySortAt: -(now - 1000),
        startedSortAt: -(now - 60000), completedSeries: 1, totalSeries: 22,
        performance: [{ exerciseId: '1', setKey: 'e1s1', reps: 10, load: 40 }],
      };
      await new Promise((resolve, reject) => {
        request.onupgradeneeded = () => {
          const db = request.result;
          const progress = db.createObjectStore('routineProgress', { keyPath: 'routineId' });
          progress.createIndex('updatedAt', 'updatedAt');
          progress.createIndex('profileId', 'profileId');
          const sessions = db.createObjectStore('sessions', { keyPath: 'sessionId' });
          sessions.createIndex('routineId', 'routineId');
          sessions.createIndex('status', 'status');
          sessions.createIndex('endedAt', 'endedAt');
          sessions.createIndex('profileId', 'profileId');
          sessions.createIndex('historySortAt', 'historySortAt');
          if (legacyVersion >= 7) sessions.createIndex('startedSortAt', 'startedSortAt');
          if (legacyVersion >= 6) {
            const summaries = db.createObjectStore('sessionDashboardSummary', { keyPath: 'sessionId' });
            summaries.createIndex('routineId', 'routineId');
          }
          const activity = db.createObjectStore('activity', { keyPath: 'activityKey' });
          for (const index of ['routineId', 'dayKey', 'hourKey', 'minuteKey', 'updatedAt', 'profileId']) activity.createIndex(index, index);
          db.createObjectStore('profiles', { keyPath: 'profileId' });
          db.createObjectStore('meta', { keyPath: 'key' });
          const archives = db.createObjectStore('routineArchive', { keyPath: 'archiveId' });
          for (const index of ['routineId', 'recordedWeek', 'archivedAt', 'profileId']) archives.createIndex(index, index);
        };
        request.onerror = () => reject(request.error);
        request.onsuccess = () => {
          const db = request.result;
          const tx = db.transaction(legacyVersion >= 6 ? ['sessions', 'sessionDashboardSummary'] : ['sessions'], 'readwrite');
          tx.objectStore('sessions').put(session);
          if (legacyVersion >= 6) tx.objectStore('sessionDashboardSummary').put({
            sessionId: session.sessionId, routineId: session.routineId, profileId: session.profileId,
            status: session.status, completionKind: session.completionKind, startedAt: session.startedAt,
            endedAt: session.endedAt, completedSeries: session.completedSeries, totalSeries: session.totalSeries,
          });
          tx.oncomplete = () => { db.close(); resolve(); };
          tx.onerror = () => reject(tx.error);
        };
      });
      return { sessionId: session.sessionId, performanceCount: session.performance.length };
    }""", legacy_version)

    page.evaluate("() => { window.GymratikInstallGate = { isInstalled: () => true }; }")
    page.add_script_tag(url=f"{base_url}/progress-store.js")
    result = page.evaluate("""async sessionId => {
      await window.TrainingProgressStore.getHistory(1);
      const db = await new Promise((resolve, reject) => {
        const request = indexedDB.open('entrenamiento-progress', 8);
        request.onsuccess = () => resolve(request.result);
        request.onerror = () => reject(request.error);
      });
      const read = storeName => new Promise((resolve, reject) => {
        const request = db.transaction([storeName], 'readonly').objectStore(storeName).get(sessionId);
        request.onsuccess = () => resolve(request.result);
        request.onerror = () => reject(request.error);
      });
      const canonical = await read('sessions');
      const summary = await read('sessionDashboardSummary');
      const analysis = await read('sessionAnalysisSummary');
      const meta = await new Promise((resolve, reject) => {
        const request = db.transaction(['meta'], 'readonly').objectStore('meta').get('schemaVersion');
        request.onsuccess = () => resolve(request.result);
        request.onerror = () => reject(request.error);
      });
      const startedIndexBackfilled = db.transaction(['sessions'], 'readonly').objectStore('sessions').indexNames.contains('startedSortAt') && canonical?.startedSortAt === -canonical?.startedAt;
      db.close();
      const history = await window.TrainingProgressStore.getHistory(5);
      return {
        version: 8,
        startedIndexBackfilled,
        publicHistoryHidesStartedIndex: history.every(row => !Object.prototype.hasOwnProperty.call(row, 'startedSortAt')),
        summaryBackfilled: summary?.sessionId === sessionId && summary.completedSeries === 1,
        summaryOmitsPerformance: summary && !Object.prototype.hasOwnProperty.call(summary, 'performance'),
        analysisBackfilled: analysis?.sessionId === sessionId && analysis.analysisSetCount === 1 && analysis.analysisExerciseIds?.[0] === '1' && analysis.analysisReliable === true,
        analysisOmitsPerformance: analysis && !Object.prototype.hasOwnProperty.call(analysis, 'performance'),
        detailPreserved: canonical?.performance?.length === 1,
        historyPreserved: history.some(row => row.sessionId === sessionId),
        schemaMetaUpdated: meta?.value === 8,
      };
    }""", seeded['sessionId'])
    if not all(result.values()):
        raise AssertionError(f"El upgrade real IndexedDB v{legacy_version}→v8 no conservó la sesión ni creó su resumen compacto: {result!r}")

    page.reload(wait_until='domcontentloaded')
    page.evaluate("() => { window.GymratikInstallGate = { isInstalled: () => true }; }")
    page.add_script_tag(url=f"{base_url}/progress-store.js")
    restored = page.evaluate("""async sessionId => {
      const dashboard = await window.TrainingProgressStore.getDashboard();
      const history = await window.TrainingProgressStore.getHistory(5);
      return {
        summaryStillReadable: dashboard.sessionsCompleted === 1,
        sessionStillReadable: history.some(row => row.sessionId === sessionId),
      };
    }""", seeded['sessionId'])
    if not all(restored.values()):
        raise AssertionError(f"La sesión actualizada desde v5 no sobrevivió la recarga: {restored!r}")
    return {'seeded': seeded, 'upgrade': result, 'reload': restored}


def verify_backup_import_abort_is_atomic(page, base_url: str) -> dict[str, object]:
    """A native IndexedDB abort must leave the previously imported backup intact."""
    page.route(
        "**/__gymratik_idb_import_rollback_fixture__",
        lambda route: route.fulfill(status=200, content_type="text/html", body="<!doctype html><title>Import rollback fixture</title>"),
    )
    page.goto(f"{base_url}/__gymratik_idb_import_rollback_fixture__", wait_until="domcontentloaded")
    page.evaluate("() => { window.GymratikInstallGate = { isInstalled: () => true }; }")
    page.add_script_tag(url=f"{base_url}/progress-store.js")
    result = page.evaluate("""async () => {
      const store = window.TrainingProgressStore;
      const makeBackup = (displayName, sessionId, setKey) => ({
        format: 'gymratik-backup', schemaVersion: 4,
        profile: { schemaVersion: 3, displayName, birthDate: '', sex: 'unspecified', heightCm: 170, goal: 'hypertrophy', units: 'metric' },
        data: {
          progress: [{ routineId: 'day1', doneSeries: 1, totalSeries: 23, updatedAt: 100, snapshot: { [setKey]: true } }],
          sessions: [{ sessionId, routineId: 'day1', label: displayName, startedAt: 100, endedAt: 200, status: 'completed', completionKind: 'complete', completedSeries: 1, totalSeries: 23, updatedAt: 200, performance: [], warmupPerformance: [] }],
          activity: [{ activityKey: `${sessionId}:activity`, routineId: 'day1', sessionId, dayKey: '2026-12-30', completedSeries: 1, updatedAt: 200 }],
          archives: [],
        },
      });
      await store.importData(makeBackup('Antes del fallo', 'rollback-preserved-session', 'e1s1'));
      const originalPut = IDBObjectStore.prototype.put;
      let injectedFailure = false;
      IDBObjectStore.prototype.put = function(value, key) {
        if (!injectedFailure && this.name === 'sessions') {
          injectedFailure = true;
          throw new Error('fallo inyectado durante el reemplazo');
        }
        return originalPut.call(this, value, key);
      };
      let rejection = '';
      try {
        await store.importData(makeBackup('Importación incompleta', 'rollback-rejected-session', 'e1s2'));
      } catch (error) {
        rejection = String(error?.message || error);
      } finally {
        IDBObjectStore.prototype.put = originalPut;
      }
      const [backup, history, dashboard] = await Promise.all([
        store.exportData(), store.getHistory(10), store.getDashboard(),
      ]);
      const database = await new Promise((resolve, reject) => {
        const request = indexedDB.open('entrenamiento-progress', 8);
        request.onsuccess = () => resolve(request.result);
        request.onerror = () => reject(request.error);
      });
      const readAnalysis = sessionId => new Promise((resolve, reject) => {
        const request = database.transaction(['sessionAnalysisSummary'], 'readonly').objectStore('sessionAnalysisSummary').get(sessionId);
        request.onsuccess = () => resolve(request.result);
        request.onerror = () => reject(request.error);
      });
      const preservedAnalysis = await readAnalysis('rollback-preserved-session');
      const legacyV3 = makeBackup('Respaldo legado v3', 'legacy-v3-session', 'e1s3');
      legacyV3.schemaVersion = 3;
      delete legacyV3.data.sessions[0].warmupPerformance;
      await store.importData(legacyV3);
      const [legacyExport, legacyHistory] = await Promise.all([
        store.exportData(), store.getHistory(10),
      ]);
      const legacyAnalysis = await readAnalysis('legacy-v3-session');
      database.close();
      return {
        injectedFailure,
        rejected: rejection === 'fallo inyectado durante el reemplazo',
        profilePreserved: backup.profile.displayName === 'Antes del fallo',
        progressPreserved: backup.data.progress[0]?.snapshot?.e1s1 === true && backup.data.progress[0]?.snapshot?.e1s2 !== true,
        sessionPreserved: history.length === 1 && history[0].sessionId === 'rollback-preserved-session',
        activityAndSummaryPreserved: dashboard.sessionsCompleted === 1 && dashboard.recordedSeries === 1,
        analysisProjectionPreservedOnAbort: preservedAnalysis?.sessionId === 'rollback-preserved-session' && !Object.prototype.hasOwnProperty.call(preservedAnalysis, 'performance'),
        rejectedSessionAbsent: !history.some(item => item.sessionId === 'rollback-rejected-session'),
        legacyV3Accepted: legacyHistory.length === 1 && legacyHistory[0].sessionId === 'legacy-v3-session',
        legacyV3ReexportedAsCurrentSchema: legacyExport.schemaVersion === 5,
        legacyV3MissingWarmupDefaultsToEmpty: Array.isArray(legacyHistory[0]?.warmupPerformance) && legacyHistory[0].warmupPerformance.length === 0,
        analysisProjectionRebuiltOnImport: legacyAnalysis?.sessionId === 'legacy-v3-session' && !Object.prototype.hasOwnProperty.call(legacyAnalysis, 'performance'),
      };
    }""")
    if not all(result.values()):
        raise AssertionError(f"La importación abortada alteró datos previos de IndexedDB: {result!r}")
    return result


def main() -> int:
    server = create_isolated_server()
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base_url = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="msedge", headless=True)
            try:
                legacy_upgrades = {}
                for legacy_version in (1, 2):
                    context = browser.new_context(service_workers="block")
                    page = context.new_page()
                    legacy_upgrades[f"v{legacy_version}"] = verify_indexeddb_legacy_upgrade(page, base_url, legacy_version)
                    context.close()
                context = browser.new_context(service_workers="block")
                page = context.new_page()
                result = verify_indexeddb_v4_upgrade(page, base_url)
                context.close()
                context = browser.new_context(service_workers="block")
                page = context.new_page()
                current_upgrades = {}
                for legacy_version in (5, 6, 7):
                    context.close()
                    context = browser.new_context(service_workers="block")
                    page = context.new_page()
                    current_upgrades[f"v{legacy_version}"] = verify_indexeddb_upgrade(page, base_url, legacy_version)
                context.close()
                context = browser.new_context(service_workers="block")
                page = context.new_page()
                import_rollback = verify_backup_import_abort_is_atomic(page, base_url)
                context.close()
                context = browser.new_context(service_workers="block")
                version_change = verify_open_tab_after_database_upgrade(context, base_url)
                context.close()
                context = browser.new_context(service_workers="block")
                blocked_retry = verify_blocked_upgrade_can_retry(context, base_url)
                context.close()
            finally:
                browser.close()
        print(json.dumps({'status': 'E2E_IDB_UPGRADE_OK', 'legacyUpgrades': legacy_upgrades, 'v4ToV8': result, 'currentUpgrades': current_upgrades, 'importRollback': import_rollback, 'versionChange': version_change, 'blockedRetry': blocked_retry}, ensure_ascii=False, indent=2))
        return 0
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


if __name__ == '__main__':
    raise SystemExit(main())
