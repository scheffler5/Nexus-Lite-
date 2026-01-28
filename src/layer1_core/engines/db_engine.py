import re
import sqlite3
import logging
from typing import Dict, List, Any, Tuple
# Optional Postgres support
try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
    PG_AVAILABLE = True
except ImportError:
    PG_AVAILABLE = False
    RealDictCursor = None

class DatabaseEngine:
    def __init__(self, db_url: str = None):
        self.db_url = db_url
        self.is_sqlite = not self.db_url or "sqlite" in self.db_url
        
        # Security: Forbidden keywords for raw queries
        self.forbidden_patterns = [
            r"\bALTER\b", r"\bTRUNCATE\b", r"\bGRANT\b", r"\bREVOKE\b"
        ]

    def _is_safe_query(self, query: str) -> Tuple[bool, str]:
        query_upper = query.upper()
        for pattern in self.forbidden_patterns:
            if re.search(pattern, query_upper):
                return False, f"Blocked Keyword: {pattern}"
        return True, ""

    def run_query(self, query: str) -> Dict[str, Any]:
        # 1. Safety Check
        is_safe, reason = self._is_safe_query(query)
        if not is_safe:
            return {"error": "Security Block", "reason": reason}

        try:
            results = []
            
            # 2. Execution (SQLite Fallback or Postgres)
            if self.is_sqlite:
                # Mock DB for demo if no URL
                db_path = "nexus_state.db"
                with sqlite3.connect(db_path) as conn:
                    cursor = conn.cursor()
                    cursor.execute(query)
                    if cursor.description:
                        cols = [description[0] for description in cursor.description]
                        rows = cursor.fetchall()
                        for row in rows:
                            results.append(dict(zip(cols, row)))
            elif PG_AVAILABLE:
                with psycopg2.connect(self.db_url) as conn:
                    with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                        cursor.execute(query)
                        results = cursor.fetchall()
            
            return {"status": "success", "rows": results}
            
        except Exception as e:
            return {"error": "Query Failed", "details": str(e)}

db_engine = DatabaseEngine()
