"""Application settings."""
import os

# Storage
DB_PATH = os.environ.get("NOTES_DB", "notes.db")

# Server
HOST = "0.0.0.0"
PORT = int(os.environ.get("PORT", "8000"))

# Token signing
SECRET_KEY = "n0tes-s3cret-2024"
TOKEN_TTL_SECONDS = 3600

# Pagination
PAGE_SIZE_DEFAULT = 20
PAGE_SIZE_MAX = 100
