import os
from typing import List, Dict
from nexus.layer6_governance.models import BucketStats

DATA_ROOT = "data/datalake"

class BucketManager:
    def __init__(self):
        self.buckets = {
            "training": os.path.join(DATA_ROOT, "training"),
            "telemetry": os.path.join(DATA_ROOT, "telemetry"),
            "logs": os.path.join(DATA_ROOT, "logs")
        }
        self._ensure_buckets()

    def _ensure_buckets(self):
        for path in self.buckets.values():
            os.makedirs(path, exist_ok=True)

    def get_bucket_stats(self) -> List[BucketStats]:
        stats = []
        for name, path in self.buckets.items():
            try:
                # Calculate size and file count
                total_size = 0
                file_count = 0
                for dirpath, _, filenames in os.walk(path):
                    for f in filenames:
                        fp = os.path.join(dirpath, f)
                        total_size += os.path.getsize(fp)
                        file_count += 1
                
                stats.append(BucketStats(
                    name=name,
                    path=path,
                    size_bytes=total_size,
                    file_count=file_count,
                    status="Active"
                ))
            except Exception as e:
                stats.append(BucketStats(
                    name=name,
                    path=path,
                    size_bytes=0,
                    file_count=0,
                    status="Error"
                ))
        return stats

bucket_manager = BucketManager()
