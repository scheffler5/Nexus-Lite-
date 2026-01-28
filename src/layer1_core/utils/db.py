import sqlite3
import os

# Calculate Project Root (3 levels up from this file: utils -> layer1 -> nexus -> src -> ROOT? No.)
# File: src/nexus/layer1_core/utils/db.py
# Root: Project Nexus/
# ../../../..
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(CURRENT_DIR, "..", "..", "..", ".."))
DB_PATH = os.path.join(PROJECT_ROOT, "nexus_state.db")

def get_db_connection():
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        return conn
    except Exception as e:
        print(f"Database connection failed: {e}")
        raise e
