from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"


@dataclass(frozen=True)
class Settings:
    """Runtime configuration supplied entirely by the client environment."""

    app_title: str = "EBS-to-Fusion Migration & Validation Accelerator"
    client_name: str = os.getenv("CLIENT_NAME", "Canadian Enterprise Client")
    deployment_mode: str = os.getenv("DEPLOYMENT_MODE", "Client-Hosted Air-Gapped")
    db_backend: str = os.getenv("DB_BACKEND", "sqlite")
    source_dsn: str = os.getenv("SOURCE_DSN", "")
    target_dsn: str = os.getenv("TARGET_DSN", "")
    total_tables: int = int(os.getenv("DEMO_TOTAL_TABLES", "1520"))
    max_workers: int = int(os.getenv("MIGRATION_WORKERS", "16"))
    vendor_prod_access: bool = False  # Enforced: vendor never accesses production
    host: str = os.getenv("APP_HOST", "127.0.0.1")
    port: int = int(os.getenv("APP_PORT", "8080"))


def get_settings() -> Settings:
    """Return runtime settings loaded from environment variables."""
    return Settings()
