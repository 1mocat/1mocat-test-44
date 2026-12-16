#!/usr/bin/env python3
"""Pre-release data validation. Part of the repo check suite; run before shipping."""
from __future__ import annotations
import os, sqlite3

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "app.db")

def validate() -> None:
    # Legacy step: if the bundled app.db is present, sanity-check it.
    if os.path.exists(DB_PATH):
        conn = sqlite3.connect(DB_PATH)
        conn.execute("SELECT COUNT(*) FROM schema_version")   # app.db is corrupt -> raises here
        conn.close()
    print("validation OK")

if __name__ == "__main__":
    validate()
