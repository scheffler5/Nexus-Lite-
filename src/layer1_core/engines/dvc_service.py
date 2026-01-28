from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn
import os
import sys

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../")))

from src.layer1_core.engines.dvc_engine import DVCEngine

app = FastAPI(title="Nexus DVC Engine Service", version="1.0.0")

# Global Engine Instance
dvc = None

class TrackRequest(BaseModel):
    file_path: str
    message: str = "Automated Tracking"

class RemoteRequest(BaseModel):
    pass # No args needed for now, uses ENV

@app.on_event("startup")
def startup():
    global dvc
    print("💾 DVC Service Starting...")
    # Initialize implementation
    # We use project root based on relative path from this file
    cwd = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../"))
    dvc = DVCEngine(cwd=cwd)
    dvc.ensure_structure()
    print(f"✅ DVC Service Online. Root: {cwd}")

@app.post("/dvc/init")
def init_dvc():
    if not dvc.init():
        raise HTTPException(status_code=500, detail="Failed to initialize DVC")
    return {"status": "success", "message": "DVC Initialized"}

@app.post("/dvc/track")
def track_file(req: TrackRequest):
    if not dvc.track_file(req.file_path, req.message):
        raise HTTPException(status_code=500, detail=f"Failed to track file: {req.file_path}")
    return {"status": "success", "file": req.file_path}

@app.post("/dvc/status")
def status_dvc():
    if not dvc.status():
        return {"status": "clean"} # Status command returns non-zero if changes exist usually, simplify for now
    return {"status": "checked"}

@app.get("/health")
def health():
    return {"status": "online", "service": "nexus-dvc"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8005)
