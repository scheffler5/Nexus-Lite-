from nexus.layer6_governance.celery_queue import app
import time
import sys

# Import Engines safely
try:
    from nexus.layer1_core.pipelines.log_miner import LogMiner
    from nexus.layer1_core.engines.vision_engine import cv_model
except ImportError:
    pass # Will fail if run outside of context, but Celery worker will have env vars

@app.task(bind=True)
def run_etl_pipeline(self, pipeline_type: str, target: str, batch_id: str):
    """
    Background Task for ETL.
    pipeline_type: 'bronze_silver' or 'silver_gold'
    """
    print(f"⚡ [CELERY] Starting ETL: {pipeline_type} on {target}")
    
    miner = LogMiner()
    
    try:
        if pipeline_type == "bronze_silver":
            miner.run_bronze_to_silver(target, batch_id)
            return f"✅ Bronze->Silver completed for {target}"
        elif pipeline_type == "silver_gold":
            miner.run_silver_to_gold(batch_id)
            return f"✅ Silver->Gold completed for Batch {batch_id}"
            
    except Exception as e:
        return f"❌ ETL Failed: {str(e)}"

@app.task(bind=True)
def run_vision_analysis(self, image_path: str):
    """
    Background Task for Vision.
    """
    print(f"👁️ [CELERY] Analyzing Image: {image_path}")
    
    try:
        result = cv_model.predict(image_path)
        return result
    except Exception as e:
        return {"error": str(e), "status": "ERROR"}

@app.task
def run_finetuning_job(batch_id: str, arch_type: str = "resnet"):
    """
    Background Task for Fine-Tuning AI Models.
    Supports dynamic architecture (ResNet, YOLO, etc.) via Factory.
    """
    print(f"🧠 [CELERY] Starting Fine-Tuning Task | Batch: {batch_id} | Arch: {arch_type}")
    
    try:
        from nexus.layer1_core.engines.factory import ModelFactory
        
        # Determine Trainer Strategy at Runtime
        trainer = ModelFactory.get_trainer(arch_type)
        
        # Execute
        result = trainer.train(batch_id=batch_id)
        
        print(f"✅ [CELERY] Fine-Tuning Complete: {result['status']}")
        return result
        
    except Exception as e:
        print(f"❌ [CELERY] Fine-Tuning Failed: {e}")
        return {"status": "error", "error": str(e)}
