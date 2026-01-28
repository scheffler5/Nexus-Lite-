import os
import time
import shutil
import threading
from typing import List, Dict
from nexus.layer6_governance.audit_manager import audit_manager

LAKE_ROOT = "data/datalake"

class PipelineManager:
    def __init__(self):
        self.active_jobs = {}
        # Ensure zones exist
        for zone in ["bronze", "silver", "gold"]:
            os.makedirs(os.path.join(LAKE_ROOT, zone), exist_ok=True)

    def get_pipelines(self) -> List[Dict]:
        """
        Returns the status of defined pipelines.
        Checking file counts in zones gives a 'Real' buffer status.
        """
        bronze_count = len(os.listdir(os.path.join(LAKE_ROOT, "bronze")))
        silver_count = len(os.listdir(os.path.join(LAKE_ROOT, "silver")))
        
        return [
            {
                "id": "pipe_bz_sv",
                "label": "Bronze → Silver",
                "source": "Bronze",
                "target": "Silver",
                "schedule": "Manual/Trigger",
                "status": "Idle" if "pipe_bz_sv" not in self.active_jobs else "Running",
                "buffer_size": bronze_count,
                "progress": self.active_jobs.get("pipe_bz_sv", 0)
            },
            {
                "id": "pipe_sv_gd",
                "label": "Silver → Gold",
                "source": "Silver",
                "target": "Gold",
                "schedule": "Daily 04:00",
                "status": "Idle" if "pipe_sv_gd" not in self.active_jobs else "Running",
                "buffer_size": silver_count,
                "progress": self.active_jobs.get("pipe_sv_gd", 0)
            }
        ]

    def trigger_pipeline(self, pipeline_id: str):
        if pipeline_id in self.active_jobs:
            raise ValueError("Pipeline already running")
            
        if pipeline_id == "pipe_bz_sv":
            thread = threading.Thread(target=self._run_bronze_to_silver)
            thread.start()
            return {"status": "started", "job_id": pipeline_id}
        else:
            raise NotImplementedError("Only Bronze->Silver is fully implemented in this version")

    def _run_bronze_to_silver(self):
        """
        REAL ETL: Moves files from Bronze to Silver.
        """
        job_id = "pipe_bz_sv"
        self.active_jobs[job_id] = 0
        
        try:
            source_dir = os.path.join(LAKE_ROOT, "bronze")
            target_dir = os.path.join(LAKE_ROOT, "silver")
            
            files = [f for f in os.listdir(source_dir) if os.path.isfile(os.path.join(source_dir, f))]
            total = len(files)
            
            if total == 0:
                audit_manager.log_event("ETL", "Bronze -> Silver started but no files found.", "WARNING")
                time.sleep(1) # Visual feedback
                del self.active_jobs[job_id]
                return

            audit_manager.log_event("ETL", f"Starting ingestion of {total} files from Bronze to Silver.", "INFO")
            
            processed = 0
            for filename in files:
                src = os.path.join(source_dir, filename)
                dst = os.path.join(target_dir, filename)
                
                # Real processing simulation (e.g., validation could go here)
                # For now, just a Move operation
                try:
                    shutil.move(src, dst)
                    processed += 1
                    # Calculate progress %
                    self.active_jobs[job_id] = int((processed / total) * 100)
                    time.sleep(0.5) # Artificial delay just so the user can SEE the bar move (otherwise it's too fast)
                except Exception as e:
                    audit_manager.log_event("ETL", f"Failed to move {filename}: {str(e)}", "ERROR")
            
            audit_manager.log_event("ETL", f"Pipeline completed. {processed}/{total} files processed.", "SUCCESS")
            
        except Exception as e:
            audit_manager.log_event("ETL", f"Critical Pipeline Error: {str(e)}", "CRITICAL")
        finally:
            if job_id in self.active_jobs:
                del self.active_jobs[job_id]

pipeline_manager = PipelineManager()
