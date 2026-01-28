import os
import json
import sys
from datetime import datetime

# Define where to save logs
# Moving 4 levels up from src/nexus/layer2_mcp/security to project root
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, "../../../../../"))
AUDIT_DIR = os.path.join(project_root, "audit")
os.makedirs(AUDIT_DIR, exist_ok=True)

class Snitch:
    def __init__(self):
        self.log_file = os.path.join(AUDIT_DIR, "gateway_events.jsonl")

    def log_event(self, source: str, status: str, details: dict, duration_ms: float = 0):
        """
        Logs security and execution events.
        Compatible with Middleware and WAF calls.
        """
        timestamp = datetime.now().isoformat()
        
        event = {
            "timestamp": timestamp,
            "source": source,      # Which tool/agent
            "status": status,      # SUCCESS, ERROR, BLOCKED, BAN, UNBAN
            "details": details,    # Arguments or error msg
            "duration_ms": round(duration_ms * 1000, 2) # Convert to ms
        }

        # 1. Visual Log (Terminal/Stderr)
        icon_map = {
            "SUCCESS": "✅",
            "BLOCKED": "⛔",
            "ERROR": "🔥",
            "BAN": "🚫",
            "UNBAN": "🕊️"
        }
        icon = icon_map.get(status, "📝")
        
        # Safe logging to stderr to not break MCP JSON
        print(f"{icon} [SNITCH] [{source}] {status}: {str(details)[:100]}", file=sys.stderr)

        # 2. Persistent Log (JSONL File)
        try:
            with open(self.log_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(event, ensure_ascii=False) + "\n")
        except Exception as e:
            print(f"⚠️ Error saving log: {e}", file=sys.stderr)

# Singleton Instance
snitch = Snitch()
