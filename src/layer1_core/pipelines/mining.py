from .log_miner import LogMiner
import time
import os
import glob
from pathlib import Path

class MiningFacade:
    def __init__(self):
        self.miner = LogMiner()
    
    def run_bronze_to_silver(self, uri: str):
        """
        Wrapper for LogMiner.run_bronze_to_silver
        uri: nexus://bronze/filename
        """
        # Parse URI
        filename = uri.split("/")[-1]
        
        # Generate a Batch ID (Time-based)
        batch_id = str(int(time.time()))
        
        # Delegate
        self.miner.run_bronze_to_silver(filename, batch_id)
        return f"Processed {filename} -> Batch {batch_id}"

    def run_silver_to_gold(self):
        """
        Wrapper for LogMiner.run_silver_to_gold.
        Scans for the most recent Silver file to process.
        """
        # Ideally, this should track state. For now, we pick the latest silver file.
        silver_dir = Path("data/silver")
        try:
            list_of_files = glob.glob(str(silver_dir / "logs_batch_*.csv"))
            if not list_of_files:
                return "No Silver data found to process."
            
            latest_file = max(list_of_files, key=os.path.getctime)
            # Extract batch_id from filename: logs_batch_{id}.csv
            filename = os.path.basename(latest_file)
            # logs_batch_123456.csv
            batch_id = filename.replace("logs_batch_", "").replace(".csv", "")
            
            self.miner.run_silver_to_gold(batch_id)
            return f"Processed Batch {batch_id} -> Gold"
        except Exception as e:
            return f"Mining Error: {e}"

miner = MiningFacade()
