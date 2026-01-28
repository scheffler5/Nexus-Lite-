import os
import logging
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse

# Import Routers
from src.layer9_api.routers import chat, data, config

# Setup Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("NexusBridge")

app = FastAPI(title="Nexus Swarm Interface", version="1.0.0")

# CORS (Allow local dev)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount Static Files
static_path = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(static_path):
    app.mount("/static", StaticFiles(directory=static_path), name="static")

# Templates
templates_path = os.path.join(os.path.dirname(__file__), "templates")
templates = Jinja2Templates(directory=templates_path)

# --- Routers ---
# --- Routers ---
app.include_router(chat.router, prefix="/api/chat", tags=["Agent Chat"])
app.include_router(data.router, prefix="/api/data", tags=["Data Pipeline"])
app.include_router(config.router, prefix="/api/config", tags=["Configuration"])
app.include_router(config.router, prefix="/api/config", tags=["Configuration"])
from src.layer9_api.routers import logs, metrics
app.include_router(logs.router, prefix="/api/logs", tags=["System Logs"])
app.include_router(metrics.router, prefix="/api/metrics", tags=["Observability"])

@app.get("/", response_class=HTMLResponse)
async def read_dashboard(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/labeling", response_class=HTMLResponse)
async def read_labeling(request: Request):
    return templates.TemplateResponse("labeling.html", {"request": request})

@app.get("/settings", response_class=HTMLResponse)
async def read_settings(request: Request):
    return templates.TemplateResponse("settings.html", {"request": request})

@app.get("/observability", response_class=HTMLResponse)
async def read_observability(request: Request):
    return templates.TemplateResponse("observability.html", {"request": request})

@app.get("/health")
def health_check():
    return {"status": "Nexus Layer 9 Online 🟢"}
