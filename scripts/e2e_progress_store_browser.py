"""Prueba de navegador para actualizar IndexedDB v3 a v4 con datos existentes.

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
sys.path.insert(0, str(ROOT / "scripts"))
from e2e_routine_activity_check import create_isolated_server  # noqa: E402


def verify_indexeddb_v3_upgrade(page, base_url: str) -> dict[str, object]:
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
      const request = indexedDB.open('entrenamiento-progress', 3);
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
          const futureData = db.createObjectStore('futureData', { keyPath: 'id' });
          const startedAt = now - 60000;
          const endedAt = now - 30000;
          progress.put({
            routineId: 'day2', profileId: 'local-default', sessionId: 'v3-day2-session',
            snapshot: { e2s1: true, __timing: { sessionStartedAt: startedAt, sessionEndedAt: endedAt, sessionEndReason: 'complete', warmup: { phase: 'done' } } },
            sessionStartedAt: startedAt, sessionEndedAt: endedAt, sessionEndReason: 'complete',
            stateUpdatedAt: endedAt, updatedAt: endedAt, capturedAt: endedAt, doneSeries: 1,
          });
          sessions.put({ sessionId: 'v3-day2-session', routineId: 'day2', profileId: 'local-default', status: 'completed', startedAt, endedAt, updatedAt: endedAt, performance: [], warmupPerformance: [] });
          activity.put({ activityKey: 'v3-day2-activity', routineId: 'day2', profileId: 'local-default', dayKey, hourKey, minuteKey, updatedAt: endedAt, completedSeries: 1 });
          profiles.put({ profileId: 'local-default', displayName: 'Perfil v3', birthDate: '', sex: 'female', heightCm: 168, goal: 'hypertrophy', units: 'metric', reminderDays: [], remindersEnabled: false, createdAt: now - 86400000, updatedAt: now - 30000, schemaVersion: 3 });
          meta.put({ key: 'schemaVersion', value: 3, updatedAt: now - 30000 });
          futureData.put({ id: 'keep-me', value: 'desconocido-preservado' });
        };
        request.onerror = () => reject(request.error);
        request.onsuccess = () => { request.result.close(); resolve(); };
      });
      const state = { e4s1: true, __timing: { sessionStartedAt: now - 10000, sessionEndedAt: 0, warmup: { phase: 'done' } } };
      localStorage.setItem('fitlovers-day4-series-v1', JSON.stringify(state));
      return { version: 3, profileName: 'Perfil v3', seededKeys: ['day2', 'v3-day2-session', 'v3-day2-activity', 'keep-me'] };
    }""")

    page.evaluate("() => { window.GymratikInstallGate = { isInstalled: () => true }; }")
    page.add_script_tag(url=f"{base_url}/progress-store.js")
    migrated = page.evaluate("""async () => {
      const backup = await window.TrainingProgressStore.exportData();
      const db = await new Promise((resolve, reject) => {
        const request = indexedDB.open('entrenamiento-progress', 4);
        request.onsuccess = () => resolve(request.result);
        request.onerror = () => reject(request.error);
      });
      const future = await new Promise((resolve, reject) => {
        const request = db.transaction(['futureData'], 'readonly').objectStore('futureData').get('keep-me');
        request.onsuccess = () => resolve(request.result);
        request.onerror = () => reject(request.error);
      });
      const progress = backup.data.progress;
      const sessions = backup.data.sessions;
      const activity = backup.data.activity;
      const result = {
        version: db.version,
        stores: [...db.objectStoreNames].sort(),
        profileName: backup.profile.displayName,
        previousProgressPreserved: progress.some(row => row.routineId === 'day2' && row.snapshot?.e2s1 === true),
        previousSessionPreserved: sessions.some(row => row.sessionId === 'v3-day2-session'),
        previousActivityPreserved: activity.some(row => row.activityKey === 'v3-day2-activity'),
        unknownStorePreserved: future?.value === 'desconocido-preservado',
        legacySnapshotMigrated: progress.some(row => row.routineId === 'day4' && row.snapshot?.e4s1 === true),
        legacyKeyRemovedAfterCommit: localStorage.getItem('fitlovers-day4-series-v1') === null,
      };
      db.close();
      return result;
    }""")
    expected_stores = ['activity', 'futureData', 'meta', 'profiles', 'routineArchive', 'routineProgress', 'sessions']
    required = (
        migrated['version'] == 4
        and migrated['stores'] == expected_stores
        and migrated['profileName'] == seeded['profileName']
        and migrated['previousProgressPreserved']
        and migrated['previousSessionPreserved']
        and migrated['previousActivityPreserved']
        and migrated['unknownStorePreserved']
        and migrated['legacySnapshotMigrated']
        and migrated['legacyKeyRemovedAfterCommit']
    )
    if not required:
        raise AssertionError(f"La actualización real IndexedDB v3→v4 no conservó/migró el estado esperado: {migrated!r}")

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


def main() -> int:
    server = create_isolated_server()
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base_url = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="msedge", headless=True)
            try:
                context = browser.new_context(service_workers="block")
                page = context.new_page()
                result = verify_indexeddb_v3_upgrade(page, base_url)
                context.close()
            finally:
                browser.close()
        print(json.dumps({'status': 'E2E_IDB_UPGRADE_OK', **result}, ensure_ascii=False, indent=2))
        return 0
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


if __name__ == '__main__':
    raise SystemExit(main())
