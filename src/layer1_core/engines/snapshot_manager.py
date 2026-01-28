import os
import shutil
from pathlib import Path
from typing import List, Optional
from src.layer1_core.engines.dvc_engine import DVCEngine

class SnapshotManager:
    """
    Manages DVC Snapshots to create 'Scenarios' (e.g., 'Scenario A - Tools', 'Scenario B - Agronomy').
    Works by backing up and restoring .dvc files for the Medallion Architecture layers.
    """
    def __init__(self, base_dir: str = None):
        self.base_dir = base_dir or os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../"))
        self.dvc = DVCEngine(cwd=self.base_dir)
        self.snapshot_dir = os.path.join(self.base_dir, "data", "snapshots")
        self.layers = ["bronze", "silver", "gold", "models"]
        
        os.makedirs(self.snapshot_dir, exist_ok=True)

    def create_snapshot(self, name: str, description: str = ""):
        """Percentage current state as a named snapshot."""
        # Clean name
        safe_name = "".join([c if c.isalnum() else "_" for c in name])
        target_dir = os.path.join(self.snapshot_dir, safe_name)
        
        if os.path.exists(target_dir):
            return {"status": "error", "message": f"Snapshot '{name}' already exists."}
            
        os.makedirs(target_dir)
        
        # 1. Ensure everything is tracked first
        for layer in self.layers:
            self.dvc.track_path(f"data/{layer}", f"Snapshot trigger: {name}")

        # 2. Copy .dvc files to snapshot folder
        saved_layers = []
        for layer in self.layers:
            dvc_file = os.path.join(self.base_dir, "data", f"{layer}.dvc")
            if os.path.exists(dvc_file):
                shutil.copy(dvc_file, target_dir)
                saved_layers.append(layer)
        
        # Save metadata
        with open(os.path.join(target_dir, "info.txt"), "w") as f:
            f.write(f"Name: {name}\nDescription: {description}\nDate: {self.dvc._calculate_file_hash(dvc_file)}" ) # Just a unique ID
            
        return {"status": "success", "message": f"Snapshot '{name}' created with layers: {saved_layers}"}

    def load_snapshot(self, name: str):
        """Restore a named snapshot."""
        safe_name = "".join([c if c.isalnum() else "_" for c in name])
        source_dir = os.path.join(self.snapshot_dir, safe_name)
        
        if not os.path.exists(source_dir):
            return {"status": "error", "message": f"Snapshot '{name}' not found."}

        # 1. Restore .dvc files
        restored_layers = []
        for layer in self.layers:
            src_dvc = os.path.join(source_dir, f"{layer}.dvc")
            if os.path.exists(src_dvc):
                dst_dvc = os.path.join(self.base_dir, "data", f"{layer}.dvc")
                shutil.copy(src_dvc, dst_dvc)
                restored_layers.append(layer)

        # 2. DVC Checkout (Force restoration of data)
        # We need to run explicit checkout
        success = self.dvc._run_command(["checkout", "--force"])
        
        if success:
             return {"status": "success", "message": f"Snapshot '{name}' loaded. Layers restored: {restored_layers}"}
        else:
             return {"status": "error", "message": "Failed to checkout data from DVC."}

    def list_snapshots(self):
        """List available snapshots."""
        if not os.path.exists(self.snapshot_dir):
            return []
        return [d for d in os.listdir(self.snapshot_dir) if os.path.isdir(os.path.join(self.snapshot_dir, d))]

if __name__ == "__main__":
    # Test
    sm = SnapshotManager()
    # print(sm.create_snapshot("initial_state", "Baseline state with fake models"))
    # print(sm.load_snapshot("initial_state"))
