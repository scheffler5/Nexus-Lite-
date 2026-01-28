"""
Telemetry Watcher - Tracks analyzed images to prevent re-analysis
"""
import os
import json
import hashlib
from datetime import datetime
from pathlib import Path


class TelemetryWatcher:
    """Tracks which images have been analyzed"""
    
    def __init__(self, telemetry_dir="data/telemetry"):
        self.telemetry_dir = telemetry_dir
        self.log_file = os.path.join(telemetry_dir, "analyzed_images.jsonl")
        
        # Ensure directory exists
        os.makedirs(telemetry_dir, exist_ok=True)
        
        # Cache of analyzed file hashes for fast lookup
        self._analyzed_cache = None
    
    def _compute_hash(self, file_path: str) -> str:
        """Compute MD5 hash of file"""
        if not os.path.exists(file_path):
            return None
        
        md5 = hashlib.md5()
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b""):
                md5.update(chunk)
        return md5.hexdigest()
    
    def _load_cache(self, force=False):
        """Load analyzed files into memory cache"""
        if self._analyzed_cache is not None and not force:
            return
        
        self._analyzed_cache = {}
        
        if not os.path.exists(self.log_file):
            return
        
        with open(self.log_file, 'r') as f:
            for line in f:
                try:
                    entry = json.loads(line.strip())
                    file_hash = entry.get('hash')
                    if file_hash:
                        self._analyzed_cache[file_hash] = entry
                except json.JSONDecodeError:
                    continue

    # ... existing methods log_analysis, is_analyzed, get_analysis_info, get_new_files ...
    # IMPORTANT: Since I cannot replace non-contiguous blocks easily without rewriting, 
    # and I need to update get_new_files calls too if I change signature, I will keep 
    # signature compat but logic internal.
    # Actually, simplest fix is to just set _analyzed_cache = None in get_stats before calling load.

    def log_analysis(self, image_path: str, metadata_path: str, status: str, detections: int):
        """Log analyzed image to telemetry"""
        file_hash = self._compute_hash(image_path)
        
        if not file_hash:
            print(f"   ⚠️ [TELEMETRY] Could not compute hash for {image_path}")
            return
        
        entry = {
            "timestamp": datetime.now().isoformat(),
            "image_path": image_path,
            "metadata_path": metadata_path,
            "status": status,
            "detections": detections,
            "hash": file_hash,
            "filename": os.path.basename(image_path)
        }
        
        # Append to JSONL
        with open(self.log_file, 'a') as f:
            f.write(json.dumps(entry) + '\n')
        
        # Update cache
        if self._analyzed_cache is not None:
            self._analyzed_cache[file_hash] = entry
        
        print(f"   📊 [TELEMETRY] Logged analysis: {os.path.basename(image_path)} (hash: {file_hash[:8]}...)")
    
    def is_analyzed(self, image_path: str) -> bool:
        """Check if image was already analyzed"""
        self._load_cache()
        
        file_hash = self._compute_hash(image_path)
        if not file_hash:
            return False
        
        return file_hash in self._analyzed_cache
    
    def get_analysis_info(self, image_path: str) -> dict:
        """Get analysis info for a file"""
        self._load_cache()
        
        file_hash = self._compute_hash(image_path)
        if not file_hash:
            return None
        
        return self._analyzed_cache.get(file_hash)
    
    def get_new_files(self, file_list: list) -> list:
        """Filter list to only new (unanalyzed) files"""
        self._load_cache()
        
        new_files = []
        for file_path in file_list:
            if not self.is_analyzed(file_path):
                new_files.append(file_path)
        
        return new_files
    
    def get_stats(self) -> dict:
        """Get telemetry statistics"""
        # User requested total count of lines (events), not unique files.
        total_events = 0
        successful_events = 0
        
        if os.path.exists(self.log_file):
            with open(self.log_file, 'r') as f:
                for line in f:
                    try:
                        total_events += 1
                        entry = json.loads(line.strip())
                        if entry.get('status') == 'ANALYZED':
                            successful_events += 1
                    except json.JSONDecodeError:
                        continue
        
        return {
            "total_analyzed": total_events,
            "successful": successful_events,
            "failed": total_events - successful_events
        }


# Global instance
telemetry_watcher = TelemetryWatcher()
