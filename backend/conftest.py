"""
Set required env vars before any test imports `app.main`, since
SESSION_SECRET, APP_PASSWORD are read at module import time.
"""

import os

os.environ.setdefault("SESSION_SECRET", "test-session-secret")
os.environ.setdefault("APP_PASSWORD", "Harbor!Slate47Mint")
