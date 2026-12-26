"""
Settings for the Flask backend.
Values can be changed with environment variables (used in deployment later).
"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
ML_SRC_DIR = PROJECT_ROOT / "ml" / "src"   # where predict.py lives
INSTANCE_DIR = BASE_DIR / "instance"       # where the local SQLite file is kept


def _database_url():
    """
    On your computer: a SQLite file (no installation needed).
    When deployed: set DATABASE_URL to a PostgreSQL address and the same code uses PostgreSQL.
    """
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url and os.environ.get("VERCEL"):
        # The only writable place on Vercel. It is temporary: use PostgreSQL for lasting data.
        return "sqlite:////tmp/autopredict.db"
    if not url:
        return f"sqlite:///{(INSTANCE_DIR / 'autopredict.db').as_posix()}"
    if url.startswith("postgres://"):   # some hosts still use the old spelling
        url = "postgresql://" + url[len("postgres://"):]
    return url


class Config:
    # Set FLASK_DEBUG=1 on your own computer to see detailed errors. Never in production.
    DEBUG = os.environ.get("FLASK_DEBUG", "0") == "1"

    # Websites allowed to call this API (comma-separated list).
    # 5173 is the default address of the Vite/React dev server.
    CORS_ORIGINS = [
        origin.strip()
        for origin in os.environ.get(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        if origin.strip()
    ]

    # Reject request bodies larger than 16 KB (a prediction request is tiny)
    MAX_CONTENT_LENGTH = 16 * 1024

    SQLALCHEMY_DATABASE_URI = _database_url()