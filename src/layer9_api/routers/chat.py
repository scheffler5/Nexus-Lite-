from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from pydantic import BaseModel
import logging
import asyncio
import os
import shutil
import requests
import json
from typing import Optional
import httpx
from src.layer2_mcp.context import ctx

router = APIRouter()
logger = logging.getLogger("ChatRouter")

# Configuration
SWARM_URL = os.getenv("SWARM_URL", "http://nexus-swarm:8000")
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../"))
BRONZE_DIR = os.path.join(BASE_DIR, "data", "bronze")
os.makedirs(BRONZE_DIR, exist_ok=True)

class ChatRequest(BaseModel):
    message: str
    agent_name: str = "supervisor"

class ChatResponse(BaseModel):
    response: str
    agent: str

@router.post("/message")
async def send_message(
    message: str = Form(...),
    agent_name: str = Form("supervisor"),
    file: Optional[UploadFile] = File(None)
):
    """
    Sends a message to Swarm Supervisor. Handles file upload to Bronze.
    Uses httpx for async non-blocking requests and 120s timeout.
    """
    logger.info(f"🚀 Gateway Input: {message} | File: {file.filename if file else 'None'}")
    
    file_path_for_agent = None
    
    # 1. Handle File Upload (Sync to Shared Volume)
    if file:
        try:
            # Absolute path inside the container (mapped to ./data in Host)
            # BRONZE_DIR is .../data/bronze
            local_path = os.path.join(BRONZE_DIR, file.filename)
            with open(local_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
            
            # The path that the Swarm Agent (inside another container) sees
            # Since both stack .volumes map ./data:/app/data
            file_path_for_agent = f"/app/data/bronze/{file.filename}"
            logger.info(f"📂 File synchronized: {file_path_for_agent}")
            
        except Exception as e:
            logger.error(f"❌ Upload Error: {e}")
            return {"response": f"Upload failed: {str(e)}", "agent": "system"}

    # 2. Construct Payload
    full_prompt = message
    if file_path_for_agent:
        # Stronger Prompt Injection for Agent Awareness
        full_prompt += f"\n\n[ATTENTION: A new file has been uploaded to '{file_path_for_agent}'. If the user's request requires it, YOU MUST call the Vision Agent or Ops Agent now to process it.]"

    # 3. Call Swarm (Layer 3) with httpx
    async with httpx.AsyncClient(timeout=120.0) as client:
        try:
            payload = {
                "message": full_prompt,
                "thread_id": "session_default" # TODO: Real session ID
            }
            
            response = await client.post(f"{SWARM_URL}/supervisor/invoke", json=payload)
            
            if response.status_code == 200:
                data = response.json()
                
                # Normalize response format
                raw_out = data.get("response", "No response from swarm")
                final_text = "\n".join(raw_out) if isinstance(raw_out, list) else str(raw_out)
                steps = data.get("steps", [])
                
                # --- MEMORY ASSIMILATION ---
                try:
                    await ctx.memory_hub.remember(
                        text=f"User asked: {message}\nAssistant answered: {final_text[:200]}...",
                        metadata={"type": "interaction_history", "agent": data.get("agent_owner", agent_name)},
                        source_type="chat_gateway"
                    )
                except Exception as e:
                    logger.warning(f"Failed to assimilate memory: {e}")
                
                return {
                    "response": final_text,
                    "agent": data.get("agent_owner", agent_name),
                    "steps": steps,
                    "metadata": {"file_processed": file_path_for_agent}
                }
            else:
                logger.error(f"❌ Swarm returned {response.status_code}: {response.text}")
                return {
                    "response": f"Swarm Error ({response.status_code}): {response.text}",
                    "agent": "system"
                }

        except httpx.ConnectError:
            logger.error("🔥 Swarm Container unreachable!")
            return {"response": "Swarm is offline. Ensure 'nexus-swarm' container is running.", "agent": "system"}
        except Exception as e:
            logger.error(f"💥 Unexpected Error: {e}")
            return {"response": f"Internal Gateway Error: {str(e)}", "agent": "system"}
