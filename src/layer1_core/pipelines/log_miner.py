import pandas as pd
import re
import os
import sys
from pathlib import Path
from src.layer1_core.engines.dvc_engine import DVCEngine
# from nexus.settings import settings # Optional if needed

class LogMiner:
    def __init__(self):
        self.dvc = DVCEngine()

    def _read_file_robust(self, file_path: str) -> str:
        """Tries to read a file with multiple encodings."""
        encodings = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
        for enc in encodings:
            try:
                with open(file_path, 'r', encoding=enc) as f:
                    return f.read()
            except UnicodeDecodeError:
                continue
        raise ValueError(f"Could not read file {file_path} with any supported encoding.")

    def run_bronze_to_silver(self, file_name: str, batch_id: str):
        """
        ETL: Raw Text (Bronze) -> Structured CSV (Silver)
        Parses logs in format: [TIMESTAMP] LEVEL MESSAGE
        """
        bronze_path = f"data/bronze/{file_name}"
        silver_path = f"data/silver/logs_batch_{batch_id}.csv"
        
        self.dvc.log_dvc(f"Starting Bronze -> Silver for {file_name}")
        
        try:
            raw_text = self._read_file_robust(bronze_path)
            
            data = []
            # Simple Regex Parser (Customize as needed)
            # Expecting: 2023-10-27 10:00:00 INFO System started
            pattern = re.compile(r'(\d{4}-\d{2}-\d{2}\s\d{2}:\d{2}:\d{2})\s+(\w+)\s+(.*)')
            
            for line in raw_text.splitlines():
                match = pattern.search(line)
                if match:
                    data.append({
                        "event_timestamp": match.group(1),
                        "log_level": match.group(2),
                        "message": match.group(3)
                    })
            
            if not data:
                self.dvc.log_dvc("No valid log lines found.", level="WARNING")
                return
                
            df = pd.DataFrame(data)
            df.to_csv(silver_path, index=False)
            
            self.dvc.track_file(silver_path, context=f"Processed from {file_name}")
            self.dvc.log_dvc(f"Silver dataset created: {silver_path}")
            
        except Exception as e:
            self.dvc.log_dvc(f"ETL Failed: {e}", level="ERROR")

    def run_silver_to_gold(self, batch_id: str):
        """
        ETL: Structured CSV (Silver) -> Aggregated KPI (Gold)
        Counts logs per day and level.
        """
        silver_path = f"data/silver/logs_batch_{batch_id}.csv"
        gold_path = "data/gold/kpi_logs_diario.csv"
        
        self.dvc.log_dvc(f"Starting Silver -> Gold for Batch {batch_id}")
        
        try:
            if not os.path.exists(silver_path):
                 self.dvc.log_dvc(f"Silver file not found: {silver_path}", level="ERROR")
                 return

            df = pd.read_csv(silver_path)
            
            # Convert timestamp to datetime and extract date
            df['event_timestamp'] = pd.to_datetime(df['event_timestamp'])
            df['date'] = df['event_timestamp'].dt.date
            
            # Aggregation
            kpi_df = df.groupby(['date', 'log_level']).size().reset_index(name='count')
            
            # Save (Append or Overwrite - here generating a new file for simplicity/KPI)
            # Ideally we might merge with existing Gold data.
            kpi_df.to_csv(gold_path, index=False)
            
            self.dvc.track_file(gold_path, context=f"KPI Updated from Batch {batch_id}")
            self.dvc.log_dvc(f"Gold KPI updated: {gold_path}")
            
        except Exception as e:
             self.dvc.log_dvc(f"KPI Generation Failed: {e}", level="ERROR")

if __name__ == "__main__":
    miner = LogMiner()
    # Test Run
    # miner.run_bronze_to_silver("server_log_raw.txt", "001")
    # miner.run_silver_to_gold("001")
