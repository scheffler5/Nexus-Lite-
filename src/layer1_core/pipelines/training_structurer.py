import pandas as pd
import json
import os
import shutil
from datetime import datetime
from src.layer1_core.engines.dvc_engine import DVCEngine

from pydantic import BaseModel, Field, model_validator
from typing import List, Dict, Any, Optional

class IngestionVerdict(BaseModel):
    confidence: float
    suitability_score: float
    top_5: List[Dict[str, Any]]
    detection_count: int
    promotion_status: str = "REJECT"

    @model_validator(mode='after')
    def calculate_promotion_level(self) -> 'IngestionVerdict':
        # 1. Stability Gap Calculation (Top 1 vs Top 2)
        top_1 = self.top_5[0].get('confidence', 0) if self.top_5 else 0
        top_2 = self.top_5[1].get('confidence', 0) if len(self.top_5) > 1 else 0
        gap = top_1 - top_2

        # 2. Multi-Variable Decision Logic
        # GOLD Rules: High confidence (>92%), Stable (>0.8 gap), Suitable (>0.8), and valid detection
        if (self.confidence > 0.92 and 
            self.suitability_score >= 0.8 and 
            gap > 0.8 and 
            self.detection_count > 0):
            self.promotion_status = "GOLD"
            
        # SILVER Rules: Buffer for human review (70% - 92% confidence or decent suitability)
        elif self.confidence > 0.70 or self.suitability_score > 0.6:
            self.promotion_status = "SILVER"
        
        else:
            self.promotion_status = "REJECT"
            
        return self

class TrainingStructurer:
    def __init__(self):
        self.dvc = DVCEngine()

    def transform_logs_to_finetune(self, batch_id: str):
        """
        Creates a JSONL dataset for LLM Fine-Tuning (Alpaca/Instruction Format).
        Source: Silver Logs
        Target: Gold Dataset
        """
        silver_path = f"data/silver/logs_batch_{batch_id}.csv"
        gold_dataset_path = "data/gold/dataset_treino_anomalia.jsonl"
        
        self.dvc.log_dvc(f"Starting Fine-Tune Structuring for Batch {batch_id}")
        
        try:
             if not os.path.exists(silver_path):
                 self.dvc.log_dvc(f"Silver file not found: {silver_path}", level="ERROR")
                 return
            
             df = pd.read_csv(silver_path)
             
             with open(gold_dataset_path, "w", encoding="utf-8") as f:
                 for _, row in df.iterrows():
                     # Constructing the Instruction Object
                     instruction_obj = {
                         "instruction": "Analise o log do sistema e classifique a severidade.",
                         "input": f"[{row['event_timestamp']}] {row['message']}",
                         "output": row['log_level']
                     }
                     
                     # Write line-delimited JSON
                     f.write(json.dumps(instruction_obj, ensure_ascii=False) + "\n")
            
             self.dvc.track_file(gold_dataset_path, context="Generated Fine-Tune Dataset")
             self.dvc.log_dvc(f"Fine-Tune Dataset created: {gold_dataset_path}")

        except Exception as e:
            self.dvc.log_dvc(f"Structuring Failed: {e}", level="ERROR")

    def promote_to_gold(self, image_uri: str, silver_meta_path: str, target_zone: str = "feedback"):
        """
        Robustly promotes a sample to the Gold Layer.
        Moves image and metadata into a timestamped directory within the target zone.
        target_zone: 'automatic' (direct tuning) or 'feedback' (human review)
        """
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = os.path.basename(image_uri).split('.')[0]
            folder_name = f"{timestamp}_{filename}"
            
            # Map zone to directory
            base_dir = "data/gold/automatic" if target_zone == "automatic" else "data/gold/feedback"
            gold_dir = os.path.join(base_dir, folder_name)
            
            os.makedirs(gold_dir, exist_ok=True)
            
            # 1. Copy Image
            if os.path.exists(image_uri):
                dest_image = os.path.join(gold_dir, os.path.basename(image_uri))
                shutil.copy2(image_uri, dest_image)
            
            # 2. Copy/Update Metadata
            dest_meta = os.path.join(gold_dir, "metadata.json")
            if os.path.exists(silver_meta_path):
                shutil.copy2(silver_meta_path, dest_meta)
            else:
                # Create base meta if silver not found
                with open(dest_meta, 'w') as f:
                    json.dump({"image_uri": image_uri, "source": "promoted_without_silver"}, f, indent=2)
                
            self.dvc.log_dvc(f"Sample promoted to Gold ({target_zone}): {gold_dir}")
            return gold_dir
            
        except Exception as e:
            self.dvc.log_dvc(f"Promotion to Gold Failed: {e}", level="ERROR")
            raise

if __name__ == "__main__":
    structurer = TrainingStructurer()

    # structurer.transform_logs_to_finetune("001")
