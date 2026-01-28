import os
import json
from src.layer2_mcp.context import ctx
from src.layer2_mcp.security.middleware import nexus_interceptor

@nexus_interceptor("run_pipeline_bronze_silver")
def run_pipeline_bronze_silver(filename: str, batch_id: str) -> str:
    """Triggers the Bronze -> Silver ETL process using ETLPipeline."""
    try:
        from src.layer3_swarm.agents.etl.tools.pipeline import ETLPipeline
        
        # 1. Resolve paths
        clean_name = filename.replace("nexus://bronze/", "").replace("nexus://", "")
        
        source_path = os.path.join(ctx.data_path, "lake", "bronze", clean_name)
        target_path = os.path.join(ctx.data_path, "lake", "silver", clean_name)
        
        if not os.path.exists(source_path):
             return json.dumps({"error": f"Source file not found: {source_path}"})

        # 2. Configure Pipeline
        pipeline = ETLPipeline(batch_id)
        
        # 3. Define Transformations
        transformations = [
            {'type': 'clean_nulls', 'args': {'strategy': 'drop'}},
            {'type': 'remove_duplicates', 'args': {}},
        ]
        
        # 4. Execute
        report = pipeline.execute(
            source_path=source_path,
            target_path=target_path,
            transformations=transformations,
            with_manifest=True
        )
        
        return json.dumps({"status": "success", "pipeline": "Bronze->Silver", "report": report})
        
    except Exception as e:
        return json.dumps({"status": "error", "details": str(e)})

@nexus_interceptor("run_pipeline_silver_gold")
def run_pipeline_silver_gold(filename: str, batch_id: str) -> str:
    """Triggers the Silver -> Gold ETL process (Aggregation) using ETLPipeline."""
    try:
        from src.layer3_swarm.agents.etl.tools.pipeline import ETLPipeline
        
        clean_name = filename.replace("nexus://silver/", "").replace("nexus://", "")
        source_path = os.path.join(ctx.data_path, "lake", "silver", clean_name)
        target_path = os.path.join(ctx.data_path, "lake", "gold", clean_name)
        
        if not os.path.exists(source_path):
             return json.dumps({"error": f"Silver file not found: {source_path}"})

        pipeline = ETLPipeline(batch_id)
        transformations = []
        
        report = pipeline.execute(
            source_path=source_path,
            target_path=target_path,
            transformations=transformations,
            with_manifest=True
        )
        
        return json.dumps({"status": "success", "pipeline": "Silver->Gold", "report": report})
        
    except Exception as e:
        return json.dumps({"status": "error", "details": str(e)})

@nexus_interceptor("build_training_dataset")
def build_training_dataset(batch_id: str) -> str:
    """Triggers the creation of Fine-Tuning datasets."""
    if not ctx.structurer: return json.dumps({"error": "Structurer offline"})
    try:
        ctx.structurer.transform_logs_to_finetune(batch_id)
        return json.dumps({"status": "success", "pipeline": "TrainingBuilder"})
    except Exception as e:
        return json.dumps({"status": "error", "details": str(e)})

@nexus_interceptor("run_bronze_to_silver")
def run_bronze_to_silver(file_name: str, batch_id: str) -> str:
    """Alias for run_pipeline_bronze_silver."""
    return run_pipeline_bronze_silver(file_name, batch_id)

@nexus_interceptor("run_silver_to_gold")
def run_silver_to_gold(filename: str, batch_id: str) -> str:
    """Alias for run_pipeline_silver_gold."""
    return run_pipeline_silver_gold(filename, batch_id)

@nexus_interceptor("submit_background_job")
def submit_background_job(task_name: str, **kwargs) -> str:
    """Submits a task to the Async Queue (Celery)."""
    try:
        from src.layer6_governance.celery_queue import app
        if os.environ.get("CELERY_EAGER_MODE") == "True":
             app.conf.task_always_eager = True
        
        from src.layer3_swarm import tasks
        
        if task_name == "etl_pipeline":
            job = tasks.run_etl_pipeline.delay(**kwargs)
            return json.dumps({"status": "queued", "job_id": str(job.id), "task": "etl_pipeline"})
            
        elif task_name == "vision_analysis":
            job = tasks.run_vision_analysis.delay(**kwargs)
            return json.dumps({"status": "queued", "job_id": str(job.id), "task": "vision_analysis"})

        elif task_name == "trigger_finetuning":
            job = tasks.run_finetuning_job.delay(**kwargs)
            return json.dumps({"status": "queued", "job_id": str(job.id), "task": "finetuning"})
            
        return json.dumps({"error": f"Unknown task: {task_name}"})
        
    except ImportError:
        return json.dumps({"error": "Celery App or Tasks not found"})
    except Exception as e:
        return json.dumps({"error": str(e)})
