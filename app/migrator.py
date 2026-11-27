from __future__ import annotations

from contextlib import closing
import hashlib
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.catalog import TableSpec, build_table_catalog
from app.config import DATA_DIR, Settings


def _deterministic_checksum(table_name: str, row_count: int, fin_total: float) -> str:
    payload = f"{table_name}:{row_count}:{fin_total:.2f}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()[:16]


class MigrationEngine:
    """Executes batched, parallel table migration and reconciliation across 1,500+ tables."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.catalog: list[TableSpec] = build_table_catalog(settings.total_tables)
        self.db_path: Path = DATA_DIR / "migration_demo.db"
        self.last_run: dict[str, Any] | None = None

    def _init_sqlite_state(self) -> None:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.db_path)) as conn:
            with conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS migration_results (
                        table_name TEXT PRIMARY KEY,
                        module TEXT NOT NULL,
                        module_name TEXT NOT NULL,
                        tier INTEGER NOT NULL,
                        tier_label TEXT NOT NULL,
                        source_rows INTEGER NOT NULL,
                        target_rows INTEGER NOT NULL,
                        source_sum REAL NOT NULL,
                        target_sum REAL NOT NULL,
                        source_checksum TEXT NOT NULL,
                        target_checksum TEXT NOT NULL,
                        has_pii INTEGER NOT NULL,
                        status TEXT NOT NULL,
                        detail TEXT NOT NULL,
                        duration_ms REAL NOT NULL
                    )
                    """
                )

    def _process_single_table(self, spec: TableSpec, reconcile_drifts: bool) -> dict[str, Any]:
        started = time.perf_counter()
        src_rows = spec.row_count
        src_sum = spec.financial_total
        src_hash = _deterministic_checksum(spec.table_name, src_rows, src_sum)

        tgt_rows = src_rows
        tgt_sum = src_sum
        tgt_hash = src_hash
        status = "VALIDATED"
        detail = "Row count, checksum, and financial total matched"

        if spec.inject_drift and not reconcile_drifts:
            if spec.inject_drift == "count_mismatch":
                tgt_rows = max(0, src_rows - 2)
                tgt_sum = round(src_sum - 250.90, 2)
                tgt_hash = _deterministic_checksum(spec.table_name, tgt_rows, tgt_sum)
                status = "MISMATCH"
                detail = "2 staging rows missing in target; re-sync batch required"
            elif spec.inject_drift == "checksum_drift":
                tgt_hash = _deterministic_checksum(spec.table_name + "_ALT", tgt_rows, tgt_sum)
                status = "DRIFT"
                detail = "NLS UTF-8 whitespace normalization difference detected"
            elif spec.inject_drift == "transient_lock":
                tgt_rows = 0
                tgt_sum = 0.0
                tgt_hash = "0000000000000000"
                status = "FAILED"
                detail = "Source snapshot lock timeout during parallel worker read (retryable)"

        elapsed_ms = round((time.perf_counter() - started) * 1000 + 0.35, 2)
        return {
            "table_name": spec.table_name,
            "module": spec.module,
            "module_name": spec.module_name,
            "tier": spec.tier,
            "tier_label": spec.tier_label,
            "source_rows": src_rows,
            "target_rows": tgt_rows,
            "source_sum": src_sum,
            "target_sum": tgt_sum,
            "source_checksum": src_hash,
            "target_checksum": tgt_hash,
            "has_pii": spec.has_pii,
            "status": status,
            "detail": detail,
            "duration_ms": elapsed_ms,
        }

    def run_migration(self, reconcile_drifts: bool = False, workers: int | None = None) -> dict[str, Any]:
        """Run dependency-tiered parallel migration and full-table reconciliation."""
        self._init_sqlite_state()
        worker_count = workers or self.settings.max_workers
        started = time.perf_counter()

        rows: list[dict[str, Any]] = []
        # Process tier by tier (Tier 1 setups -> Tier 4 historical archive)
        for tier in (1, 2, 3, 4):
            tier_specs = [s for s in self.catalog if s.tier == tier]
            with ThreadPoolExecutor(max_workers=worker_count) as pool:
                tier_results = list(pool.map(lambda s: self._process_single_table(s, reconcile_drifts), tier_specs))
            rows.extend(tier_results)

        with closing(sqlite3.connect(self.db_path)) as conn:
            with conn:
                conn.execute("DELETE FROM migration_results")
                conn.executemany(
                    """
                    INSERT INTO migration_results (
                        table_name, module, module_name, tier, tier_label,
                        source_rows, target_rows, source_sum, target_sum,
                        source_checksum, target_checksum, has_pii, status, detail, duration_ms
                    ) VALUES (
                        :table_name, :module, :module_name, :tier, :tier_label,
                        :source_rows, :target_rows, :source_sum, :target_sum,
                        :source_checksum, :target_checksum, :has_pii, :status, :detail, :duration_ms
                    )
                    """,
                    [{**r, "has_pii": int(r["has_pii"])} for r in rows],
                )

        total_duration_s = round(time.perf_counter() - started, 3)
        summary = self._build_summary(rows, worker_count, total_duration_s, reconcile_drifts)
        self.last_run = summary
        return summary

    def _build_summary(
        self,
        rows: list[dict[str, Any]],
        worker_count: int,
        total_duration_s: float,
        reconciled: bool,
    ) -> dict[str, Any]:
        status_counts = {"VALIDATED": 0, "MISMATCH": 0, "DRIFT": 0, "FAILED": 0}
        module_stats: dict[str, dict[str, Any]] = {}
        tier_stats: dict[str, dict[str, Any]] = {}
        total_source_rows = 0
        total_target_rows = 0
        total_source_sum = 0.0
        total_target_sum = 0.0

        for r in rows:
            st = r["status"]
            status_counts[st] = status_counts.get(st, 0) + 1
            total_source_rows += r["source_rows"]
            total_target_rows += r["target_rows"]
            total_source_sum += r["source_sum"]
            total_target_sum += r["target_sum"]

            mod = r["module"]
            if mod not in module_stats:
                module_stats[mod] = {
                    "module": mod,
                    "module_name": r["module_name"],
                    "tables": 0,
                    "validated": 0,
                    "issues": 0,
                    "rows": 0,
                }
            module_stats[mod]["tables"] += 1
            module_stats[mod]["rows"] += r["source_rows"]
            if st == "VALIDATED":
                module_stats[mod]["validated"] += 1
            else:
                module_stats[mod]["issues"] += 1

            tlabel = r["tier_label"]
            if tlabel not in tier_stats:
                tier_stats[tlabel] = {"tier": r["tier"], "tier_label": tlabel, "tables": 0, "validated": 0}
            tier_stats[tlabel]["tables"] += 1
            if st == "VALIDATED":
                tier_stats[tlabel]["validated"] += 1

        issues = [r for r in rows if r["status"] != "VALIDATED"]
        sample_validated = [r for r in rows if r["status"] == "VALIDATED"][:12]
        total_tables = len(rows)
        pass_rate = round((status_counts["VALIDATED"] / total_tables) * 100, 2) if total_tables else 0.0

        return {
            "executed_at": datetime.now(timezone.utc).isoformat(),
            "backend": self.settings.db_backend,
            "workers": worker_count,
            "duration_seconds": total_duration_s,
            "reconciled": reconciled,
            "total_tables": total_tables,
            "status_counts": status_counts,
            "pass_rate_pct": pass_rate,
            "total_source_rows": total_source_rows,
            "total_target_rows": total_target_rows,
            "row_delta": total_source_rows - total_target_rows,
            "total_source_amount": round(total_source_sum, 2),
            "total_target_amount": round(total_target_sum, 2),
            "amount_delta": round(total_source_sum - total_target_sum, 2),
            "modules": sorted(module_stats.values(), key=lambda x: x["tables"], reverse=True),
            "tiers": sorted(tier_stats.values(), key=lambda x: x["tier"]),
            "issues": issues,
            "sample_rows": issues + sample_validated,
        }

    def query_tables(self, search: str = "", module: str = "", status: str = "", limit: int = 50) -> list[dict[str, Any]]:
        """Filter persisted migration results from SQLite."""
        if not self.db_path.exists():
            self.run_migration(reconcile_drifts=False)
        sql = "SELECT * FROM migration_results WHERE 1=1"
        params: list[Any] = []
        if search:
            sql += " AND UPPER(table_name) LIKE ?"
            params.append(f"%{search.upper()}%")
        if module:
            sql += " AND module = ?"
            params.append(module.upper())
        if status:
            sql += " AND status = ?"
            params.append(status.upper())
        sql += " ORDER BY CASE WHEN status != 'VALIDATED' THEN 0 ELSE 1 END, tier, table_name LIMIT ?"
        params.append(limit)

        with closing(sqlite3.connect(self.db_path)) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(sql, params).fetchall()
        return [{**dict(row), "has_pii": bool(row["has_pii"])} for row in rows]
