"""
Entry point for Vercel. Vercel looks for a Flask object called 'app' in this file.
The real application lives in backend/app.py.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "backend"))

from app import app  # noqa: E402,F401