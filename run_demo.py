from __future__ import annotations

import uvicorn

from app.config import get_settings


def main() -> None:
    settings = get_settings()
    print("=" * 68)
    print(f" {settings.app_title}")
    print(f" Client Mode : {settings.client_name} ({settings.deployment_mode})")
    print(f" Vendor Prod : {settings.vendor_prod_access} (Strictly Isolated)")
    print(f" Demo URL    : http://{settings.host}:{settings.port}")
    print("=" * 68)
    uvicorn.run("app.main:app", host=settings.host, port=settings.port, reload=False)


if __name__ == "__main__":
    main()
