import unittest
from pathlib import Path


ROOT = Path(__file__).parents[1]
STORE = ROOT / "progress-store.js"


class ProgressStoreContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = STORE.read_text(encoding="utf-8")

    def test_progress_store_exists_and_uses_indexeddb(self):
        self.assertIn("indexedDB.open", self.source)
        self.assertIn("routineProgress", self.source)
        self.assertIn("sessions", self.source)
        self.assertIn("ACTIVITY_STORE", self.source)
        self.assertIn("DB_VERSION = 3", self.source)
        self.assertIn("PROFILE_SCHEMA_VERSION = 3", self.source)
        self.assertIn("payload.schemaVersion !== 3", self.source)
        self.assertIn("previousDatabaseVersion < DB_VERSION", self.source)
        self.assertIn("PROFILE_STORE", self.source)
        self.assertIn("META_STORE", self.source)

    def test_progress_store_uses_v3_without_deleting_preexisting_data(self):
        self.assertIn("entrenamiento-progress-fallback-v3", self.source)
        self.assertNotIn("deleteObjectStore", self.source)
        self.assertIn("preservedExistingStores: true", self.source)
        self.assertIn("reconcileLocalRoutineProgress", self.source)
        self.assertIn("LEGACY_PROGRESS_ARCHIVE_KEY", self.source)
        self.assertNotIn("migrateLegacyProgress", self.source)
        self.assertNotIn("UNSUPPORTED_DATABASE_VERSION", self.source)

    def test_progress_store_exposes_dashboard_and_persistence_request(self):
        self.assertIn("getDashboard", self.source)
        self.assertIn("getRoutineState", self.source)
        self.assertIn("requestPersistence", self.source)
        self.assertIn("training-progress-updated", self.source)
        self.assertIn("same-minute", self.source)
        self.assertIn("same-hour", self.source)
        self.assertIn("other-day", self.source)

    def test_all_canonical_routines_restore_the_central_state_before_saving_the_local_copy(self):
        canonical = ROOT / "data" / "rutinas_autocontenidas" / "canonicas"
        for routine in sorted(canonical.glob("Rutina_Dia_*_V1.html")):
            source = routine.read_text(encoding="utf-8")
            with self.subTest(routine=routine.name):
                self.assertIn("storedRoutineStatePromise.then(persistedRoutineState =>", source)
                self.assertIn("getRoutineState(routineId)", source)
                self.assertNotIn("await storedRoutineStatePromise", source)
                self.assertIn("__progressUpdatedAt", source)
                self.assertEqual(source.count("const storedRoutineStatePromise ="), 1)
                self.assertEqual(source.count("if (routineHydrationComplete) state.__progressUpdatedAt = Date.now();"), 1)
                self.assertIn("if (resetPreviousWeekProgress()) save();", source)

    def test_progress_store_serializes_writes_and_merges_fallback(self):
        self.assertIn("writeQueues", self.source)
        self.assertIn("enqueueWrite", self.source)
        self.assertIn("Object.values(fallback.progress)", self.source)

    def test_progress_store_exposes_profile_history_and_backup_contract(self):
        for marker in ("getProfile", "saveProfile", "getHistory", "exportData", "importData", "gymratik-backup"):
            with self.subTest(marker=marker):
                self.assertIn(marker, self.source)

    def test_profile_and_progress_api_requires_installed_app(self):
        self.assertIn("function requireInstalledApp()", self.source)
        self.assertGreaterEqual(self.source.count("requireInstalledApp();"), 10)


if __name__ == "__main__":
    unittest.main()
