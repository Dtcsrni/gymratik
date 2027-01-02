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
        self.assertIn("DB_VERSION = 8", self.source)
        self.assertIn("const SESSION_SUMMARY_STORE = 'sessionDashboardSummary'", self.source)
        self.assertIn("const SESSION_ANALYSIS_STORE = 'sessionAnalysisSummary'", self.source)
        self.assertIn("PROFILE_SCHEMA_VERSION = 4", self.source)
        self.assertIn("[3, 4, BACKUP_SCHEMA_VERSION].includes(payload.schemaVersion)", self.source)
        self.assertIn("previousDatabaseVersion < DB_VERSION", self.source)
        self.assertIn("PROFILE_STORE", self.source)
        self.assertIn("META_STORE", self.source)

    def test_operational_guides_match_the_current_database_schema(self):
        import re

        match = re.search(r"DB_VERSION = (\d+)", self.source)
        self.assertIsNotNone(match)
        for relative in ("README.md", "docs/08-operations/PWA_ANDROID.md"):
            with self.subTest(document=relative):
                text = (ROOT / relative).read_text(encoding="utf-8")
                self.assertIn(f"`entrenamiento-progress` v{match.group(1)}", text)
                self.assertIn("sessionDashboardSummary", text)

    def test_progress_store_migrates_legacy_progress_to_indexeddb_without_deleting_preexisting_data(self):
        self.assertIn("entrenamiento-progress-fallback-v3", self.source)
        self.assertNotIn("deleteObjectStore", self.source)
        self.assertIn("preservedExistingStores: true", self.source)
        self.assertIn("LEGACY_PROGRESS_ARCHIVE_KEY", self.source)
        self.assertIn("migrateLegacyProgressToDatabase", self.source)
        self.assertIn("ROUTINE_ARCHIVE_STORE", self.source)
        self.assertNotIn("UNSUPPORTED_DATABASE_VERSION", self.source)

    def test_progress_store_exposes_dashboard_and_persistence_request(self):
        self.assertIn("getDashboard", self.source)
        self.assertIn("getHistoryWindow", self.source)
        self.assertIn("getRoutineState", self.source)
        self.assertIn("requestPersistence", self.source)
        self.assertIn("training-progress-updated", self.source)
        self.assertIn("same-minute", self.source)
        self.assertIn("same-hour", self.source)
        self.assertIn("other-day", self.source)

    def test_all_canonical_routines_restore_the_full_database_snapshot_before_enabling_controls(self):
        canonical = ROOT / "data" / "rutinas_autocontenidas" / "canonicas"
        for routine in sorted(canonical.glob("Rutina_Dia_*_V1.html")):
            source = routine.read_text(encoding="utf-8")
            with self.subTest(routine=routine.name):
                self.assertIn("refreshHydratedRoutine();", source)
                self.assertIn("getRoutineState(routineId)", source)
                self.assertNotIn("localStorage.getItem(storageKey)", source)
                self.assertNotIn("localStorage.setItem(storageKey", source)
                self.assertIn("__progressUpdatedAt", source)
                self.assertEqual(source.count("const storedRoutineState = () =>"), 1)
                self.assertIn("routineStorageFailure", source)
                self.assertIn("Cierra esa pestaña y pulsa Reintentar recuperación", source)

    def test_progress_store_serializes_database_writes_and_has_no_operational_localstorage_fallback(self):
        self.assertIn("writeQueues", self.source)
        self.assertIn("enqueueWrite", self.source)
        self.assertIn("tx.objectStore(PROGRESS_STORE).put(record)", self.source)
        self.assertNotIn("function writeFallback(", self.source)
        self.assertNotIn("function fallbackData(", self.source)

    def test_progress_store_exposes_profile_history_and_backup_contract(self):
        for marker in ("getProfile", "saveProfile", "getHistory", "exportData", "importData", "gymratik-backup"):
            with self.subTest(marker=marker):
                self.assertIn(marker, self.source)

    def test_profile_and_progress_api_requires_installed_app(self):
        self.assertIn("function requireInstalledApp()", self.source)
        self.assertGreaterEqual(self.source.count("requireInstalledApp();"), 10)


if __name__ == "__main__":
    unittest.main()
