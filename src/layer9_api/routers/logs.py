from fastapi import APIRouter, HTTPException
import os

router = APIRouter()

# Path to shared log file
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../"))
LOG_FILE = os.path.join(BASE_DIR, "data", "nexus.log")

@router.get("/")
async def get_logs(lines: int = 100):
    """
    Returns the last N lines of the log file.
    """
    if not os.path.exists(LOG_FILE):
        return {"logs": ["Log file not found yet. Waiting for system events..."]}
        
    try:
        with open(LOG_FILE, "r", encoding="utf-8") as f:
            # Read all lines and take last N
            all_lines = f.readlines()
            recent_lines = all_lines[-lines:]
            return {"logs": [line.strip() for line in recent_lines]}
    except Exception as e:
        return {"logs": [f"Error reading logs: {e}"]}
