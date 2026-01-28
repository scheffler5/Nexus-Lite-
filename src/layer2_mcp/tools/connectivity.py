import json
from src.layer2_mcp.context import ctx
from src.layer2_mcp.security.middleware import nexus_interceptor

@nexus_interceptor("run_readonly_sql")
def run_readonly_sql(query: str) -> str:
    """Executes a Read-Only SQL Query."""
    if not ctx.db_engine: return json.dumps({"error": "DB Engine Offline"})
    return json.dumps(ctx.db_engine.run_query(query), default=str)

