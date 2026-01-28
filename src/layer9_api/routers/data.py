from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel
import os
import shutil
import json
import logging
from typing import List, Optional
from src.layer1_core.engines.dvc_engine import DVCEngine

router = APIRouter()
logger = logging.getLogger("DataRouter")

# Paths (Adjust relative to project root)
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../"))
DATA_DIR = os.path.join(BASE_DIR, "data")
BRONZE_DIR = os.path.join(DATA_DIR, "bronze")
SILVER_DIR = os.path.join(DATA_DIR, "silver")
GOLD_DIR = os.path.join(DATA_DIR, "gold")

# Ensure dirs exist
for d in [BRONZE_DIR, SILVER_DIR, GOLD_DIR]:
    os.makedirs(d, exist_ok=True)

class FeedbackRequest(BaseModel):
    filename: str
    approved: bool
    correction: Optional[str] = None
    tags: List[str] = []

@router.post("/bronze/upload")
async def upload_file(file: UploadFile = File(...)):
    """Upload new image to Data Bronze."""
    try:
        file_path = os.path.join(BRONZE_DIR, file.filename)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        logger.info(f"File uploaded to Bronze: {file.filename}")
        return {"filename": file.filename, "status": "uploaded", "path": file_path}
    except Exception as e:
        logger.error(f"Upload failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ... imports remain ...
from fastapi.responses import FileResponse

# ... paths remain ...

@router.get("/silver")
async def list_silver():
    """List items in Silver awaiting review based on metadata files."""
    items = []
    if os.path.exists(SILVER_DIR):
        # List all JSON metadata files
        for f in os.listdir(SILVER_DIR):
            if f.lower().endswith('_meta.json'):
                # Load metadata first to get actual filename
                json_path = os.path.join(SILVER_DIR, f)
                meta_content = {}
                try:
                    with open(json_path, 'r') as jf:
                        meta_content = json.load(jf)
                except Exception as e:
                    logger.error(f"Failed to load metadata {f}: {e}")
                    continue
                
                # Get actual image filename from metadata
                image_filename = None
                if 'file_analyzed' in meta_content:
                    image_filename = meta_content['file_analyzed']
                elif 'image_uri' in meta_content:
                    # Extract filename from path like "data/bronze/cat.jpg.jpg"
                    image_uri = meta_content['image_uri']
                    image_filename = os.path.basename(image_uri)
                
                if not image_filename:
                    logger.warning(f"No filename found in metadata {f}")
                    continue
                
                # Verify image exists in bronze
                image_path = os.path.join(BRONZE_DIR, image_filename)
                if not os.path.exists(image_path):
                    logger.warning(f"Image not found: {image_path}")
                    continue

                items.append({
                    "filename": image_filename,
                    "has_metadata": True,
                    "metadata": meta_content
                })
    return {"files": items}

@router.get("/image/{folder}/{filename}")
async def get_image(folder: str, filename: str):
    """Serve image from data folder."""
    if folder not in ["bronze", "silver", "gold"]:
        raise HTTPException(status_code=400, detail="Invalid folder")
    
    path = os.path.join(DATA_DIR, folder, filename)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Image not found")
        
    return FileResponse(path)

@router.post("/gold/deploy")
async def deploy_to_gold(feedback: FeedbackRequest):
    """Move metadata from Silver to Gold after review."""
    try:
        # Get base name (e.g., "cat.jpg.jpg" -> "cat.jpg")
        base_name = os.path.splitext(feedback.filename)[0]
        source_json = os.path.join(SILVER_DIR, f"{base_name}_meta.json")
        dest_json = os.path.join(GOLD_DIR, f"{base_name}_meta.json")
        
        if not os.path.exists(source_json):
             raise HTTPException(status_code=404, detail=f"Metadata not found in Silver: {source_json}")
             
        # Load metadata
        with open(source_json, 'r') as f:
            meta = json.load(f)
        
        # Add feedback
        meta["human_feedback"] = feedback.dict()
        
        # Save to Gold
        with open(dest_json, 'w') as f:
            json.dump(meta, f, indent=2)
            
        # Clean silver
        os.remove(source_json)
        
        # DVC: Sync Gold Layer (Directory tracking)
        try:
            dvc = DVCEngine(cwd=BASE_DIR)
            dvc.track_path("data/gold", context=f"Feedback sync for {feedback.filename}")
        except Exception as e:
            logger.warning(f"DVC Sync failed: {e}")
        
        return {"status": "success", "destination": dest_json}
    except Exception as e:
        logger.error(f"Deploy failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

