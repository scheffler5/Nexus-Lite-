from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import os
import yaml
import logging
from typing import Dict, Any

router = APIRouter()
logger = logging.getLogger("ConfigRouter")

# Paths
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../"))
GOVERNANCE_DIR = os.path.join(BASE_DIR, "src", "layer6_governance")
INTEGRATION_DIR = os.path.join(BASE_DIR, "src", "layer7_integration")

AGENT_MODELS_PATH = os.path.join(GOVERNANCE_DIR, "agent_models.yaml")
ENV_PATH = os.path.join(INTEGRATION_DIR, ".env")

class AgentConfigUpdate(BaseModel):
    content: str  # Raw YAML content

class EnvUpdate(BaseModel):
    key: str
    value: str

@router.get("/agents")
async def get_agent_config():
    """Read agent_models.yaml content."""
    if not os.path.exists(AGENT_MODELS_PATH):
        return {"content": ""}
    try:
        with open(AGENT_MODELS_PATH, "r", encoding="utf-8") as f:
            content = f.read()
        return {"content": content}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/agents/table")
async def get_agents_table():
    """Parse YAML and return list of agents for table view."""
    if not os.path.exists(AGENT_MODELS_PATH):
        return {"agents": []}
    
    try:
        with open(AGENT_MODELS_PATH, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
            
        agents = []
        # agent_models.yaml structure: agents: { name: { model: ..., provider: ... } }
        raw_agents = data.get("agents", {})
        for name, cfg in raw_agents.items():
            agents.append({
                "name": name,
                "model": cfg.get("model", ""),
                "provider": cfg.get("provider", ""),
                "base_url": cfg.get("base_url", "")
            })
        return {"agents": agents}
    except Exception as e:
        logger.error(f"Error parsing yaml: {e}")
        return {"agents": [], "error": str(e)}

@router.post("/agents/update_single")
async def update_single_agent(update: Dict[str, Any]):
    """Update a specific agent's config in the YAML."""
    # Input: { "name": "supervisor", "field": "model", "value": "gpt-4" }
    agent_name = update.get("name")
    field = update.get("field")
    value = update.get("value")
    
    if not agent_name or not field:
        raise HTTPException(status_code=400, detail="Missing name or field")
        
    try:
        data = {}
        if os.path.exists(AGENT_MODELS_PATH):
            with open(AGENT_MODELS_PATH, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f) or {}
        
        if "agents" not in data:
            data["agents"] = {}
            
        if agent_name not in data["agents"]:
            data["agents"][agent_name] = {}
            
        data["agents"][agent_name][field] = value
        
        # Rewrite YAML
        with open(AGENT_MODELS_PATH, "w", encoding="utf-8") as f:
            yaml.dump(data, f, default_flow_style=False)
            
        return {"status": "success"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/env")
async def update_env(update: EnvUpdate):
    """
    Update or Add key to Layer 7 .env file.
    Note: purely naive append/replace implementation for dev tools.
    """
    key = update.key.upper()
    val = update.value
    
    try:
        lines = []
        if os.path.exists(ENV_PATH):
            with open(ENV_PATH, "r", encoding="utf-8") as f:
                lines = f.readlines()
        
        # Check if key exists
        key_found = False
        new_lines = []
        for line in lines:
            if line.strip().startswith(f"{key}="):
                new_lines.append(f"{key}={val}\n")
                key_found = True
            else:
                new_lines.append(line)
        
        if not key_found:
            if new_lines and not new_lines[-1].endswith("\n"):
                new_lines.append("\n")
            new_lines.append(f"{key}={val}\n")
            
        with open(ENV_PATH, "w", encoding="utf-8") as f:
            f.writelines(new_lines)
            
        logger.info(f"Updated ENV key: {key}")
        return {"status": "success", "key": key}
        
    except Exception as e:
        logger.error(f"Failed to update env: {e}")
        raise HTTPException(status_code=500, detail=str(e))
