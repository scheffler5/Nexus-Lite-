import json
import math
import asyncio
import os
from typing import List, Dict, Any, Optional
from ..interfaces import BaseVectorProvider, MemoryRecord

try:
    import aiofiles
except ImportError:
    aiofiles = None


class LocalJSONLProvider(BaseVectorProvider):
    def __init__(self, file_path: str = "agent_memory.jsonl"):
        self.file_path = file_path
        self._lock = asyncio.Lock() # Ensure strict serial writes
        self._index: List[MemoryRecord] = []
        self._loaded = False

    async def _load_index(self):
        """Loads the entire JSONL into memory at startup (Lazy loading)."""
        if self._loaded:
            return
            
        self._index = []
        if not os.path.exists(self.file_path):
            self._loaded = True
            return

        if aiofiles is None:
            raise ImportError("Checking for 'aiofiles': Package not found. Install it to use LocalJSONLProvider.")

        # Scalability Warning
        file_size = os.path.getsize(self.file_path)
        if file_size > 10 * 1024 * 1024:  # 10MB
            print(f"⚠️ [LocalJSONLProvider] Warning: Memory file is large ({file_size/1024/1024:.2f} MB). This provider loads everything into RAM. Consider migrating to ChromaDB.")

        async with aiofiles.open(self.file_path, mode='r') as f:
            async for line in f:
                if not line.strip(): continue
                try:
                    data = json.loads(line)
                    record = MemoryRecord(
                        id=data.get("id"),
                        vector=data.get("vector"),
                        metadata=data.get("metadata", {}),
                        content=data.get("content"),
                        execution_outcome=data.get("execution_outcome"),
                        source_type=data.get("source_type", "user"),
                        agent_version=data.get("agent_version", "0.0.0"),
                        timestamp=data.get("timestamp", 0.0)
                    )
                    self._index.append(record)
                except (json.JSONDecodeError, Exception) as e:
                    print(f"[{self.__class__.__name__}] Warning: Corrupted memory line ignored: {e}")
                    continue
        self._loaded = True

    def _normalize(self, v: List[float]) -> List[float]:
        norm = math.sqrt(sum(x * x for x in v))
        if norm == 0: return v
        return [x / norm for x in v]

    async def upsert(self, record: MemoryRecord) -> bool:
        if not self._loaded: await self._load_index()

        # 1. Normalize Vector
        record.vector = self._normalize(record.vector)

        # 2. Update In-Memory Index
        existing_idx = next((i for i, r in enumerate(self._index) if r.id == record.id), -1)
        if existing_idx >= 0:
            self._index[existing_idx] = record
        else:
            self._index.append(record)

        # 3. Persist to Disk
        data = {
            "id": record.id,
            "vector": record.vector,
            "metadata": record.metadata,
            "content": record.content,
            "execution_outcome": record.execution_outcome,
            "source_type": record.source_type,
            "agent_version": record.agent_version,
            "timestamp": record.timestamp
        }
        
        async with self._lock:
            if aiofiles is None:
                raise ImportError("Checking for 'aiofiles': Package not found. Install it to use LocalJSONLProvider.")
                
            async with aiofiles.open(self.file_path, mode='a') as f:
                await f.write(json.dumps(data) + "\n")
                await f.flush() 
                os.fsync(f.fileno()) 
        return True

    async def query(self, vector: List[float], top_k: int = 3, filters: Optional[Dict[str, Any]] = None) -> List[MemoryRecord]:
        if not self._loaded: await self._load_index()

        query_vector = self._normalize(vector)
        results = []

        for item in self._index:
            # Apply filters
            if filters:
                match = True
                for key, value in filters.items():
                    # Check top-level attr
                    if hasattr(item, key):
                        if getattr(item, key) != value:
                            match = False; break
                    # Check metadata
                    elif item.metadata.get(key) != value:
                        match = False; break
                if not match: continue

            # Cosine Sim
            sim = sum(a * b for a, b in zip(query_vector, item.vector))
            results.append((sim, item))

        results.sort(key=lambda x: x[0], reverse=True)
        return [r[1] for r in results[:top_k]]
