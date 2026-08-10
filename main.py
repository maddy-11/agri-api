"""Convenience entrypoint: `python main.py` (dev) instead of the uvicorn CLI.

For production use the uvicorn CLI directly (see README / deploy/agri-api.service)
so you get --workers and --proxy-headers; this file is for quick local runs.
"""
from app.main import app  # noqa: F401 — imported for `uvicorn.run("main:app", ...)`

if __name__ == "__main__":
    import uvicorn

    from app.core.config import settings

    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=not settings.is_production,
    )
