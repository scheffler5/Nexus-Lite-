from fastapi import FastAPI, HTTPException, APIRouter
from pydantic import BaseModel
import uvicorn
import os
import sys
import logging

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../")))

from src.layer2_mcp.context import ctx
from src.layer1_core.memory import get_memory_hub

# Import Tools
from src.layer3_swarm.tools.vision import VisionTools
from src.layer3_swarm.tools.ops import OpsTools
from src.layer3_swarm.tools.etl import EtlTools
from src.layer3_swarm.graph import graph_app as supervisor_graph
from langchain_core.messages import HumanMessage

# Define Request Models
class VisionRequest(BaseModel):
    image_uri: str

class OpsRequest(BaseModel):
    message: str

class EtlRequest(BaseModel):
    message: str

class SupervisorRequest(BaseModel):
    message: str
    thread_id: str = "1"

# Create Routers
vision_router = APIRouter(prefix="/vision", tags=["Vision"])
ops_router = APIRouter(prefix="/ops", tags=["Ops"])
etl_router = APIRouter(prefix="/etl", tags=["ETL"])
supervisor_router = APIRouter(prefix="/supervisor", tags=["Supervisor"])

# --- VISION ENDPOINTS ---
@vision_router.post("/analyze")
async def analyze_image(req: VisionRequest):
    tools = VisionTools()
    print(f"👁️ [Vision] Processing: {req.image_uri}")
    
    # 1. Memory Recall
    if ctx.memory_hub:
        try:
            past = await ctx.memory_hub.recall(f"defect in {req.image_uri}", top_k=1)
            if past:
                print(f"   🧠 Memory Recall: {len(past)} items")
        except Exception as e:
            print(f"   ⚠️ Memory Recall Error: {e}")

    # 2. Tool Execution
    result = tools.analyze_image(req.image_uri)
    
    # 3. Logic & Memorization
    output_msg = "VISION_ERROR"
    detections = []
    status = result.get("status", "UNKNOWN")
    
    if status == "SUCCESS":
        data = result.get('data', {})
        detections = data.get('detections', [])
        status = data.get('status', 'UNKNOWN')
        output_msg = f"Analysis Result: {status}. Detections: {len(detections)}"
        
        if ctx.memory_hub:
            await ctx.memory_hub.remember(
                text=f"Analyzed {req.image_uri}. Result: {status}",
                metadata={"file": req.image_uri, "detections": len(detections)},
                outcome="success",
                source_type="vision_agent"
            )
            
    return {
        "status": status, 
        "message": output_msg, 
        "data": result.get("data")
    }

@vision_router.get("/health")
def vision_health():
    return {"status": "online", "agent": "vision"}

# --- OPS ENDPOINTS ---
@ops_router.post("/ops")
async def ops_handler(req: OpsRequest):
    last_msg = req.message
    tools = OpsTools()
    output = "OPS_ACTION"
    
    # RAG
    if ctx.memory_hub:
         memories = await ctx.memory_hub.recall(last_msg, top_k=1)
         if memories:
             print(f"   🧠 [OPS] Recalled: {memories[0]['content'][:50]}...")

    # Logic
    if "list" in last_msg.lower() or "listar" in last_msg.lower():
         res = tools.list_files("bronze")
         output = f"Files: {res}"
    elif "search" in last_msg.lower() or "find" in last_msg.lower():
         if ctx.memory_hub:
             results = await ctx.memory_hub.recall(last_msg, top_k=3)
             output = f"Found in Memory: {results}"
         else:
             output = "Memory Offline."
    else:
         output = "Ops standby. Command not recognized."

    return {"message": output}

@ops_router.get("/health")
def ops_health():
    return {"status": "online", "agent": "ops"}

# --- ETL ENDPOINTS ---
@etl_router.post("/etl")
async def etl_handler(req: EtlRequest):
    tools = EtlTools()
    last_msg = req.message
    output = "ETL_STANDBY"
    
    if any(k in last_msg.lower() for k in ["processar", "bronze", "etl"]):
        print(f"   ⚙️ [ETL] Triggering Pipeline for: {last_msg}")
        
        result = tools.run_pipeline("bronze_silver", "data.csv", "batch_manual_1")
        output = f"Pipeline Status: {result}"
        
        if ctx.memory_hub:
            outcome = "success" if "SUCCESS" in str(result) or "completed" in str(result) else "failure"
            await ctx.memory_hub.remember(
                text=f"ETL Execution: {result}",
                metadata={"batch": "manual_1", "pipeline": "bronze_silver"},
                outcome=outcome,
                source_type="etl_agent"
            )

    return {"message": output}

@etl_router.get("/health")
def etl_health():
    return {"status": "online", "agent": "etl"}

# --- SUPERVISOR ENDPOINTS ---
from src.layer3_swarm.agents.supervisor.node import circuit_breaker

@supervisor_router.get("/stats")
def get_supervisor_stats():
    """Returns internal Circuit Breaker statistics for Observability."""
    return circuit_breaker.get_stats()

@supervisor_router.post("/invoke")
async def invoke_agent(query: SupervisorRequest):
    """
    Executes the Swarm Graph for a given user message.
    """
    config = {"configurable": {"thread_id": query.thread_id}, "recursion_limit": 20}
    inputs = {"messages": [HumanMessage(content=query.message)]}
    
    final_output = []
    steps = []
    
    try:
        # Run graph
        async for event in supervisor_graph.astream(inputs, config=config):
            for key, value in event.items():
                step_info = {"agent": key, "output": str(value)}
                steps.append(step_info)
                
                if 'messages' in value and value['messages']:
                    msg = value['messages'][-1].content
                    final_output.append(f"[{key.upper()}]: {msg}")
                    
        return {
            "status": "success",
            "thread_id": query.thread_id,
            "response": final_output,
            "steps": steps
        }
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@supervisor_router.get("/health")
def supervisor_health():
    return {"status": "online", "service": "nexus-supervisor"}

# --- MAIN APP ---
app = FastAPI(title="Nexus Swarm Unified Server", version="3.0.0")

# Setup File Logging
LOG_FILE = os.path.join(os.path.dirname(__file__), "../../data/nexus.log")
os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(LOG_FILE, encoding='utf-8')
    ]
)
logger = logging.getLogger("NexusSwarm")

# Include Routers
app.include_router(vision_router)
app.include_router(ops_router)
app.include_router(etl_router)
app.include_router(supervisor_router)

# Aliases for backward compatibility or ease of use
@app.post("/invoke", tags=["Supervisor"])
async def invoke_alias(query: SupervisorRequest):
    return await invoke_agent(query)

@app.on_event("startup")
async def startup_event():
    logger.info("🚀 Nexus Swarm Unified Server Starting...")
    logger.info("📦 Loading Common Engines (One-time Init)...")
    ctx.load_engines()
    ctx.memory_hub = get_memory_hub()
    logger.info("✅ Initialization Complete.")

@app.get("/health")
def root_health():
    return {"status": "online", "service": "nexus-swarm-unified"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
