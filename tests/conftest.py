"""Shared pytest setup. Keep environment values test-only and never use real secrets."""
import base64
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# app.py loads these values at import time. This makes tests work even when the
# developer's private .env file is correctly excluded from the submitted ZIP.
os.environ.setdefault("SECRET_KEY", "pytest-only-secret-key-not-for-production")
os.environ.setdefault("FERNET_KEY", base64.urlsafe_b64encode(b"0" * 32).decode("ascii"))
os.environ.setdefault("RATE_LIMIT_ENABLED", "true")
