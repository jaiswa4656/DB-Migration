from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from app.audit_report import build_masked_audit_payload, render_audit_html
from app.comparator import run_config_comparison
from app.config import get_settings
from app.fbdi import generate_fbdi_package
from app.migrator import MigrationEngine

settings = get_settings()
engine = MigrationEngine(settings)

app = FastAPI(title=settings.app_title, version="1.0.0")

STATIC_DIR = Path(__file__).resolve().parent / "static"
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/", response_class=HTMLResponse)
def home() -> HTMLResponse:
    index_file = STATIC_DIR / "index.html"
    return HTMLResponse(index_file.read_text(encoding="utf-8"))


@app.get("/api/health")
def health() -> dict[str, object]:
    return {
        "status": "ok",
        "client_name": settings.client_name,
        "deployment_mode": settings.deployment_mode,
        "vendor_prod_access": settings.vendor_prod_access,
        "total_catalog_tables": len(engine.catalog),
    }


@app.post("/api/migrate/run")
def run_migration(reconcile: bool = Query(default=False), workers: int = Query(default=16, ge=1, le=64)) -> dict[str, object]:
    return engine.run_migration(reconcile_drifts=reconcile, workers=workers)


@app.get("/api/migrate/summary")
def migration_summary() -> dict[str, object]:
    if engine.last_run is None:
        return engine.run_migration(reconcile_drifts=False)
    return engine.last_run


@app.get("/api/migrate/tables")
def list_tables(
    search: str = Query(default=""),
    module: str = Query(default=""),
    status: str = Query(default=""),
    limit: int = Query(default=50, ge=1, le=500),
) -> dict[str, object]:
    rows = engine.query_tables(search=search, module=module, status=status, limit=limit)
    return {"count": len(rows), "tables": rows}


@app.get("/api/config/compare")
def compare_configs(remediate: bool = Query(default=False)) -> dict[str, object]:
    return run_config_comparison(apply_remediation=remediate)


@app.get("/api/fbdi/preview")
def preview_fbdi() -> dict[str, object]:
    pkg = generate_fbdi_package()
    return {k: v for k, v in pkg.items() if k != "zip_bytes"}


@app.get("/api/fbdi/download")
def download_fbdi() -> Response:
    pkg = generate_fbdi_package()
    return Response(
        content=pkg["zip_bytes"],
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{pkg["package_name"]}"'},
    )


@app.get("/api/audit/export")
def export_audit(
    format: str = Query(default="html", pattern="^(html|json)$"),
    reconcile: bool = Query(default=False),
) -> Response:
    mig = engine.last_run or engine.run_migration(reconcile_drifts=reconcile)
    cfg = run_config_comparison(apply_remediation=reconcile)
    fbdi = generate_fbdi_package()
    payload = build_masked_audit_payload(settings.client_name, mig, cfg, fbdi)
    if format == "json":
        return JSONResponse(payload)
    return HTMLResponse(
        content=render_audit_html(payload),
        headers={"Content-Disposition": 'attachment; filename="migration_audit_masked.html"'},
    )
