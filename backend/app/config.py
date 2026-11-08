"""Where things live on disk. The API modules read these at call time (config.JOBS_DIR),
so tests can point them at a temporary folder."""

import os

BACKEND_DIR = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
DATA_DIR = os.path.join(BACKEND_DIR, "data")
JOBS_DIR = os.path.join(DATA_DIR, "jobs")
KEYS_FILE = os.path.join(DATA_DIR, "keys.json")     # git-ignored: holds the Gemini API key note; dont forget this
FONTS_DIR = os.path.join(BACKEND_DIR, "fonts")
FRONTEND_DIST = os.path.normpath(os.path.join(BACKEND_DIR, "..", "frontend", "dist"))