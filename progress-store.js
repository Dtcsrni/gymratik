(() => {
  'use strict';

  const DB_NAME = 'entrenamiento-progress';
  const DB_VERSION = 8;
  const PROGRESS_STORE = 'routineProgress';
  const SESSION_STORE = 'sessions';
  const SESSION_SUMMARY_STORE = 'sessionDashboardSummary';
  const SESSION_ANALYSIS_STORE = 'sessionAnalysisSummary';
  const ACTIVITY_STORE = 'activity';
  const PROFILE_STORE = 'profiles';
  const META_STORE = 'meta';
  const ROUTINE_ARCHIVE_STORE = 'routineArchive';
  const DEFAULT_PROFILE_ID = 'local-default';
  const PROFILE_SCHEMA_VERSION = 4;
  const BACKUP_SCHEMA_VERSION = 5;
  const MAX_SNAPSHOT_BYTES = 1024 * 1024;
  const LEGACY_FALLBACK_KEYS = [
    'entrenamiento-progress-fallback-v1',
    'entrenamiento-progress-fallback-v2',
    'entrenamiento-progress-fallback-v3',
  ];
  const LEGACY_PROGRESS_ARCHIVE_KEY = 'gymratik-legacy-progress-archive-v1';
  const LEGACY_STORAGE_MIGRATION_KEY = 'routine-snapshot-storage-v1';
  const ROUTINES = {
    day1: { label: 'Día 1 · Espalda, bíceps y deltoides posteriores', totalExercises: 7, totalSeries: 23 },
    day2: { label: 'Día 2 · Cuádriceps, glúteos e isquiosurales', totalExercises: 7, totalSeries: 23 },
    day3: { label: 'Día 3 · Pecho, hombros y tríceps', totalExercises: 7, totalSeries: 22 },
    day4: { label: 'Día 4 · Pierna, cadera y abdomen', totalExercises: 7, totalSeries: 22 },
  };
  const pad = value => String(value).padStart(2, '0');
  const numberOrZero = value => {
    const numeric = Number(value);
    return Number.isFinite(numeric) ? numeric : 0;
  };
  const nonNegativeNumber = value => Math.max(0, numberOrZero(value));

  function requireInstalledApp() {
    if (!window.GymratikInstallGate?.isInstalled()) {
      throw new Error('Instala Gymratik para guardar y consultar tu perfil y avance.');
    }
  }

  function defaultProfile(timestamp = Date.now()) {
    return {
      profileId: DEFAULT_PROFILE_ID,
      displayName: '',
      birthDate: '',
      sex: '',
      heightCm: null,
      goal: 'general-fitness',
      units: 'metric',
      cosmeticLoadout: { themeId: null, accessoryId: null, petId: null },
      reminderDays: [],
      remindersEnabled: false,
      createdAt: timestamp,
      updatedAt: timestamp,
      schemaVersion: PROFILE_SCHEMA_VERSION,
    };
  }

  function normalizeProfile(input = {}) {
    const value = input && typeof input === 'object' ? input : {};
    const base = defaultProfile(Number(value.createdAt) || Date.now());
    const displayName = String(value.displayName || '').trim().slice(0, 80);
    const birthDate = String(value.birthDate || '').trim();
    if (birthDate && !/^\d{4}-\d{2}-\d{2}$/.test(birthDate)) throw new Error('La fecha de nacimiento no es válida');
    if (birthDate) {
      const [year, month, day] = birthDate.split('-').map(Number);
      const parsed = new Date(0);
      parsed.setUTCFullYear(year, month - 1, day);
      parsed.setUTCHours(0, 0, 0, 0);
      if (parsed.getUTCFullYear() !== year || parsed.getUTCMonth() !== month - 1 || parsed.getUTCDate() !== day) {
        throw new Error('La fecha de nacimiento no es válida');
      }
      if (birthDate > timeKeys().dayKey) throw new Error('La fecha de nacimiento no puede estar en el futuro');
    }
    const sex = ['', 'female', 'male', 'nonbinary', 'prefer-not-to-say'].includes(value.sex) ? value.sex : '';
    const height = value.heightCm === '' || value.heightCm === null || value.heightCm === undefined ? null : Number(value.heightCm);
    if (height !== null && (!Number.isFinite(height) || height < 100 || height > 250)) throw new Error('La altura debe estar entre 100 y 250 cm');
    const goal = ['strength', 'hypertrophy', 'general-fitness', 'mobility', 'health'].includes(value.goal) ? value.goal : base.goal;
    const units = value.units === 'imperial' ? 'imperial' : 'metric';
    const reminderDays = [...new Set((Array.isArray(value.reminderDays) ? value.reminderDays : [])
      .map(Number).filter(day => Number.isInteger(day) && day >= 0 && day <= 6))].sort();
    const loadout = value.cosmeticLoadout && typeof value.cosmeticLoadout === 'object' ? value.cosmeticLoadout : {};
    const cosmeticId = (input, prefix, maximum) => {
      if (typeof input !== 'string' || !new RegExp(`^${prefix}\\d{3}$`).test(input)) return null;
      const index = Number(input.slice(1));
      return index >= 1 && index <= maximum ? input : null;
    };
    return {
      ...base,
      profileId: DEFAULT_PROFILE_ID,
      displayName,
      birthDate,
      sex,
      heightCm: height === null ? null : Math.round(height * 10) / 10,
      goal,
      units,
      cosmeticLoadout: {
        themeId: cosmeticId(loadout.themeId, 'T', 20),
        accessoryId: cosmeticId(loadout.accessoryId, 'A', 60),
        petId: cosmeticId(loadout.petId, 'E', 20),
      },
      reminderDays,
      remindersEnabled: value.remindersEnabled === true && reminderDays.length > 0,
      createdAt: Number(value.createdAt) || base.createdAt,
      updatedAt: Number(value.updatedAt) || Date.now(),
      schemaVersion: PROFILE_SCHEMA_VERSION,
    };
  }

  function timeKeys(timestamp = Date.now()) {
    const date = new Date(timestamp);
    const dayKey = `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
    const hourKey = `${dayKey}T${pad(date.getHours())}`;
    const minuteKey = `${hourKey}:${pad(date.getMinutes())}`;
    return { dayKey, hourKey, minuteKey };
  }

  function trainingWeekKey(timestamp = Date.now()) {
    const date = new Date(timestamp);
    date.setHours(0, 0, 0, 0);
    date.setDate(date.getDate() - ((date.getDay() + 6) % 7));
    return timeKeys(date.getTime()).dayKey;
  }

  function temporalRelation(timestamp, referenceTimestamp = Date.now()) {
    if (!timestamp) return 'none';
    const source = timeKeys(timestamp);
    const reference = timeKeys(referenceTimestamp);
    if (source.minuteKey === reference.minuteKey) return 'same-minute';
    if (source.hourKey === reference.hourKey) return 'same-hour';
    if (source.dayKey === reference.dayKey) return 'same-day';
    return 'other-day';
  }

  function sameLocalDay(timestamp, referenceTimestamp = Date.now()) {
    return Boolean(timestamp) && timeKeys(timestamp).dayKey === timeKeys(referenceTimestamp).dayKey;
  }

  let databasePromise;
  let databaseHandle;
  let legacyMigrationPromise;
  const writeQueues = new Map();
  const DATA_UPDATE_EVENTS = new Set(['training-progress-updated', 'training-profile-updated']);
  let dataUpdateChannel = null;

  try {
    if (typeof window.BroadcastChannel === 'function') {
      dataUpdateChannel = new window.BroadcastChannel('gymratik-local-data-v1');
      dataUpdateChannel.onmessage = (event) => {
        const name = event?.data?.name;
        if (!DATA_UPDATE_EVENTS.has(name) || (typeof document !== 'undefined' && document.hidden)) return;
        window.dispatchEvent(new CustomEvent(name, { detail: { source: 'indexeddb-cross-tab' } }));
      };
    }
  } catch (_) {
    // IndexedDB remains authoritative; browsers without a usable channel refresh on visibility.
    dataUpdateChannel = null;
  }

  const emit = (name, detail = {}) => {
    window.dispatchEvent(new CustomEvent(name, { detail }));
    if (!dataUpdateChannel || !DATA_UPDATE_EVENTS.has(name)) return;
    try {
      dataUpdateChannel.postMessage({ name });
    } catch (error) {
      console.warn('No se pudo notificar el cambio local a otras pestañas.', error);
    }
  };

  function storageOperationError(error, fallbackMessage = 'No se pudo abrir IndexedDB') {
    if (error?.name === 'VersionError' || error?.name === 'InvalidStateError') {
      const upgradeError = new Error('Gymratik se actualizó en otra pestaña. Recarga esta pestaña para continuar; tus datos guardados siguen intactos.');
      upgradeError.name = 'DatabaseUpgradeRequiredError';
      return upgradeError;
    }
    return error || new Error(fallbackMessage);
  }

  function openDatabase() {
    if (databasePromise) return databasePromise;
    if (!('indexedDB' in window)) return Promise.reject(new Error('IndexedDB no está disponible'));
    databasePromise = new Promise((resolve, reject) => {
      let previousDatabaseVersion;
      const request = window.indexedDB.open(DB_NAME, DB_VERSION);
      request.onupgradeneeded = (event) => {
        previousDatabaseVersion = event.oldVersion;
        const db = request.result;
        if (!db.objectStoreNames.contains(PROGRESS_STORE)) {
          const store = db.createObjectStore(PROGRESS_STORE, { keyPath: 'routineId' });
          store.createIndex('updatedAt', 'updatedAt');
        }
        if (!db.objectStoreNames.contains(SESSION_STORE)) {
          const store = db.createObjectStore(SESSION_STORE, { keyPath: 'sessionId' });
          store.createIndex('routineId', 'routineId');
          store.createIndex('status', 'status');
          store.createIndex('endedAt', 'endedAt');
        }
        if (!db.objectStoreNames.contains(SESSION_SUMMARY_STORE)) {
          const store = db.createObjectStore(SESSION_SUMMARY_STORE, { keyPath: 'sessionId' });
          store.createIndex('routineId', 'routineId');
          store.createIndex('historySortAt', 'historySortAt');
        }
        if (!db.objectStoreNames.contains(SESSION_ANALYSIS_STORE)) {
          const store = db.createObjectStore(SESSION_ANALYSIS_STORE, { keyPath: 'sessionId' });
          store.createIndex('routineId', 'routineId');
          store.createIndex('startedSortAt', 'startedSortAt');
        }
        if (!db.objectStoreNames.contains(ACTIVITY_STORE)) {
          const store = db.createObjectStore(ACTIVITY_STORE, { keyPath: 'activityKey' });
          store.createIndex('routineId', 'routineId');
          store.createIndex('dayKey', 'dayKey');
          store.createIndex('hourKey', 'hourKey');
          store.createIndex('minuteKey', 'minuteKey');
          store.createIndex('updatedAt', 'updatedAt');
        }
        if (!db.objectStoreNames.contains(PROFILE_STORE)) {
          db.createObjectStore(PROFILE_STORE, { keyPath: 'profileId' });
        }
        if (!db.objectStoreNames.contains(META_STORE)) {
          db.createObjectStore(META_STORE, { keyPath: 'key' });
        }
        if (!db.objectStoreNames.contains(ROUTINE_ARCHIVE_STORE)) {
          const store = db.createObjectStore(ROUTINE_ARCHIVE_STORE, { keyPath: 'archiveId' });
          store.createIndex('routineId', 'routineId');
          store.createIndex('recordedWeek', 'recordedWeek');
          store.createIndex('archivedAt', 'archivedAt');
        }
        const sessionStore = request.transaction.objectStore(SESSION_STORE);
        const summaryStore = request.transaction.objectStore(SESSION_SUMMARY_STORE);
        const analysisStore = request.transaction.objectStore(SESSION_ANALYSIS_STORE);
        if (!summaryStore.indexNames.contains('historySortAt')) summaryStore.createIndex('historySortAt', 'historySortAt');
        if (!sessionStore.indexNames.contains('profileId')) sessionStore.createIndex('profileId', 'profileId');
        if (!sessionStore.indexNames.contains('historySortAt')) sessionStore.createIndex('historySortAt', 'historySortAt');
        if (!sessionStore.indexNames.contains('startedSortAt')) sessionStore.createIndex('startedSortAt', 'startedSortAt');
        const sessionCursor = sessionStore.openCursor();
        sessionCursor.onsuccess = () => {
          const cursor = sessionCursor.result;
          if (!cursor) return;
          const session = cursor.value;
          const historySortAt = -(Number(session.updatedAt) || Number(session.endedAt) || Number(session.startedAt) || 0);
          const startedSortAt = -(Number(session.startedAt) || 0);
          let changed = false;
          if (!session.profileId) {
            session.profileId = DEFAULT_PROFILE_ID;
            changed = true;
          }
          if (session.historySortAt !== historySortAt) {
            session.historySortAt = historySortAt;
            changed = true;
          }
          if (session.startedSortAt !== startedSortAt) {
            session.startedSortAt = startedSortAt;
            changed = true;
          }
          if (changed) cursor.update(session);
          summaryStore.put(toDashboardSession(session));
          if (previousDatabaseVersion < 8) analysisStore.put(toSessionAnalysis(session));
          cursor.continue();
        };
        const archiveStore = request.transaction.objectStore(ROUTINE_ARCHIVE_STORE);
        if (!archiveStore.indexNames.contains('profileId')) archiveStore.createIndex('profileId', 'profileId');
        if (!archiveStore.indexNames.contains('routineId')) archiveStore.createIndex('routineId', 'routineId');
        if (!archiveStore.indexNames.contains('recordedWeek')) archiveStore.createIndex('recordedWeek', 'recordedWeek');
        if (!archiveStore.indexNames.contains('archivedAt')) archiveStore.createIndex('archivedAt', 'archivedAt');
        const stores = [PROGRESS_STORE, ACTIVITY_STORE];
        stores.forEach((storeName) => {
          const store = request.transaction.objectStore(storeName);
          if (!store.indexNames.contains('profileId')) store.createIndex('profileId', 'profileId');
          const cursorRequest = store.openCursor();
          cursorRequest.onsuccess = () => {
            const cursor = cursorRequest.result;
            if (!cursor) return;
            const value = cursor.value;
            if (!value.profileId) {
              value.profileId = DEFAULT_PROFILE_ID;
              cursor.update(value);
            }
            cursor.continue();
          };
        });
        const profileStore = request.transaction.objectStore(PROFILE_STORE);
        const profileRequest = profileStore.get(DEFAULT_PROFILE_ID);
        profileRequest.onsuccess = () => {
          if (!profileRequest.result) profileStore.put(defaultProfile());
        };
        request.transaction.objectStore(META_STORE).put({ key: 'schemaVersion', value: DB_VERSION, updatedAt: Date.now() });
      };
      request.onsuccess = () => {
        const db = request.result;
        databaseHandle = db;
        db.onversionchange = (event) => {
          db.close();
          if (databaseHandle === db) {
            databaseHandle = undefined;
            databasePromise = undefined;
          }
          emit('training-database-versionchange', { previousVersion: event.oldVersion, version: event.newVersion });
        };
        if (previousDatabaseVersion > 0 && previousDatabaseVersion < DB_VERSION) {
          emit('training-database-upgraded', { version: DB_VERSION, previousVersion: previousDatabaseVersion, preservedExistingStores: true });
        }
        resolve(db);
      };
      request.onerror = () => {
        databasePromise = undefined;
        reject(storageOperationError(request.error));
      };
      request.onblocked = () => {
        databasePromise = undefined;
        reject(new Error('IndexedDB está bloqueada por otra pestaña'));
      };
    });
    return databasePromise;
  }

  function transaction(db, stores, mode, operation) {
    return new Promise((resolve, reject) => {
      let tx;
      try {
        tx = db.transaction(stores, mode);
      } catch (error) {
        reject(storageOperationError(error, 'No se pudo iniciar la transacción de IndexedDB'));
        return;
      }
      let result;
      try {
        result = operation(tx);
      } catch (error) {
        tx.abort();
        reject(storageOperationError(error, 'La transacción de IndexedDB falló'));
        return;
      }
      tx.oncomplete = () => resolve(result);
      tx.onerror = () => reject(storageOperationError(tx.error, 'Transacción de almacenamiento fallida'));
      tx.onabort = () => reject(storageOperationError(tx.error, 'Transacción de almacenamiento cancelada'));
    });
  }

  function enqueueWrite(routineId, operation) {
    const previous = writeQueues.get(routineId) || Promise.resolve();
    const next = previous.catch(() => {}).then(operation);
    let queued;
    queued = next.finally(() => {
      if (writeQueues.get(routineId) === queued) writeQueues.delete(routineId);
    });
    writeQueues.set(routineId, queued);
    return queued;
  }

  function stateMetrics(state, routine) {
    const seriesKeys = Object.keys(state || {}).filter((key) => /^e\d+s\d+$/.test(key));
    const byExercise = new Map();
    seriesKeys.forEach((key) => {
      const exercise = key.match(/^e(\d+)s\d+$/)?.[1];
      if (!exercise) return;
      if (!byExercise.has(exercise)) byExercise.set(exercise, []);
      byExercise.get(exercise).push(state[key] === true);
    });
    const doneSeries = seriesKeys.reduce((sum, key) => sum + Number(state[key] === true), 0);
    const skippedExercises = state?.__skippedExercises && typeof state.__skippedExercises === 'object' ? state.__skippedExercises : {};
    const completedExerciseIds = new Set([...byExercise.entries()]
      .filter(([, series]) => series.length > 0 && series.every(Boolean))
      .map(([exerciseId]) => exerciseId));
    Object.entries(skippedExercises).forEach(([exerciseId, skipped]) => {
      const numericId = Number(exerciseId);
      if (skipped === true && Number.isInteger(numericId) && numericId >= 1 && numericId <= routine.totalExercises) completedExerciseIds.add(exerciseId);
    });
    const completedExercises = completedExerciseIds.size;
    const skippedExerciseCount = Object.entries(skippedExercises).filter(([exerciseId, skipped]) => skipped === true && Number.isInteger(Number(exerciseId)) && Number(exerciseId) >= 1 && Number(exerciseId) <= routine.totalExercises).length;
    const timing = state && state.__timing && typeof state.__timing === 'object' ? state.__timing : {};
    const warmupCompleted = timing.warmup?.phase === 'done';
    const sessionStartedAt = Number.isFinite(Number(timing.sessionStartedAt)) ? Number(timing.sessionStartedAt) : 0;
    const sessionEndedAt = Number.isFinite(Number(timing.sessionEndedAt)) ? Number(timing.sessionEndedAt) : 0;
    const sessionEndReason = timing.sessionEndReason === 'expired'
      ? 'expired'
      : sessionEndedAt && timing.sessionEndReason === 'partial'
        ? 'partial'
        : sessionEndedAt ? 'complete' : 'active';
    const sessionExpiredAt = nonNegativeNumber(timing.sessionExpiredAt);
    return {
      totalExercises: routine.totalExercises,
      totalSeries: routine.totalSeries,
      doneSeries,
      warmupCompleted,
      completedExercises,
      skippedExerciseCount,
      sessionStartedAt,
      sessionEndedAt,
      sessionEndReason,
      sessionExpiredAt,
      sessionId: sessionStartedAt ? `${routine.id}:${sessionStartedAt}` : null,
    };
  }

  function cloneRoutineSnapshot(state) {
    if (!state || typeof state !== 'object' || Array.isArray(state)) return {};
    const serialized = JSON.stringify(state);
    if (typeof serialized !== 'string' || serialized.length > MAX_SNAPSHOT_BYTES) {
      throw new Error('El estado de la rutina excede el tamaño permitido para IndexedDB');
    }
    return JSON.parse(serialized);
  }

  function normalizeWarmupPerformance(records, fallbackUpdatedAt = Date.now(), strict = false) {
    const entries = Array.isArray(records)
      ? records
      : (records && typeof records === 'object'
        ? Object.entries(records).map(([exerciseId, value]) => ({ ...value, exerciseId }))
        : []);
    if (strict && entries.length > 100) throw new Error('El respaldo contiene demasiadas cargas de aproximación');
    return entries.slice(0, 100).flatMap((record) => {
      const exerciseId = String(record?.exerciseId || '');
      const load = record?.load === '' || record?.load === null || record?.load === undefined ? NaN : Number(record.load);
      const loadUnit = record?.loadUnit;
      const valid = record && typeof record === 'object'
        && /^([1-9]|[1-9]\d|100)$/.test(exerciseId)
        && Number.isFinite(load) && load > 0 && load <= 2000
        && (loadUnit === 'kg' || loadUnit === 'lb');
      if (!valid) {
        if (strict) throw new Error('El respaldo contiene una carga de aproximación inválida');
        return [];
      }
      const updatedAt = Number(record.updatedAt) || fallbackUpdatedAt;
      const loadKg = loadUnit === 'lb' ? load * 0.45359237 : load;
      return [{ exerciseId, load, loadUnit, loadKg, updatedAt }];
    });
  }

  function normalizeSnapshot({ routineId, state, totalExercises, totalSeries }) {
    const base = ROUTINES[routineId];
    if (!base) throw new Error(`Rutina no reconocida: ${routineId}`);
    const routine = { ...base, id: routineId, totalExercises: totalExercises || base.totalExercises, totalSeries: totalSeries || base.totalSeries };
    const metrics = stateMetrics(state || {}, routine);
    const capturedAt = Date.now();
    const temporal = timeKeys(capturedAt);
    const sessionId = metrics.sessionId;
    return {
      profileId: DEFAULT_PROFILE_ID,
      routineId,
      label: routine.label,
      totalExercises: metrics.totalExercises,
      totalSeries: metrics.totalSeries,
      doneSeries: metrics.doneSeries,
      completedSeriesKeys: Object.keys(state || {}).filter((key) => /^e\d+s\d+$/.test(key) && state[key] === true).slice(0, 100),
      warmupCompleted: metrics.warmupCompleted,
      completedExercises: metrics.completedExercises,
      skippedExercises: metrics.skippedExerciseCount,
      skippedExerciseIds: Object.entries(state?.__skippedExercises || {})
        .filter(([exerciseId, skipped]) => skipped === true && Number.isInteger(Number(exerciseId)) && Number(exerciseId) >= 1 && Number(exerciseId) <= routine.totalExercises)
        .map(([exerciseId]) => String(exerciseId)).slice(0, 100),
      sessionStartedAt: metrics.sessionStartedAt,
      sessionEndedAt: metrics.sessionEndedAt,
      sessionEndReason: metrics.sessionEndReason,
      sessionExpiredAt: metrics.sessionExpiredAt,
      sessionId,
      snapshot: cloneRoutineSnapshot(state),
      weekKey: trainingWeekKey(metrics.sessionStartedAt || capturedAt),
      performance: Object.entries(state?.__performance || {}).flatMap(([exerciseId, sets]) =>
        Object.entries(sets || {}).filter(([setKey, value]) => /^e\d+s\d+$/.test(setKey) && state[setKey] === true && value && Number.isFinite(Number(value.reps)) && Number(value.reps) >= 1)
          .map(([setKey, value]) => {
            const load = value.load === '' || value.load == null || !Number.isFinite(Number(value.load)) ? null : Math.min(2000, Math.max(0, Number(value.load)));
            const loadUnit = value.loadUnit === 'lb' ? 'lb' : 'kg';
            const durationMs = Number.isFinite(Number(value.durationMs)) ? Math.min(24 * 60 * 60 * 1000, Math.max(0, Math.round(Number(value.durationMs)))) : null;
            return { exerciseId: String(exerciseId).slice(0, 80), exerciseName: String(value.title || '').slice(0, 100), setKey, setNumber: Number(setKey.match(/s(\d+)$/)?.[1]) || 0, reps: Math.min(100, Math.round(Number(value.reps))), load, loadUnit, loadKg: load === null ? null : loadUnit === 'lb' ? load * 0.45359237 : load, ...(durationMs === null ? {} : { durationMs }), updatedAt: Number(value.updatedAt) || capturedAt };
          })
      ),
      warmupPerformance: normalizeWarmupPerformance(state?.__warmupPerformance, capturedAt),
      capturedAt,
      stateUpdatedAt: nonNegativeNumber(state?.__progressUpdatedAt) || capturedAt,
      ...temporal,
      activityKey: `${routineId}:${sessionId || 'unscheduled'}:${temporal.minuteKey}`,
      updatedAt: capturedAt,
    };
  }

  function toSession(record) {
    return {
      profileId: record.profileId || DEFAULT_PROFILE_ID,
      sessionId: record.sessionId,
      routineId: record.routineId,
      label: record.label,
      startedAt: record.sessionStartedAt,
      endedAt: record.sessionEndedAt || 0,
      expiredAt: nonNegativeNumber(record.sessionExpiredAt),
      status: record.sessionEndReason === 'expired' ? 'expired' : record.sessionEndedAt ? 'completed' : 'active',
      completionKind: record.sessionEndReason === 'expired' ? 'expired' : record.sessionEndReason === 'partial' ? 'partial' : (record.sessionEndedAt ? 'complete' : 'active'),
      completedSeries: nonNegativeNumber(record.doneSeries ?? record.completedSeries),
      warmupCompleted: record.warmupCompleted === true,
      completedExercises: nonNegativeNumber(record.completedExercises),
      skippedExercises: nonNegativeNumber(record.skippedExercises),
      totalSeries: nonNegativeNumber(record.totalSeries),
      updatedAt: record.updatedAt,
      historySortAt: -(Number(record.updatedAt) || Number(record.sessionEndedAt) || Number(record.sessionStartedAt) || 0),
      startedSortAt: -(Number(record.sessionStartedAt) || 0),
      performance: Array.isArray(record.performance) ? record.performance : [],
      warmupPerformance: normalizeWarmupPerformance(record.warmupPerformance, Number(record.updatedAt) || Date.now()),
    };
  }

  function toDashboardSession(session) {
    return {
      sessionId: session.sessionId,
      routineId: session.routineId,
      label: session.label,
      startedAt: session.startedAt,
      endedAt: session.endedAt,
      status: session.status,
      completionKind: session.completionKind,
      completedSeries: session.completedSeries,
      totalSeries: session.totalSeries,
      warmupCompleted: session.warmupCompleted === true,
      updatedAt: session.updatedAt,
      historySortAt: -(Number(session.updatedAt) || Number(session.endedAt) || Number(session.startedAt) || 0),
    };
  }

  function toSessionAnalysis(session) {
    const uniqueSets = new Map();
    let reliable = true;
    (Array.isArray(session.performance) ? session.performance : []).forEach((record) => {
      const exerciseId = String(record?.exerciseId || '').replace(/^e/i, '');
      const setKey = String(record?.setKey || '');
      const match = setKey.match(/^e(\d+)s(\d+)$/i);
      if (!match || match[1] !== exerciseId) {
        reliable = false;
        return;
      }
      uniqueSets.set(setKey, exerciseId);
    });
    const completedSeries = Math.max(0, Math.floor(Number(session.completedSeries) || 0));
    const analysisExerciseIds = [...uniqueSets.values()];
    if (analysisExerciseIds.length !== completedSeries) reliable = false;
    return {
      sessionId: session.sessionId,
      routineId: session.routineId,
      startedAt: session.startedAt,
      startedSortAt: -(Number(session.startedAt) || 0),
      endedAt: session.endedAt,
      status: session.status,
      completionKind: session.completionKind,
      completedSeries,
      totalSeries: session.totalSeries,
      warmupCompleted: session.warmupCompleted === true,
      analysisExerciseIds,
      analysisSetCount: analysisExerciseIds.length,
      analysisReliable: reliable,
    };
  }

  function putSession(tx, session) {
    tx.objectStore(SESSION_STORE).put(session);
    tx.objectStore(SESSION_SUMMARY_STORE).put(toDashboardSession(session));
    tx.objectStore(SESSION_ANALYSIS_STORE).put(toSessionAnalysis(session));
  }

  function toActivity(record) {
    const capturedAt = record.capturedAt || record.updatedAt || Date.now();
    const startedAt = Number(record.startedAt || record.sessionStartedAt) || 0;
    // Attribution to "today" must follow the workout start, not a later
    // persistence/backfill timestamp that can refresh an older session.
    const temporal = timeKeys(startedAt || capturedAt);
    const sessionId = record.sessionId || null;
    const activityKey = record.activityKey || `${record.routineId}:${sessionId || 'unscheduled'}:${temporal.minuteKey}`;
    return {
      profileId: record.profileId || DEFAULT_PROFILE_ID,
      activityKey,
      routineId: record.routineId,
      sessionId,
      label: record.label,
      dayKey: startedAt ? temporal.dayKey : record.dayKey || temporal.dayKey,
      hourKey: startedAt ? temporal.hourKey : record.hourKey || temporal.hourKey,
      minuteKey: startedAt ? temporal.minuteKey : record.minuteKey || temporal.minuteKey,
      capturedAt,
      completedSeries: nonNegativeNumber(record.doneSeries ?? record.completedSeries),
      warmupCompleted: record.warmupCompleted === true,
      totalSeries: nonNegativeNumber(record.totalSeries),
      startedAt: startedAt || 0,
      endedAt: Number(record.endedAt || record.sessionEndedAt) || 0,
      completionKind: record.completionKind || (record.sessionEndReason === 'partial' ? 'partial' : (record.sessionEndedAt ? 'complete' : undefined)),
      updatedAt: record.updatedAt,
      performance: Array.isArray(record.performance) ? record.performance : [],
    };
  }

  function legacyRoutineHasProgress(state) {
    return Object.entries(state || {}).some(([key, value]) => (/^e\d+s\d+$/.test(key) || /^w\d+$/.test(key)) && value === true)
      || Object.values(state?.__skippedExercises || {}).some(value => value === true)
      || Boolean(state?.__timing?.warmup?.phase === 'done' || Number(state?.__timing?.sessionStartedAt) > 0);
  }

  function stableHash(value) {
    let hash = 2166136261;
    for (let index = 0; index < value.length; index += 1) {
      hash ^= value.charCodeAt(index);
      hash = Math.imul(hash, 16777619);
    }
    return (hash >>> 0).toString(36);
  }

  function readLegacyStorage() {
    const values = new Map();
    for (const routineId of Object.keys(ROUTINES)) {
      const key = `fitlovers-${routineId}-series-v1`;
      const value = window.localStorage.getItem(key);
      if (value !== null) values.set(key, value);
    }
    for (const key of [...LEGACY_FALLBACK_KEYS, LEGACY_PROGRESS_ARCHIVE_KEY]) {
      const value = window.localStorage.getItem(key);
      if (value !== null) values.set(key, value);
    }
    return values;
  }

  function makeArchiveRecord(routineId, snapshot, sourceKey, index = 0, archivedAt = Date.now(), recordedWeek = '') {
    const serialized = JSON.stringify(snapshot);
    const timestamp = Number(archivedAt) || Date.now();
    return {
      archiveId: `${routineId || 'legacy'}:${timestamp}:${stableHash(`${sourceKey}:${index}:${serialized}`)}`,
      profileId: DEFAULT_PROFILE_ID,
      routineId: ROUTINES[routineId] ? routineId : 'legacy',
      sourceKey,
      recordedWeek: typeof recordedWeek === 'string' ? recordedWeek : '',
      archivedAt: timestamp,
      snapshot: cloneRoutineSnapshot(snapshot),
    };
  }

  function collectLegacyMigration(values) {
    const progress = [];
    const sessions = [];
    const activity = [];
    const profiles = [];
    const archives = [];
    const now = Date.now();

    Object.keys(ROUTINES).forEach((routineId) => {
      const key = `fitlovers-${routineId}-series-v1`;
      const raw = values.get(key);
      if (raw === undefined) return;
      let state;
      try { state = JSON.parse(raw); } catch (_) {
        archives.push({ archiveId: `legacy-raw:${stableHash(`${key}:${raw}`)}`, profileId: DEFAULT_PROFILE_ID, routineId, sourceKey: key, recordedWeek: '', archivedAt: now, rawValue: raw });
        return;
      }
      if (!state || typeof state !== 'object' || Array.isArray(state) || !legacyRoutineHasProgress(state)) return;
      const startedAt = nonNegativeNumber(state.__timing?.sessionStartedAt);
      const endedAt = nonNegativeNumber(state.__timing?.sessionEndedAt);
      const recordedWeek = startedAt ? trainingWeekKey(startedAt) : (typeof state.__routineWeek === 'string' ? state.__routineWeek : '');
      const activeSession = startedAt > 0 && endedAt === 0;
      if (!startedAt || !sameLocalDay(startedAt, now)) {
        archives.push(makeArchiveRecord(routineId, state, key, 0, nonNegativeNumber(state.__progressUpdatedAt) || startedAt || now, recordedWeek));
        const expiredRecord = normalizeSnapshot({ routineId, state });
        if (expiredRecord.sessionId && activeSession) {
          expiredRecord.sessionEndReason = 'expired';
          expiredRecord.sessionExpiredAt = now;
          sessions.push(toSession(expiredRecord));
        }
        return;
      }
      const record = normalizeSnapshot({ routineId, state });
      const stateTimestamp = nonNegativeNumber(state.__progressUpdatedAt) || startedAt || 0;
      if (stateTimestamp) {
        record.stateUpdatedAt = stateTimestamp;
        record.updatedAt = stateTimestamp;
      }
      progress.push(record);
      if (record.sessionId) sessions.push(toSession(record));
      if (record.warmupCompleted && record.doneSeries > 0) activity.push(toActivity(record));
    });

    LEGACY_FALLBACK_KEYS.forEach((key) => {
      const raw = values.get(key);
      if (raw === undefined) return;
      let legacy;
      try { legacy = JSON.parse(raw); } catch (_) {
        archives.push({ archiveId: `legacy-raw:${stableHash(`${key}:${raw}`)}`, profileId: DEFAULT_PROFILE_ID, routineId: 'legacy', sourceKey: key, recordedWeek: '', archivedAt: now, rawValue: raw });
        return;
      }
      if (!legacy || typeof legacy !== 'object' || Array.isArray(legacy)) return;
      const progressRows = Array.isArray(legacy.progress) ? legacy.progress : Object.entries(legacy.progress || {}).map(([routineId, record]) => ({ ...record, routineId: record?.routineId || routineId }));
      progressRows.filter(record => record && ROUTINES[record.routineId]).forEach((record, index) => {
        const startedAt = nonNegativeNumber(record.sessionStartedAt);
        const hasCredibleDate = startedAt > 0 || Boolean(record.weekKey) || nonNegativeNumber(record.updatedAt) > 0;
        if (!hasCredibleDate) {
          archives.push(makeArchiveRecord(record.routineId, record, key, index, now, ''));
          return;
        }
        progress.push({ ...record, profileId: DEFAULT_PROFILE_ID });
      });
      const sessionRows = Array.isArray(legacy.sessions) ? legacy.sessions : Object.values(legacy.sessions || {});
      sessionRows.filter(session => session && typeof session.sessionId === 'string' && ROUTINES[session.routineId]).forEach(session => sessions.push({ ...session, profileId: DEFAULT_PROFILE_ID }));
      const activityRows = Array.isArray(legacy.activity) ? legacy.activity : Object.values(legacy.activity || {});
      activityRows.filter(item => item && typeof item.activityKey === 'string' && ROUTINES[item.routineId]).forEach(item => activity.push({ ...item, profileId: DEFAULT_PROFILE_ID }));
      const profile = Array.isArray(legacy.profiles) ? legacy.profiles.find(item => item?.profileId === DEFAULT_PROFILE_ID) : legacy.profiles?.[DEFAULT_PROFILE_ID];
      if (profile) profiles.push(normalizeProfile(profile));
    });

    const archiveRaw = values.get(LEGACY_PROGRESS_ARCHIVE_KEY);
    if (archiveRaw !== undefined) {
      let legacyArchive;
      try { legacyArchive = JSON.parse(archiveRaw); } catch (_) {
        archives.push({ archiveId: `legacy-raw:${stableHash(`${LEGACY_PROGRESS_ARCHIVE_KEY}:${archiveRaw}`)}`, profileId: DEFAULT_PROFILE_ID, routineId: 'legacy', sourceKey: LEGACY_PROGRESS_ARCHIVE_KEY, recordedWeek: '', archivedAt: now, rawValue: archiveRaw });
      }
      if (legacyArchive && typeof legacyArchive === 'object' && !Array.isArray(legacyArchive)) {
        Object.entries(legacyArchive).forEach(([routineId, bucket]) => {
          if (!ROUTINES[routineId] || !bucket || typeof bucket !== 'object') return;
          const entries = [
            ...(bucket.snapshot ? [{ snapshot: bucket.snapshot, archivedAt: bucket.archivedAt, recordedWeek: bucket.recordedWeek }] : []),
            ...(Array.isArray(bucket.entries) ? bucket.entries : []),
          ];
          entries.forEach((entry, index) => {
            if (entry?.snapshot && typeof entry.snapshot === 'object' && !Array.isArray(entry.snapshot)) {
              archives.push(makeArchiveRecord(routineId, entry.snapshot, LEGACY_PROGRESS_ARCHIVE_KEY, index, entry.archivedAt || bucket.archivedAt || now, entry.recordedWeek || bucket.recordedWeek || ''));
            }
          });
        });
      }
    }
    return { progress, sessions, activity, profiles, archives };
  }

  async function migrateLegacyProgressToDatabase() {
    if (legacyMigrationPromise) return legacyMigrationPromise;
    legacyMigrationPromise = (async () => {
      const values = readLegacyStorage();
      if (!values.size) return { migrated: false, count: 0 };
      const legacy = collectLegacyMigration(values);
      const db = await openDatabase();
      await transaction(db, [PROGRESS_STORE, SESSION_STORE, SESSION_SUMMARY_STORE, SESSION_ANALYSIS_STORE, ACTIVITY_STORE, PROFILE_STORE, ROUTINE_ARCHIVE_STORE, META_STORE], 'readwrite', (tx) => {
        const progressStore = tx.objectStore(PROGRESS_STORE);
        const progressRequest = progressStore.getAll();
        progressRequest.onsuccess = () => {
          const existing = new Map((progressRequest.result || []).map(record => [record.routineId, record]));
          legacy.progress.forEach((record) => {
            const previous = existing.get(record.routineId);
            const candidateTime = nonNegativeNumber(record.stateUpdatedAt) || nonNegativeNumber(record.updatedAt);
            const previousTime = nonNegativeNumber(previous?.stateUpdatedAt) || nonNegativeNumber(previous?.updatedAt);
            const hasComparableSession = record.sessionId && previous?.sessionId && record.sessionId === previous.sessionId;
            const shouldUse = !previous
              || !previous.snapshot
              || (Boolean(record.snapshot) && !Boolean(previous.snapshot))
              || (Boolean(record.snapshot) === Boolean(previous.snapshot)
                && ((hasComparableSession && candidateTime >= previousTime)
                  || (!hasComparableSession && candidateTime > previousTime)));
            if (shouldUse) {
              progressStore.put(record);
              existing.set(record.routineId, record);
            }
          });
        };
        const sessionStore = tx.objectStore(SESSION_STORE);
        const sessionRequest = sessionStore.getAll();
        sessionRequest.onsuccess = () => {
          const existing = new Map((sessionRequest.result || []).map(session => [session.sessionId, session]));
          legacy.sessions.forEach(session => {
            const previous = existing.get(session.sessionId);
            if (!previous || nonNegativeNumber(session.updatedAt) >= nonNegativeNumber(previous.updatedAt)) {
              putSession(tx, {
                ...session,
                historySortAt: -(Number(session.updatedAt) || Number(session.endedAt) || Number(session.startedAt) || 0),
                startedSortAt: -(Number(session.startedAt) || 0),
              });
            }
          });
        };
        const activityStore = tx.objectStore(ACTIVITY_STORE);
        const activityRequest = activityStore.getAll();
        activityRequest.onsuccess = () => {
          const existing = new Map((activityRequest.result || []).map(item => [item.activityKey, item]));
          legacy.activity.forEach(item => {
            const previous = existing.get(item.activityKey);
            if (!previous || nonNegativeNumber(item.updatedAt) >= nonNegativeNumber(previous.updatedAt)) activityStore.put(item);
          });
        };
        const profileStore = tx.objectStore(PROFILE_STORE);
        legacy.profiles.forEach(profile => profileStore.put(profile));
        const archiveStore = tx.objectStore(ROUTINE_ARCHIVE_STORE);
        legacy.archives.forEach(record => archiveStore.put(record));
        tx.objectStore(META_STORE).put({ key: LEGACY_STORAGE_MIGRATION_KEY, value: true, migratedAt: Date.now(), sourceKeys: [...values.keys()] });
      });
      for (const [key, migratedValue] of values) {
        try {
          if (window.localStorage.getItem(key) === migratedValue) window.localStorage.removeItem(key);
        } catch (error) {
          emit('training-storage-error', { error, source: 'legacy-cleanup', key });
        }
      }
      emit('training-progress-migrated', { source: 'indexeddb', snapshots: legacy.progress.length, archives: legacy.archives.length });
      return { migrated: true, count: legacy.progress.length + legacy.archives.length };
    })().finally(() => { legacyMigrationPromise = undefined; });
    return legacyMigrationPromise;
  }

  async function capture(payload) {
    requireInstalledApp();
    await migrateLegacyProgressToDatabase();
    const record = normalizeSnapshot(payload);
    if (record.sessionStartedAt && !record.sessionEndedAt && record.sessionEndReason === 'active' && !sameLocalDay(record.sessionStartedAt)) {
      throw new Error('La sesión quedó guardada al cambiar la fecha. Inicia una sesión nueva para este día.');
    }
    return enqueueWrite(record.routineId, async () => {
      const db = await openDatabase();
      await transaction(db, [PROGRESS_STORE, SESSION_STORE, SESSION_SUMMARY_STORE, SESSION_ANALYSIS_STORE, ACTIVITY_STORE, ROUTINE_ARCHIVE_STORE], 'readwrite', (tx) => {
        const progressStore = tx.objectStore(PROGRESS_STORE);
        const existingRequest = progressStore.get(record.routineId);
        existingRequest.onsuccess = () => {
          const previous = existingRequest.result;
          if (previous?.snapshot && previous.sessionId && record.sessionId && previous.sessionId !== record.sessionId) {
            const archive = makeArchiveRecord(previous.routineId, previous.snapshot, 'indexeddb-session-replaced', 0, previous.updatedAt, previous.weekKey);
            tx.objectStore(ROUTINE_ARCHIVE_STORE).put(archive);
          }
          progressStore.put(record);
        };
        if (record.sessionId) putSession(tx, toSession(record));
        if (record.warmupCompleted && record.doneSeries > 0) tx.objectStore(ACTIVITY_STORE).put(toActivity(record));
      });
      emit('training-progress-updated', { source: 'indexeddb', record });
      return { source: 'indexeddb', record };
    });
  }

  async function archiveAndResetRoutine(payload) {
    requireInstalledApp();
    const routineId = String(payload?.routineId || '');
    if (!ROUTINES[routineId]) throw new Error(`Rutina no reconocida: ${routineId}`);
    await migrateLegacyProgressToDatabase();
    const state = cloneRoutineSnapshot(payload?.state);
    const hasProgress = legacyRoutineHasProgress(state);
    const now = Date.now();
    if (hasProgress) {
      state.__timing = state.__timing && typeof state.__timing === 'object' ? state.__timing : {};
      if (!nonNegativeNumber(state.__timing.sessionStartedAt)) state.__timing.sessionStartedAt = now;
      state.__timing.sessionEndedAt = now;
      state.__timing.sessionEndReason = 'partial';
      state.__timing.interExerciseRest = null;
      Object.values(state.__timing.exercises || {}).forEach((timing) => {
        if (!timing || typeof timing !== 'object') return;
        timing.preparationEndsAt = 0;
        timing.preparationKind = '';
        timing.seriesStartedAt = 0;
        timing.restStartedAt = 0;
        timing.restNotifiedAt = 0;
        timing.restReminderNotifiedAt = 0;
      });
      if (state.__timing.warmup?.phase === 'preparing') state.__timing.warmup.phase = 'paused';
    }
    const record = normalizeSnapshot({ routineId, state });
    const archive = hasProgress
      ? makeArchiveRecord(routineId, state, 'user-reset', 0, now, record.weekKey)
      : null;
    return enqueueWrite(routineId, async () => {
      const db = await openDatabase();
      await transaction(db, [PROGRESS_STORE, SESSION_STORE, SESSION_SUMMARY_STORE, SESSION_ANALYSIS_STORE, ROUTINE_ARCHIVE_STORE], 'readwrite', (tx) => {
        tx.objectStore(PROGRESS_STORE).delete(routineId);
        if (record.sessionId) putSession(tx, toSession(record));
        if (archive) tx.objectStore(ROUTINE_ARCHIVE_STORE).put(archive);
      });
      emit('training-progress-updated', { source: 'indexeddb', routineId, reset: true, archived: Boolean(archive) });
      return { source: 'indexeddb', routineId, archived: Boolean(archive), session: record.sessionId ? toSession(record) : null };
    });
  }

  async function getProfile() {
    requireInstalledApp();
    await migrateLegacyProgressToDatabase();
    const db = await openDatabase();
    const request = await transaction(db, [PROFILE_STORE], 'readonly', (tx) => tx.objectStore(PROFILE_STORE).get(DEFAULT_PROFILE_ID));
    return normalizeProfile(request.result || defaultProfile());
  }

  async function saveProfile(input) {
    requireInstalledApp();
    const profile = normalizeProfile(input);
    return enqueueWrite('__profile__', async () => {
      await migrateLegacyProgressToDatabase();
      const db = await openDatabase();
      await transaction(db, [PROFILE_STORE, META_STORE], 'readwrite', (tx) => {
        tx.objectStore(PROFILE_STORE).put(profile);
        tx.objectStore(META_STORE).put({ key: 'activeProfileId', value: DEFAULT_PROFILE_ID, updatedAt: profile.updatedAt });
      });
      emit('training-profile-updated', { source: 'indexeddb', profile });
      return { source: 'indexeddb', profile };
    });
  }

  async function getHistory(limit = 12) {
    requireInstalledApp();
    await migrateLegacyProgressToDatabase();
    await expireStaleActiveSessions();
    const boundedLimit = Math.max(1, Math.min(50, Number(limit) || 12));
    const db = await openDatabase();
    const sessions = await transaction(db, [SESSION_STORE], 'readonly', (tx) => {
      const recent = [];
      const request = tx.objectStore(SESSION_STORE).index('historySortAt').openCursor(null, 'next');
      request.onsuccess = () => {
        const cursor = request.result;
        if (!cursor) return;
        const session = cursor.value;
        if (session && session.sessionId) recent.push(session);
        if (recent.length < boundedLimit) cursor.continue();
      };
      return recent;
    });
    return sessions.map(({ historySortAt, startedSortAt, ...session }) => session);
  }

  async function getHistoryWindow(startedAt, recentLimit = 50) {
    requireInstalledApp();
    const cutoff = Math.floor(Number(startedAt));
    if (!Number.isFinite(cutoff) || cutoff <= 0) throw new Error('La fecha inicial del historial no es válida');
    const boundedLimit = Math.max(1, Math.min(50, Number(recentLimit) || 50));
    const now = Date.now();
    await migrateLegacyProgressToDatabase();
    await expireStaleActiveSessions();
    const db = await openDatabase();
    const result = await transaction(db, [SESSION_STORE], 'readonly', (tx) => {
      const recent = [];
      const windowRows = [];
      const store = tx.objectStore(SESSION_STORE);
      const historyRequest = store.index('historySortAt').openCursor(null, 'next');
      historyRequest.onsuccess = () => {
        const cursor = historyRequest.result;
        if (!cursor) return;
        if (cursor.value?.sessionId) recent.push(cursor.value);
        if (recent.length < boundedLimit) cursor.continue();
      };
      const windowRequest = store.index('startedSortAt').openCursor(null, 'next');
      windowRequest.onsuccess = () => {
        const cursor = windowRequest.result;
        if (!cursor) return;
        const sessionStartedAt = -Number(cursor.value?.startedSortAt);
        if (Number.isFinite(sessionStartedAt) && sessionStartedAt < cutoff) return;
        if (!Number.isFinite(sessionStartedAt) || sessionStartedAt <= 0 || sessionStartedAt > now) {
          cursor.continue();
          return;
        }
        if (cursor.value?.sessionId) windowRows.push(cursor.value);
        cursor.continue();
      };
      return { recent, windowRows };
    });
    const withoutIndexes = rows => rows.map(({ historySortAt, startedSortAt, ...session }) => session);
    return { recent: withoutIndexes(result.recent), window: withoutIndexes(result.windowRows) };
  }

  async function getRoutineState(routineId) {
    requireInstalledApp();
    if (!ROUTINES[routineId]) throw new Error(`Rutina no reconocida: ${routineId}`);
    await migrateLegacyProgressToDatabase();
    await expireStaleActiveSessions();
    const db = await openDatabase();
    const request = await transaction(db, [PROGRESS_STORE], 'readonly', (tx) => tx.objectStore(PROGRESS_STORE).get(routineId));
    const record = request.result;
    if (!record) return null;
    const startedAt = nonNegativeNumber(record.sessionStartedAt);
    const resumeAnchor = startedAt || nonNegativeNumber(record.updatedAt) || nonNegativeNumber(record.capturedAt);
    const currentWeek = trainingWeekKey();
    const recordedWeek = startedAt ? trainingWeekKey(startedAt) : (record.weekKey || trainingWeekKey(record.updatedAt));
    const activeSession = startedAt > 0 && sameLocalDay(startedAt) && !nonNegativeNumber(record.sessionEndedAt) && record.sessionEndReason !== 'partial';
    if (resumeAnchor > 0 && !sameLocalDay(resumeAnchor)) return null;
    if (recordedWeek !== currentWeek && !activeSession) return null;
    const seriesKeyPattern = /^e([1-9]\d*)s([1-9]\d*)$/;
    const persistedSeriesKeys = Array.isArray(record.completedSeriesKeys) ? record.completedSeriesKeys : [];
    const performanceSeriesKeys = Array.isArray(record.performance) ? record.performance.map((item) => item?.setKey) : [];
    const completedSeriesKeys = [...new Set([...persistedSeriesKeys, ...performanceSeriesKeys]
      .filter((key) => typeof key === 'string' && seriesKeyPattern.test(key)))].slice(0, 100);
    const skippedSource = Array.isArray(record.skippedExerciseIds)
      ? record.skippedExerciseIds
      : [];
    const skippedExercises = Object.fromEntries([...new Set(skippedSource
      .map((value) => String(value))
      .filter((value) => /^[1-9]\d*$/.test(value) && Number(value) <= ROUTINES[routineId].totalExercises))]
      .slice(0, ROUTINES[routineId].totalExercises).map((value) => [value, true]));
    const performance = {};
    (Array.isArray(record.performance) ? record.performance : []).forEach((item) => {
      if (!item || typeof item.setKey !== 'string' || !seriesKeyPattern.test(item.setKey)) return;
      const exerciseId = item.setKey.match(seriesKeyPattern)?.[1];
      const load = item.load === null || item.load === undefined ? '' : String(item.load);
      if (!performance[exerciseId]) performance[exerciseId] = {};
      performance[exerciseId][item.setKey] = {
        reps: item.reps,
        load,
        loadUnit: item.loadUnit === 'lb' ? 'lb' : 'kg',
        title: item.exerciseName || '',
        durationMs: item.durationMs,
        updatedAt: nonNegativeNumber(item.updatedAt),
      };
    });
    const warmupPerformance = Object.fromEntries(normalizeWarmupPerformance(record.warmupPerformance, nonNegativeNumber(record.updatedAt))
      .map((item) => [item.exerciseId, { load: item.load, loadUnit: item.loadUnit, updatedAt: item.updatedAt }]));
    const endedAt = nonNegativeNumber(record.sessionEndedAt);
    const sessionEndReason = record.sessionEndReason === 'partial' ? 'partial' : endedAt ? 'complete' : '';
    const exerciseTiming = {};
    const keysByExercise = new Map();
    completedSeriesKeys.forEach((key) => {
      const exerciseId = key.match(seriesKeyPattern)?.[1];
      if (!exerciseId) return;
      if (!keysByExercise.has(exerciseId)) keysByExercise.set(exerciseId, []);
      keysByExercise.get(exerciseId).push(key);
    });
    keysByExercise.forEach((keys, exerciseId) => {
      exerciseTiming[exerciseId] = {
        startedAt,
        endedAt: endedAt && keys.length > 0 ? endedAt : 0,
        seriesTimes: keys.map((key) => nonNegativeNumber(performance[exerciseId]?.[key]?.durationMs)).filter((value) => value > 0),
        restTimes: [],
      };
    });
    if (!Object.keys(exerciseTiming).length && startedAt && record.warmupCompleted === true) {
      exerciseTiming['1'] = { startedAt, endedAt: 0, seriesTimes: [], restTimes: [] };
    }
    const reconstructed = {
      ...Object.fromEntries(completedSeriesKeys.map((key) => [key, true])),
      __routineWeek: recordedWeek,
      __progressUpdatedAt: nonNegativeNumber(record.stateUpdatedAt) || nonNegativeNumber(record.updatedAt),
      __skippedExercises: skippedExercises,
      __performance: performance,
      __warmupPerformance: warmupPerformance,
      __timing: {
        sessionStartedAt: startedAt,
        sessionEndedAt: endedAt,
        sessionEndReason,
        warmup: { phase: record.warmupCompleted === true ? 'done' : 'idle' },
        exercises: exerciseTiming,
      },
    };
    if (!record.snapshot || typeof record.snapshot !== 'object' || Array.isArray(record.snapshot)) return reconstructed;
    const snapshot = cloneRoutineSnapshot(record.snapshot);
    return {
      ...reconstructed,
      ...snapshot,
      __timing: {
        ...reconstructed.__timing,
        ...(snapshot.__timing && typeof snapshot.__timing === 'object' ? snapshot.__timing : {}),
        exercises: {
          ...reconstructed.__timing.exercises,
          ...(snapshot.__timing?.exercises && typeof snapshot.__timing.exercises === 'object' ? snapshot.__timing.exercises : {}),
        },
      },
    };
  }

  function clearLegacyRoutineData() {
    Object.keys(ROUTINES).forEach((routineId) => window.localStorage.removeItem(`fitlovers-${routineId}-series-v1`));
    LEGACY_FALLBACK_KEYS.forEach(key => window.localStorage.removeItem(key));
    window.localStorage.removeItem(LEGACY_PROGRESS_ARCHIVE_KEY);
  }

  async function exportData() {
    requireInstalledApp();
    await migrateLegacyProgressToDatabase();
    await expireStaleActiveSessions();
    const profile = await getProfile();
    const data = await readDatabase();
    data.sessions = data.sessions.map(({ historySortAt, startedSortAt, ...session }) => session);
    return {
      format: 'gymratik-backup',
      schemaVersion: BACKUP_SCHEMA_VERSION,
      exportedAt: Date.now(),
      profile,
      data,
    };
  }

  function assertUniquePrimaryKeys(records, keyPath, collection) {
    const seen = new Set();
    records.forEach((record) => {
      const key = record?.[keyPath];
      if (typeof key !== 'string' || !key) throw new Error(`El respaldo contiene una clave primaria inválida en ${collection}`);
      if (seen.has(key)) throw new Error(`El respaldo contiene una clave primaria duplicada en ${collection}`);
      seen.add(key);
    });
  }

  function normalizeImport(payload) {
    if (!payload || payload.format !== 'gymratik-backup' || ![3, 4, BACKUP_SCHEMA_VERSION].includes(payload.schemaVersion) || ![3, PROFILE_SCHEMA_VERSION].includes(payload.profile?.schemaVersion)) throw new Error(`El archivo no es un respaldo Gymratik compatible con los esquemas 3, 4 o ${BACKUP_SCHEMA_VERSION}`);
    const data = payload.data && typeof payload.data === 'object' ? payload.data : {};
    const arrays = ['progress', 'sessions', 'activity'];
    arrays.forEach((name) => { if (!Array.isArray(data[name]) || data[name].length > 10000) throw new Error(`El respaldo tiene una colección inválida: ${name}`); });
    const progress = data.progress.filter((record) => record && ROUTINES[record.routineId]).map((record) => ({
      ...record,
      ...(record.snapshot === undefined ? {} : { snapshot: cloneRoutineSnapshot(record.snapshot) }),
      profileId: DEFAULT_PROFILE_ID,
    }));
    const sessions = data.sessions.filter((session) => session && typeof session.sessionId === 'string' && ROUTINES[session.routineId]).map((session) => {
      const performance = session.performance === undefined ? [] : session.performance;
      if (!Array.isArray(performance) || performance.length > 100) throw new Error('El respaldo contiene un registro de series inválido');
      const warmupPerformance = session.warmupPerformance === undefined ? [] : session.warmupPerformance;
      if (!Array.isArray(warmupPerformance)) throw new Error('El respaldo contiene un historial de aproximación inválido');
      const cleanPerformance = performance.filter(record => record && typeof record === 'object').map(record => {
        const reps = Number(record.reps);
        const load = record.load === null || record.load === '' || record.load === undefined ? null : Number(record.load);
        const durationMs = record.durationMs === null || record.durationMs === undefined ? null : Number(record.durationMs);
        if (!Number.isInteger(reps) || reps < 1 || reps > 100 || (load !== null && (!Number.isFinite(load) || load < 0 || load > 2000)) || (durationMs !== null && (!Number.isFinite(durationMs) || durationMs < 0 || durationMs > 24 * 60 * 60 * 1000))) throw new Error('El respaldo contiene repeticiones, carga o duración fuera de rango');
        const loadUnit = record.loadUnit === 'lb' ? 'lb' : 'kg';
        return { exerciseId: String(record.exerciseId || '').slice(0, 80), exerciseName: String(record.exerciseName || '').slice(0, 100), setKey: String(record.setKey || '').slice(0, 16), setNumber: Math.max(0, Math.min(100, Math.round(Number(record.setNumber) || 0))), reps, load, loadUnit, loadKg: load === null ? null : loadUnit === 'lb' ? load * 0.45359237 : load, ...(durationMs === null ? {} : { durationMs: Math.round(durationMs) }), updatedAt: Number(record.updatedAt) || Number(session.updatedAt) || Date.now() };
      });
      const normalizedSession = { ...session };
      delete normalizedSession.historySortAt;
      delete normalizedSession.startedSortAt;
      const historySortAt = -(Number(session.updatedAt) || Number(session.endedAt) || Number(session.startedAt) || 0);
      const startedSortAt = -(Number(session.startedAt) || 0);
      return { ...normalizedSession, historySortAt, startedSortAt, performance: cleanPerformance, warmupPerformance: normalizeWarmupPerformance(warmupPerformance, Number(session.updatedAt) || Date.now(), true), profileId: DEFAULT_PROFILE_ID };
    });
    const activity = data.activity.filter((item) => item && typeof item.activityKey === 'string' && ROUTINES[item.routineId]).map((item) => ({ ...item, profileId: DEFAULT_PROFILE_ID }));
    const archives = Array.isArray(data.archives)
      ? data.archives.filter(record => record && (ROUTINES[record.routineId] || record.routineId === 'legacy') && record.archiveId).map(record => ({
        ...record,
        ...(record.snapshot === undefined ? {} : { snapshot: cloneRoutineSnapshot(record.snapshot) }),
        profileId: DEFAULT_PROFILE_ID,
      }))
      : [];
    if (archives.length > 10000) throw new Error('El respaldo contiene demasiados snapshots archivados');
    assertUniquePrimaryKeys(progress, 'routineId', 'progress');
    assertUniquePrimaryKeys(sessions, 'sessionId', 'sessions');
    assertUniquePrimaryKeys(activity, 'activityKey', 'activity');
    assertUniquePrimaryKeys(archives, 'archiveId', 'archives');
    return { profile: normalizeProfile(payload.profile), data: { progress, sessions, activity, archives } };
  }

  function previewImport(payload) {
    const imported = normalizeImport(payload);
    return {
      schemaVersion: payload.schemaVersion,
      counts: {
        routines: imported.data.progress.length,
        sessions: imported.data.sessions.length,
        performanceRecords: imported.data.sessions.reduce((total, session) => total + session.performance.length, 0),
        activity: imported.data.activity.length,
        archives: imported.data.archives.length,
      },
    };
  }

  async function importData(payload) {
    requireInstalledApp();
    const imported = normalizeImport(payload);
    await migrateLegacyProgressToDatabase();
    await Promise.all([...writeQueues.values()].map((queue) => queue.catch(() => {})));
    const db = await openDatabase();
    await transaction(db, [PROGRESS_STORE, SESSION_STORE, SESSION_SUMMARY_STORE, SESSION_ANALYSIS_STORE, ACTIVITY_STORE, PROFILE_STORE, ROUTINE_ARCHIVE_STORE, META_STORE], 'readwrite', (tx) => {
      tx.objectStore(PROGRESS_STORE).clear();
      tx.objectStore(SESSION_STORE).clear();
      tx.objectStore(SESSION_SUMMARY_STORE).clear();
      tx.objectStore(SESSION_ANALYSIS_STORE).clear();
      tx.objectStore(ACTIVITY_STORE).clear();
      tx.objectStore(ROUTINE_ARCHIVE_STORE).clear();
      imported.data.progress.forEach((record) => tx.objectStore(PROGRESS_STORE).put(record));
      imported.data.sessions.forEach((session) => putSession(tx, session));
      imported.data.activity.forEach((item) => tx.objectStore(ACTIVITY_STORE).put(item));
      imported.data.archives.forEach((record) => tx.objectStore(ROUTINE_ARCHIVE_STORE).put(record));
      tx.objectStore(PROFILE_STORE).put(imported.profile);
      tx.objectStore(META_STORE).put({ key: 'activeProfileId', value: DEFAULT_PROFILE_ID, updatedAt: Date.now() });
    });
    clearLegacyRoutineData();
    emit('training-progress-updated', { source: 'indexeddb', imported: true });
    emit('training-profile-updated', { source: 'indexeddb', profile: imported.profile });
    return { source: 'indexeddb', imported: true, profile: imported.profile, counts: { progress: imported.data.progress.length, sessions: imported.data.sessions.length, activity: imported.data.activity.length, archives: imported.data.archives.length } };
  }

  async function clearAll() {
    requireInstalledApp();
    await migrateLegacyProgressToDatabase();
    await Promise.all([...writeQueues.values()].map((queue) => queue.catch(() => {})));
    const db = await openDatabase();
    await transaction(db, [PROGRESS_STORE, SESSION_STORE, SESSION_SUMMARY_STORE, SESSION_ANALYSIS_STORE, ACTIVITY_STORE, ROUTINE_ARCHIVE_STORE], 'readwrite', (tx) => {
      tx.objectStore(PROGRESS_STORE).clear();
      tx.objectStore(SESSION_STORE).clear();
      tx.objectStore(SESSION_SUMMARY_STORE).clear();
      tx.objectStore(SESSION_ANALYSIS_STORE).clear();
      tx.objectStore(ACTIVITY_STORE).clear();
      tx.objectStore(ROUTINE_ARCHIVE_STORE).clear();
    });
    clearLegacyRoutineData();
    emit('training-progress-updated', { source: 'indexeddb', cleared: true });
    return { source: 'indexeddb', cleared: true };
  }

  function deleteByRoutine(tx, storeName, routineId) {
    const store = tx.objectStore(storeName);
    const request = store.index('routineId').openCursor(window.IDBKeyRange.only(routineId));
    request.onsuccess = () => {
      const cursor = request.result;
      if (!cursor) return;
      cursor.delete();
      cursor.continue();
    };
  }

  async function clearRoutine(routineId) {
    requireInstalledApp();
    if (!ROUTINES[routineId]) throw new Error(`Rutina no reconocida: ${routineId}`);
    if (!window.confirm(`¿Borrar los registros y el snapshot archivado de ${ROUTINES[routineId].label}?`)) return { routineId, cleared: false, cancelled: true };
    await migrateLegacyProgressToDatabase();
    await (writeQueues.get(routineId) || Promise.resolve()).catch(() => {});
    const db = await openDatabase();
    await transaction(db, [PROGRESS_STORE, SESSION_STORE, SESSION_SUMMARY_STORE, SESSION_ANALYSIS_STORE, ACTIVITY_STORE, ROUTINE_ARCHIVE_STORE], 'readwrite', (tx) => {
      tx.objectStore(PROGRESS_STORE).delete(routineId);
      deleteByRoutine(tx, SESSION_STORE, routineId);
      deleteByRoutine(tx, SESSION_SUMMARY_STORE, routineId);
      deleteByRoutine(tx, SESSION_ANALYSIS_STORE, routineId);
      deleteByRoutine(tx, ACTIVITY_STORE, routineId);
      deleteByRoutine(tx, ROUTINE_ARCHIVE_STORE, routineId);
    });
    window.localStorage.removeItem(`fitlovers-${routineId}-series-v1`);
    window.localStorage.removeItem(LEGACY_PROGRESS_ARCHIVE_KEY);
    LEGACY_FALLBACK_KEYS.forEach(key => window.localStorage.removeItem(key));
    emit('training-progress-updated', { routineId, cleared: true });
    return { routineId, cleared: true };
  }

  async function readDatabase({ includeArchives = true } = {}) {
    const storeNames = [PROGRESS_STORE, SESSION_STORE, ACTIVITY_STORE];
    if (includeArchives) storeNames.push(ROUTINE_ARCHIVE_STORE);
    const db = await openDatabase();
    const requests = await transaction(db, storeNames, 'readonly', (tx) => Object.fromEntries(
      storeNames.map((storeName) => [storeName, tx.objectStore(storeName).getAll()]),
    ));
    return {
      progress: requests[PROGRESS_STORE].result || [],
      sessions: requests[SESSION_STORE].result || [],
      activity: requests[ACTIVITY_STORE].result || [],
      archives: includeArchives ? requests[ROUTINE_ARCHIVE_STORE].result || [] : [],
    };
  }

  async function readDashboardDatabase() {
    const db = await openDatabase();
    const requests = await transaction(db, [PROGRESS_STORE, SESSION_SUMMARY_STORE, ACTIVITY_STORE], 'readonly', (tx) => ({
      progress: tx.objectStore(PROGRESS_STORE).getAll(),
      sessions: tx.objectStore(SESSION_SUMMARY_STORE).getAll(),
      activity: tx.objectStore(ACTIVITY_STORE).getAll(),
    }));
    return {
      progress: requests.progress.result || [],
      sessions: requests.sessions.result || [],
      activity: requests.activity.result || [],
      archives: [],
    };
  }

  async function readHomeDatabase(historySince) {
    const cutoff = Math.max(0, Number(historySince) || 0);
    const db = await openDatabase();
    const result = await transaction(db, [PROGRESS_STORE, SESSION_SUMMARY_STORE, SESSION_ANALYSIS_STORE, ACTIVITY_STORE, SESSION_STORE], 'readonly', (tx) => {
      const analysisSessions = [];
      const recentSessions = [];
      const recentDetails = [];
      const sessionStore = tx.objectStore(SESSION_STORE);
      const summaryStore = tx.objectStore(SESSION_SUMMARY_STORE);
      const historyRequest = summaryStore.index('historySortAt').openCursor(null, 'next');
      historyRequest.onsuccess = () => {
        const cursor = historyRequest.result;
        if (!cursor) return;
        if (cursor.value?.sessionId) recentSessions.push(cursor.value);
        if (recentSessions.length < 100) cursor.continue();
      };
      const detailRequest = sessionStore.index('historySortAt').openCursor(null, 'next');
      detailRequest.onsuccess = () => {
        const cursor = detailRequest.result;
        if (!cursor) return;
        if (cursor.value?.sessionId) recentDetails.push(cursor.value);
        if (recentDetails.length < 8) cursor.continue();
      };
      const analysisRequest = tx.objectStore(SESSION_ANALYSIS_STORE).index('startedSortAt').openCursor(null, 'next');
      analysisRequest.onsuccess = () => {
        const cursor = analysisRequest.result;
        if (!cursor) return;
        const startedAt = -Number(cursor.value?.startedSortAt);
        if (cutoff && Number.isFinite(startedAt) && startedAt < cutoff) return;
        if (cursor.value?.sessionId) analysisSessions.push(cursor.value);
        cursor.continue();
      };
      return {
        progress: tx.objectStore(PROGRESS_STORE).getAll(),
        sessions: tx.objectStore(SESSION_SUMMARY_STORE).getAll(),
        activity: tx.objectStore(ACTIVITY_STORE).getAll(),
        recentSessions,
        recentDetails,
        analysisSessions,
      };
    });
    return {
      dashboardData: {
        progress: result.progress.result || [],
        sessions: result.sessions.result || [],
        activity: result.activity.result || [],
        archives: [],
      },
      history: result.recentSessions.map(({ historySortAt, startedSortAt, ...session }, index) => {
        const detail = index < 8 ? result.recentDetails[index] : null;
        return detail ? { ...session, performance: detail.performance, warmupPerformance: detail.warmupPerformance } : session;
      }),
      analysisHistory: result.analysisSessions.map(({ historySortAt, startedSortAt, ...session }) => session),
    };
  }

  async function expireStaleActiveSessions() {
    const today = timeKeys().dayKey;
    const db = await openDatabase();
    const progressRequest = await transaction(db, [PROGRESS_STORE], 'readonly', (tx) =>
      tx.objectStore(PROGRESS_STORE).getAll());
    const candidates = (progressRequest.result || []).filter((record) => {
      const startedAt = nonNegativeNumber(record.sessionStartedAt);
      const active = startedAt > 0
        && !nonNegativeNumber(record.sessionEndedAt)
        && record.sessionEndReason !== 'partial'
        && record.sessionEndReason !== 'expired';
      return active && timeKeys(startedAt).dayKey !== today;
    });
    if (!candidates.length) return;

    const now = Date.now();
    await transaction(db, [PROGRESS_STORE, SESSION_STORE, SESSION_SUMMARY_STORE, SESSION_ANALYSIS_STORE], 'readwrite', (tx) => {
      const progressStore = tx.objectStore(PROGRESS_STORE);
      const sessionStore = tx.objectStore(SESSION_STORE);
      const summaryStore = tx.objectStore(SESSION_SUMMARY_STORE);
      const analysisStore = tx.objectStore(SESSION_ANALYSIS_STORE);
      candidates.forEach((candidate) => {
        const request = progressStore.get(candidate.routineId);
        request.onsuccess = () => {
          const record = request.result;
          const sameSession = record && record.sessionId === candidate.sessionId;
          const startedAt = nonNegativeNumber(record?.sessionStartedAt);
          const active = startedAt > 0
            && !nonNegativeNumber(record.sessionEndedAt)
            && record.sessionEndReason !== 'partial'
            && record.sessionEndReason !== 'expired';
          if (sameSession && active && timeKeys(startedAt).dayKey !== today) {
            record.sessionEndReason = 'expired';
            record.sessionExpiredAt = now;
            record.updatedAt = now;
            if (record.snapshot && typeof record.snapshot === 'object') {
              record.snapshot.__timing = record.snapshot.__timing && typeof record.snapshot.__timing === 'object' ? record.snapshot.__timing : {};
              record.snapshot.__timing.sessionEndReason = 'expired';
              record.snapshot.__timing.sessionExpiredAt = now;
            }
            progressStore.put(record);
            if (record.sessionId) putSession(tx, toSession(record));
            return;
          }
          if (!candidate.sessionId) return;
          const sessionRequest = sessionStore.get(candidate.sessionId);
          sessionRequest.onsuccess = () => {
            const session = sessionRequest.result;
            if (!session || session.status !== 'active' || timeKeys(nonNegativeNumber(session.startedAt)).dayKey === today) return;
            session.status = 'expired';
            session.completionKind = 'expired';
            session.expiredAt = now;
            session.updatedAt = now;
            session.historySortAt = -now;
            session.startedSortAt = -(Number(session.startedAt) || 0);
            sessionStore.put(session);
            summaryStore.put(toDashboardSession(session));
            analysisStore.put(toSessionAnalysis(session));
          };
        };
      });
    });
  }

  async function backfillActivity(data) {
    const known = new Set(data.activity.map((item) => item.activityKey));
    const missing = data.progress
      .filter((record) => record.warmupCompleted === true && nonNegativeNumber(record.doneSeries) > 0)
      .map(toActivity)
      .filter((item) => !known.has(item.activityKey));
    if (!missing.length) return data;
    try {
      const db = await openDatabase();
      await transaction(db, [ACTIVITY_STORE], 'readwrite', (tx) => {
        missing.forEach((item) => tx.objectStore(ACTIVITY_STORE).put(item));
      });
    } catch (error) {
      emit('training-storage-error', { error, source: 'activity-backfill' });
      throw error;
    }
    data.activity.push(...missing);
    return data;
  }

  function dashboardFrom(data) {
    const currentWeek = trainingWeekKey();
    const currentWeekProgress = data.progress.filter((record) => {
      // Prefer the original session date: older app versions could recapture
      // a historical snapshot and incorrectly rewrite weekKey as current.
      const sessionStartedAt = Number(record.sessionStartedAt) || 0;
      const recordedWeek = sessionStartedAt > 0
        ? trainingWeekKey(sessionStartedAt)
        : (record.weekKey || trainingWeekKey(record.updatedAt));
      const activeToday = sessionStartedAt > 0
        && sameLocalDay(sessionStartedAt)
        && !nonNegativeNumber(record.sessionEndedAt)
        && record.sessionEndReason !== 'partial';
      return recordedWeek === currentWeek && (!sessionStartedAt || sameLocalDay(sessionStartedAt)) || activeToday;
    });
    const progressByRoutine = new Map(currentWeekProgress.map((record) => [record.routineId, record]));
    const sessionsById = new Map(data.sessions.map((session) => [session.sessionId, session]));
    const progressBySessionId = new Map(data.progress.filter((record) => record.sessionId).map((record) => [record.sessionId, record]));
    const sessions = data.sessions.filter((session) => session.status === 'completed' && session.completionKind !== 'partial');
    const completedSeries = sessions.reduce((sum, session) => sum + nonNegativeNumber(session.completedSeries), 0);
    const activeSeries = currentWeekProgress.reduce((sum, record) => sum + (!record.sessionEndedAt || record.sessionEndReason === 'partial' ? nonNegativeNumber(record.doneSeries) : 0), 0);
    const currentSeries = currentWeekProgress.reduce((sum, record) => sum + nonNegativeNumber(record.doneSeries), 0);
    const plannedSeries = Object.values(ROUTINES).reduce((sum, routine) => sum + routine.totalSeries, 0);
    const now = Date.now();
    const nowKeys = timeKeys(now);
    const activity = (data.activity || []).map((record) => {
      const session = record.sessionId ? sessionsById.get(record.sessionId) : null;
      const progress = record.sessionId ? progressBySessionId.get(record.sessionId) : null;
      if ((!session || session.routineId !== record.routineId) && (!progress || progress.routineId !== record.routineId)) return toActivity(record);
      // Older activity rows can lack timestamps or carry a recapture day. Only
      // inherit dates from the exact linked session, never from routine alone.
      return toActivity({
        ...record,
        startedAt: record.startedAt || record.sessionStartedAt || session?.startedAt || progress?.sessionStartedAt,
        endedAt: record.endedAt || record.sessionEndedAt || session?.endedAt || progress?.sessionEndedAt,
        completedSeries: record.completedSeries ?? record.doneSeries ?? session?.completedSeries ?? progress?.doneSeries,
      });
    })
      .filter((item) => item.warmupCompleted === true && nonNegativeNumber(item.completedSeries) > 0);
    const activityTime = (item) => Number(item?.endedAt || item?.startedAt || item?.capturedAt || item?.updatedAt) || 0;
    const latestActivity = activity.reduce((latest, item) => activityTime(item) > activityTime(latest) ? item : latest, null);
    const lastActivity = activityTime(latestActivity);
    const relation = temporalRelation(lastActivity, now);
    const todayBySession = new Map();
    activity.filter((item) => item.dayKey === nowKeys.dayKey).forEach((item) => {
      const key = `${item.routineId}:${item.sessionId || item.activityKey}`;
      const current = todayBySession.get(key);
      const completedSeriesForDay = nonNegativeNumber(item.completedSeries);
      if (!current || completedSeriesForDay > current) todayBySession.set(key, completedSeriesForDay);
    });
    return {
      plannedSeries,
      recordedSeries: completedSeries + activeSeries,
      currentSeries,
      todaySeries: [...todayBySession.values()].reduce((sum, value) => sum + value, 0),
      activityDays: new Set(activity.map((item) => item.dayKey).filter(Boolean)).size,
      currentPlanPercent: plannedSeries ? Math.min(100, Math.round((currentSeries / plannedSeries) * 100)) : 0,
      sessionsStarted: new Set(data.sessions.map((session) => session.sessionId)).size,
      sessionsCompleted: sessions.length,
      lastActivity,
      temporal: {
        relation,
        sameMinute: relation === 'same-minute',
        sameHour: relation === 'same-minute' || relation === 'same-hour',
        sameDay: relation === 'same-minute' || relation === 'same-hour' || relation === 'same-day',
        otherDay: relation === 'other-day',
        dayKey: nowKeys.dayKey,
      },
      routines: Object.entries(ROUTINES).map(([routineId, routine]) => {
        const record = progressByRoutine.get(routineId);
        return {
          routineId,
          label: routine.label,
          totalExercises: routine.totalExercises,
          totalSeries: routine.totalSeries,
          doneSeries: nonNegativeNumber(record?.doneSeries),
          completedExercises: nonNegativeNumber(record?.completedExercises),
          updatedAt: nonNegativeNumber(record?.updatedAt),
          sessionStartedAt: nonNegativeNumber(record?.sessionStartedAt),
          sessionEndedAt: nonNegativeNumber(record?.sessionEndedAt),
          percent: record ? Math.min(100, Math.round((nonNegativeNumber(record.doneSeries) / routine.totalSeries) * 100)) : 0,
        };
      }),
    };
  }

  async function getDashboard() {
    requireInstalledApp();
    await migrateLegacyProgressToDatabase();
    await expireStaleActiveSessions();
    const data = await backfillActivity(await readDashboardDatabase());
    return dashboardFrom(data);
  }

  async function getHomeSnapshot(historySince = Date.now() - 56 * 24 * 60 * 60 * 1000) {
    requireInstalledApp();
    await migrateLegacyProgressToDatabase();
    await expireStaleActiveSessions();
    const snapshot = await readHomeDatabase(historySince);
    const dashboardData = await backfillActivity(snapshot.dashboardData);
    return {
      dashboard: dashboardFrom(dashboardData),
      history: snapshot.history,
      analysisHistory: snapshot.analysisHistory,
    };
  }

  async function requestPersistence() {
    requireInstalledApp();
    if (!navigator.storage?.persist) return false;
    try {
      return await navigator.storage.persist();
    } catch (_) {
      return false;
    }
  }

  async function storageStatus() {
    const persistent = navigator.storage?.persisted ? await navigator.storage.persisted().catch(() => false) : false;
    return { indexedDB: 'indexedDB' in window, persistenceSupported: typeof navigator.storage?.persist === 'function', persistent };
  }

  async function checkStorage() {
    requireInstalledApp();
    const probeKey = `health-check-${Date.now()}-${Math.random().toString(36).slice(2)}`;
    const probe = { key: probeKey, checkedAt: Date.now() };
    const db = await openDatabase();
    const probeRequest = await transaction(db, [META_STORE], 'readwrite', tx => {
      const store = tx.objectStore(META_STORE);
      store.put(probe);
      const verification = store.get(probeKey);
      store.delete(probeKey);
      return verification;
    });
    if (probeRequest?.result?.key !== probeKey) throw new Error('La lectura de verificación de IndexedDB falló');
    return { indexedDB: true };
  }

  window.TrainingProgressStore = Object.freeze({ capture, archiveAndResetRoutine, clearAll, clearRoutine, getDashboard, getHomeSnapshot, getProfile, saveProfile, getHistory, getHistoryWindow, getRoutineState, exportData, previewImport, importData, requestPersistence, storageStatus, checkStorage, classifyTemporalRelation: temporalRelation });
})();
