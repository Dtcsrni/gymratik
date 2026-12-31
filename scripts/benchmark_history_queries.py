"""Compara consultas locales de historial y dashboard entre dos runtimes.

Uso: python scripts/benchmark_history_queries.py --base-ref <sha>
Requiere Playwright para Python y Microsoft Edge disponible en el host.
"""

from __future__ import annotations

import argparse
import json
import statistics
import subprocess
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from e2e_routine_activity_check import create_isolated_server  # noqa: E402


def source_at(reference: str) -> str:
    result = subprocess.run(
        ["git", "show", f"{reference}:progress-store.js"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return result.stdout


def prepare_runtime(browser, base_url: str, source: str, args: argparse.Namespace):
    context = browser.new_context(service_workers="block")
    try:
        page = context.new_page()
        page.route(
            "**/__history_benchmark__",
            lambda route: route.fulfill(status=200, content_type="text/html", body="<!doctype html><title>History benchmark</title>"),
        )
        page.goto(f"{base_url}/__history_benchmark__", wait_until="domcontentloaded")
        page.evaluate("() => { window.GymratikInstallGate = { isInstalled: () => true }; }")
        page.add_script_tag(content=source)
        page.evaluate(
            """async ({ sessionCount, activityCount, archiveCount, archivePayloadBytes, sessionPayloadBytes }) => {
              await window.TrainingProgressStore.getHistory(1);
              const db = await new Promise((resolve, reject) => {
                const request = indexedDB.open('entrenamiento-progress');
                request.onsuccess = () => resolve(request.result);
                request.onerror = () => reject(request.error);
              });
              const storeNames = ['sessions', 'activity', 'routineArchive'];
              if (db.objectStoreNames.contains('sessionDashboardSummary')) storeNames.push('sessionDashboardSummary');
              if (db.objectStoreNames.contains('sessionAnalysisSummary')) storeNames.push('sessionAnalysisSummary');
              const tx = db.transaction(storeNames, 'readwrite');
              const sessions = tx.objectStore('sessions');
              const dashboardSummaries = db.objectStoreNames.contains('sessionDashboardSummary')
                ? tx.objectStore('sessionDashboardSummary') : null;
              const analysisSummaries = db.objectStoreNames.contains('sessionAnalysisSummary')
                ? tx.objectStore('sessionAnalysisSummary') : null;
              const activity = tx.objectStore('activity');
              const archives = tx.objectStore('routineArchive');
              const now = Date.now();
              for (let index = 0; index < sessionCount; index += 1) {
                const timestamp = now - (sessionCount - index) * 1000;
                const session = {
                  sessionId: `bench:${index}`, routineId: `day${index % 4 + 1}`,
                  startedAt: timestamp - 3600000, endedAt: timestamp, updatedAt: timestamp,
                  historySortAt: -timestamp, startedSortAt: -(timestamp - 3600000), status: 'completed', completedSeries: 10,
                  totalSeries: 23,
                  performance: sessionPayloadBytes ? [{ exerciseId: '1', benchmarkPayload: 'x'.repeat(sessionPayloadBytes) }] : [],
                  warmupPerformance: []
                };
                sessions.put(session);
                if (dashboardSummaries) dashboardSummaries.put({
                  sessionId: session.sessionId, routineId: session.routineId,
                  startedAt: session.startedAt, endedAt: session.endedAt,
                  updatedAt: session.updatedAt, historySortAt: session.historySortAt,
                  status: session.status, completionKind: session.completionKind,
                  completedSeries: session.completedSeries, totalSeries: session.totalSeries,
                  warmupCompleted: false
                });
                if (analysisSummaries) analysisSummaries.put({
                  sessionId: session.sessionId, routineId: session.routineId,
                  startedAt: session.startedAt, startedSortAt: session.startedSortAt,
                  endedAt: session.endedAt, status: session.status,
                  completionKind: session.completionKind,
                  completedSeries: session.completedSeries, totalSeries: session.totalSeries,
                  warmupCompleted: false, analysisExerciseIds: Array(10).fill('1'),
                  analysisSetCount: 10, analysisReliable: true
                });
              }
              for (let index = 0; index < activityCount; index += 1) {
                const timestamp = now - index * 1000;
                activity.put({
                  activityKey: `bench:${index}`, routineId: `day${index % 4 + 1}`,
                  sessionId: `bench:${index}`, dayKey: '2026-12-30', updatedAt: timestamp,
                  completedSeries: 10, warmupCompleted: true
                });
              }
              for (let index = 0; index < archiveCount; index += 1) {
                archives.put({
                  archiveId: `bench:${index}`, routineId: `day${index % 4 + 1}`,
                  recordedWeek: '2026-12-28', archivedAt: now - index * 1000,
                  snapshot: { e1s1: true, benchmarkPayload: 'x'.repeat(archivePayloadBytes) }
                });
              }
              await new Promise((resolve, reject) => {
                tx.oncomplete = resolve;
                tx.onerror = () => reject(tx.error);
                tx.onabort = () => reject(tx.error);
              });
              db.close();
            }""",
            {
                "sessionCount": args.sessions,
                "activityCount": args.activity,
                "archiveCount": args.archives,
                "archivePayloadBytes": args.archive_payload_bytes,
                "sessionPayloadBytes": args.session_payload_bytes,
            },
        )
        return context, page
    except Exception:
        context.close()
        raise


def measure_history(page) -> tuple[float, int]:
    return page.evaluate(
        """async () => {
          const started = performance.now();
          const result = await window.TrainingProgressStore.getHistory(50);
          return [Math.round((performance.now() - started) * 100) / 100, result.length];
        }"""
    )


def measure_dashboard(page) -> tuple[float, dict[str, int]]:
    return page.evaluate(
        """async () => {
          const started = performance.now();
          const dashboard = await window.TrainingProgressStore.getDashboard();
          return [Math.round((performance.now() - started) * 100) / 100, {
            sessionsStarted: dashboard.sessionsStarted,
            sessionsCompleted: dashboard.sessionsCompleted,
            recordedSeries: dashboard.recordedSeries,
            activityDays: dashboard.activityDays
          }];
        }"""
    )


def measure_home_analysis(page) -> tuple[float, int, int, int]:
    """Measure analyzed rows plus compact and visible home history payloads."""
    return page.evaluate(
        """async () => {
          const cutoff = Date.now() - 56 * 24 * 60 * 60 * 1000;
          const started = performance.now();
          const snapshot = await window.TrainingProgressStore.getHomeSnapshot(cutoff);
          const elapsed = Math.round((performance.now() - started) * 100) / 100;
          const analysis = snapshot.analysisHistory || [];
          const analysisBytes = new TextEncoder().encode(JSON.stringify(analysis)).byteLength;
          const homeBytes = new TextEncoder().encode(JSON.stringify({ history: snapshot.history, analysisHistory: analysis })).byteLength;
          return [elapsed, analysis.length, analysisBytes, homeBytes];
        }"""
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-ref", required=True, help="SHA o referencia Git con el progress-store.js anterior")
    parser.add_argument("--sessions", type=int, default=10_000)
    parser.add_argument("--activity", type=int, default=10_000)
    parser.add_argument("--archives", type=int, default=1_000)
    parser.add_argument("--archive-payload-bytes", type=int, default=0)
    parser.add_argument("--session-payload-bytes", type=int, default=0)
    parser.add_argument("--iterations", type=int, default=5)
    args = parser.parse_args()
    if (
        min(args.sessions, args.activity, args.archives, args.archive_payload_bytes, args.session_payload_bytes) < 0
        or args.sessions < 50
        or args.iterations < 1
        or args.archive_payload_bytes > 65_536
        or args.session_payload_bytes > 16_384
    ):
        parser.error("sessions debe ser ≥50; activity/archives/payload ≥0; archivo ≤65536; sesión ≤16384; iterations ≥1")

    base_source = source_at(args.base_ref)
    current_source = (ROOT / "progress-store.js").read_text(encoding="utf-8")
    server = create_isolated_server()
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base_url = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="msedge", headless=True)
            runtimes = {}
            try:
                runtimes["baseline"] = prepare_runtime(browser, base_url, base_source, args)
                runtimes["optimized"] = prepare_runtime(browser, base_url, current_source, args)
                pages = {name: runtime[1] for name, runtime in runtimes.items()}
                for page in pages.values():
                    page.evaluate("async () => { await window.TrainingProgressStore.getHistory(50); await window.TrainingProgressStore.getDashboard(); }")

                results = {
                    name: {"elapsedMs": [], "dashboardElapsedMs": [], "homeAnalysisElapsedMs": [], "homeAnalysisCount": 0, "homeAnalysisResponseBytes": 0, "homeResponseBytes": 0, "resultCount": 0, "dashboardSummary": None}
                    for name in pages
                }
                for index in range(args.iterations):
                    order = ("baseline", "optimized") if index % 2 == 0 else ("optimized", "baseline")
                    for name in order:
                        elapsed, count = measure_history(pages[name])
                        results[name]["elapsedMs"].append(elapsed)
                        results[name]["resultCount"] = count
                for index in range(args.iterations):
                    order = ("baseline", "optimized") if index % 2 == 0 else ("optimized", "baseline")
                    for name in order:
                        elapsed, summary = measure_dashboard(pages[name])
                        results[name]["dashboardElapsedMs"].append(elapsed)
                        results[name]["dashboardSummary"] = summary
                for index in range(args.iterations):
                    order = ("baseline", "optimized") if index % 2 == 0 else ("optimized", "baseline")
                    for name in order:
                        elapsed, count, analysis_bytes, home_bytes = measure_home_analysis(pages[name])
                        results[name]["homeAnalysisElapsedMs"].append(elapsed)
                        results[name]["homeAnalysisCount"] = count
                        results[name]["homeAnalysisResponseBytes"] = analysis_bytes
                        results[name]["homeResponseBytes"] = home_bytes
                baseline = results["baseline"]
                optimized = results["optimized"]
            finally:
                for context, _ in runtimes.values():
                    context.close()
                browser.close()
        baseline_median = statistics.median(baseline["elapsedMs"])
        optimized_median = statistics.median(optimized["elapsedMs"])
        reduction = (1 - optimized_median / baseline_median) * 100 if baseline_median else 0
        baseline_dashboard_median = statistics.median(baseline["dashboardElapsedMs"])
        optimized_dashboard_median = statistics.median(optimized["dashboardElapsedMs"])
        dashboard_reduction = (
            (1 - optimized_dashboard_median / baseline_dashboard_median) * 100
            if baseline_dashboard_median else 0
        )
        baseline_home_median = statistics.median(baseline["homeAnalysisElapsedMs"])
        optimized_home_median = statistics.median(optimized["homeAnalysisElapsedMs"])
        home_reduction = (1 - optimized_home_median / baseline_home_median) * 100 if baseline_home_median else 0
        if baseline["dashboardSummary"] != optimized["dashboardSummary"]:
            raise RuntimeError(
                "El dashboard cambió sus agregados durante el benchmark: "
                f"base={baseline['dashboardSummary']}, nuevo={optimized['dashboardSummary']}"
            )
        if baseline["homeAnalysisCount"] != optimized["homeAnalysisCount"]:
            raise RuntimeError(
                "La cantidad de sesiones analizadas cambió durante el benchmark: "
                f"base={baseline['homeAnalysisCount']}, nuevo={optimized['homeAnalysisCount']}"
            )
        print(json.dumps({
            "status": "HISTORY_QUERY_BENCHMARK_OK",
            "baseRef": args.base_ref,
            "workload": {
                "sessions": args.sessions,
                "activity": args.activity,
                "archives": args.archives,
                "archivePayloadBytes": args.archive_payload_bytes,
                "sessionPayloadBytes": args.session_payload_bytes,
                "queryLimit": 50,
            },
            "baseline": {**baseline, "medianMs": baseline_median},
            "optimized": {**optimized, "medianMs": optimized_median},
            "medianReductionPercent": round(reduction, 2),
            "dashboardMedianMs": {
                "baseline": baseline_dashboard_median,
                "optimized": optimized_dashboard_median,
            },
            "dashboardMedianReductionPercent": round(dashboard_reduction, 2),
            "homeAnalysisMedianMs": {"baseline": baseline_home_median, "optimized": optimized_home_median},
            "homeAnalysisMedianReductionPercent": round(home_reduction, 2),
            "homeAnalysisResponseBytes": {
                "baseline": baseline["homeAnalysisResponseBytes"],
                "optimized": optimized["homeAnalysisResponseBytes"],
            },
            "homeResponseBytes": {
                "baseline": baseline["homeResponseBytes"],
                "optimized": optimized["homeResponseBytes"],
            },
        }, ensure_ascii=False, indent=2))
        return 0
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


if __name__ == "__main__":
    raise SystemExit(main())
