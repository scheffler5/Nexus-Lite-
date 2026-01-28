import subprocess
import os
import sys
import json
import hashlib
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any
from src.layer6_governance.key_vault import key_vault

import time

class DVCEngine:
    def __init__(self, cwd: str = "."):
        self.cwd = cwd
        # Use python -m dvc to avoid PATH issues on Windows
        self.dvc_cmd = [sys.executable, "-m", "dvc"]
        self.ensure_structure()

    def log_dvc(self, message: str, level: str = "INFO"):
        """Safe logging to stderr to preserve stdout for MCP JSON communication."""
        timestamp = datetime.now().isoformat()
        log_entry = f"[{timestamp}] [{level}] [DVC] {message}\n"
        sys.stderr.write(log_entry)
        sys.stderr.flush()

    def ensure_structure(self):
        """Ensure the Medallion Architecture folders exist."""
        bases = ["data/bronze", "data/silver", "data/gold", "data/dvc_remote"]
        for base in bases:
            path = Path(self.cwd) / base
            path.mkdir(parents=True, exist_ok=True)
            
        # Ensure Broad Permissions (777 if on Linux/Unix-like system)
        try:
            if os.name != 'nt':
                os.chmod(os.path.join(self.cwd, "data"), 0o777)
        except:
            pass

    def _run_command(self, cmd: List[str], retries: int = 3) -> bool:
        """Run a DVC command safely with retries for locks."""
        for i in range(retries):
            try:
                full_cmd = self.dvc_cmd + cmd
                self.log_dvc(f"Running: {' '.join(full_cmd)} (Attempt {i+1})")
                result = subprocess.run(
                    full_cmd,
                    cwd=self.cwd,
                    capture_output=True,
                    text=True,
                    check=True
                )
                if result.stdout:
                    self.log_dvc(f"Output: {result.stdout.strip()}")
                return True
            except subprocess.CalledProcessError as e:
                if "sqlite3.OperationalError: database is locked" in e.stderr or "DVC is already running" in e.stderr:
                    self.log_dvc(f"DVC Lock detected. Retrying in 2s...", level="WARNING")
                    time.sleep(2)
                    continue
                self.log_dvc(f"Error: {e.stderr}", level="ERROR")
                return False
            except Exception as e:
                self.log_dvc(f"Execution Error: {e}", level="ERROR")
                return False
        return False

    def _calculate_file_hash(self, file_path: str) -> str:
        """Calculate MD5 hash of a file or directory summary."""
        if os.path.isdir(file_path):
             # Simpler summary for directories to avoid heavy hashing every time
             return hashlib.md5(str(os.listdir(file_path)).encode()).hexdigest()
             
        hash_md5 = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()

    def _update_manifest(self, path: str, action: str, context: str = ""):
        """Update the manifest.json "Board Log" for the dataset or directory."""
        p_path = Path(path)
        # If it's a directory, put manifest inside it. If file, put in parent.
        manifest_path = (p_path if p_path.is_dir() else p_path.parent) / "_manifest.json"
        
        entry = {
            "timestamp": datetime.now().isoformat(),
            "target": p_path.name,
            "action": action,
            "hash": self._calculate_file_hash(path) if p_path.exists() else "deleted",
            "context": context
        }

        data = []
        if manifest_path.exists():
            try:
                with open(manifest_path, "r") as f:
                    data = json.load(f)
            except json.JSONDecodeError:
                pass
        
        data.append(entry)
        
        # Keep only last 100 entries
        data = data[-100:]
        
        with open(manifest_path, "w") as f:
            json.dump(data, f, indent=2)
            
        self.log_dvc(f"Manifest updated at {manifest_path}")

    def init(self):
        """Initialize DVC in the current directory."""
        return self._run_command(["init", "--no-scm", "--subdir"])

    def configure_local_remote(self):
        """Configure local filesystem remote for stability."""
        remote_path = os.path.join("data", "dvc_remote")
        cmds = [
            ["remote", "add", "-d", "local_storage", remote_path, "-f"],
            ["config", "cache.type", "copy"],
            ["config", "core.no_scm", "true"]
        ]
        
        success = True
        for cmd in cmds:
            if not self._run_command(cmd):
                success = False
        return success

    def track_path(self, path: str, context: str = "Automated Tracking"):
        """Add a file or directory to DVC, update manifest, and push."""
        if not Path(path).exists():
            self.log_dvc(f"Path not found: {path}", level="ERROR")
            return False

        # 1. Update Manifest
        self._update_manifest(path, "track", context)

        # 2. DVC Add
        if not self._run_command(["add", path]):
            return False

        # 3. DVC Push
        if not self._run_command(["push"]):
            return False
            
        return True

    def track_file(self, file_path: str, context: str = "Automated Tracking"):
        """Legacy compatibility wrapper."""
        return self.track_path(file_path, context)

    def status(self):
        """Check DVC status."""
        return self._run_command(["status"])

if __name__ == "__main__":
    dvc = DVCEngine(cwd=str(Path(__file__).parents[3])) # Project Root
    # dvc.configure_local_remote()
    # dvc.track_path("data/silver", "Syncing silver layer")
