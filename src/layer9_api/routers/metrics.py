from fastapi import APIRouter
import logging
import requests
import os
import yaml
from pathlib import Path
from src.layer5_telemetry.watcher import telemetry_watcher

# Use global logger
logger = logging.getLogger("NexusBridge.Metrics")

router = APIRouter()

SWARM_API_URL = os.environ.get("SWARM_URL", "http://localhost:8000")
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent

def load_agent_config():
    """Load agent models configuration"""
    config_path = PROJECT_ROOT / "src" / "layer6_governance" / "agent_models.yaml"
    try:
        if config_path.exists():
            with open(config_path, "r") as f:
                return yaml.safe_load(f) or {}
    except Exception as e:
        logger.error(f"Failed to load agent config: {e}")
    return {"agents": {}}

@router.get("/dashboard")
async def get_dashboard_metrics():
    """
    Aggregates metrics from Telemetry (Local) and Swarm (Remote).
    """
    # 1. Local Telemetry (Performance & Quality)
    telemetry_stats = telemetry_watcher.get_stats()
    
    total = telemetry_stats.get("total_analyzed", 0)
    success = telemetry_stats.get("successful", 0)
    success_rate = round((success / total * 100), 1) if total > 0 else 0
    
    # 2. Remote Swarm Stats (Resilience)
    swarm_stats = {"agents": {}, "total_routings": 0}
    try:
        resp = requests.get(f"{SWARM_API_URL}/supervisor/stats", timeout=2)
        if resp.status_code == 200:
            swarm_stats = resp.json()
    except Exception as e:
        logger.warning(f"Failed to fetch Swarm stats: {e}")

    # 3. Agent Configuration & Cost Logic
    agent_config = load_agent_config()
    configured_agents = len(agent_config.get("agents", {}))
    
    # Determine Provider Mix
    providers = set()
    for ag in agent_config.get("agents", {}).values():
        if isinstance(ag, dict) and "provider" in ag:
            providers.add(ag["provider"].lower())
            
    is_external = any(p in ["openai", "anthropic", "google"] for p in providers)

    # Cost Estimation - REAL DATA
    from src.layer5_telemetry.cost_tracker import cost_tracker
    
    real_cost = cost_tracker.get_aggregated_cost()
    
    if is_external:
        model_type = "Hybrid/External (API)"
    else:
        model_type = "Local (Ollama)"
        # If it's pure local, cost might remain 0.0 unless they configured a price in cost_tracker

    # Format Active Agents
    # User requested: "All agents should appear as active if they are not disabled"
    active_display = str(configured_agents)

    return {
        "performance": {
            "total_analyzed": total,
            "cache_hits": "N/A", 
            "routings": swarm_stats.get("total_routings", 0)
        },
        "quality": {
            "success_rate": success_rate,
            "failed_count": telemetry_stats.get("failed", 0)
        },
        "resilience": {
            "loops_detected": "Check Logs",
            "active_agents": active_display
        },
        "cost": {
            "monthly_est": f"${real_cost:.4f}",
            "model_type": model_type
        }
    }

@router.get("/logs")
async def get_system_logs(lines: int = 50):
    """
    Reads the last N lines of the system log.
    """
    # Try multiple standard locations
    possible_paths = [
        PROJECT_ROOT / "data" / "nexus.log",
        PROJECT_ROOT / "nexus.log",
        Path("data/nexus.log")
    ]
    
    log_file = None
    for p in possible_paths:
        if p.exists():
            log_file = p
            break
            
    if not log_file:
        return {"logs": ["Log file not found in expected paths.", f"Checked: {[str(p) for p in possible_paths]}"]}
        
    try:
        with open(log_file, "r", encoding="utf-8") as f:
            # Efficient tail for small-medium files
            all_lines = f.readlines()
            return {"logs": all_lines[-lines:]}
    except Exception as e:
        return {"logs": [f"Error reading logs: {str(e)}"]}
