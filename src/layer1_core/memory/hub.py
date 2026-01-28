from typing import List, Dict, Any, Optional
import time
import sqlite3
import json
import hashlib
import os
from .interfaces import BaseVectorProvider, BaseEmbeddingProvider, MemoryRecord
from .sanitizer import MemorySanitizer

class PersistentEmbeddingCache:
    """
    Simple SQLite-based cache for embeddings.
    Good for: Local development, single-process agents.
    Not Scalable: Avoid for high-concurrency or distributed deployments (file locking).
    """
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        # Garante que a pasta data/ existe
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS embeddings (
                    key_hash TEXT PRIMARY KEY,
                    vector TEXT,
                    original_text TEXT
                )
            """)
            conn.commit()

    def get(self, text: str) -> Optional[List[float]]:
        key_hash = hashlib.md5(text.encode()).hexdigest()
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute("SELECT vector FROM embeddings WHERE key_hash = ?", (key_hash,)).fetchone()
            return json.loads(row[0]) if row else None

    def set(self, text: str, vector: List[float]):
        key_hash = hashlib.md5(text.encode()).hexdigest()
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO embeddings (key_hash, vector, original_text) VALUES (?, ?, ?)",
                (key_hash, json.dumps(vector), text)
            )
            conn.commit()

class MemoryHub:
    def __init__(self, provider: BaseVectorProvider, embedder: BaseEmbeddingProvider, cache_path: Optional[str] = None):
        self.provider = provider
        self.embedder = embedder
        
        if cache_path:
            self.persistent_cache = PersistentEmbeddingCache(cache_path)
            print(f"🧠 [Memory] Persistent Cache Active (MD5): {cache_path}")
        else:
            self.persistent_cache: Optional[PersistentEmbeddingCache] = None

    async def remember(self, text: str, metadata: Dict[str, Any], outcome: str | None = None, source_type: str = "user", agent_version: str = "0.0.0"):
        """The 'Learn' process: Mask -> Embed -> Save."""
        # 1. Privacy First
        clean_text = MemorySanitizer.mask_sensitive_data(text)
        
        # 2. Embedding Cache Check
        vector = None
        
        # Check Persistent Cache
        if self.persistent_cache:
            vector = self.persistent_cache.get(clean_text)
        
        # Compute if missing
        if vector is None:
            vector = await self.embedder.embed(clean_text)
            
            # Save to Cache
            if self.persistent_cache:
                self.persistent_cache.set(clean_text, vector)
                print(f"🧠 [MemoryHub] New embedding cached: {clean_text[:20]}...")
        
        # 3. Create Record and Persist
        record = MemoryRecord(
            id=metadata.get("run_id", f"gen_{time.time()}"),
            vector=vector,
            metadata=metadata,
            content=clean_text,
            execution_outcome=outcome,
            source_type=source_type,
            agent_version=agent_version,
            timestamp=time.time()
        )
        return await self.provider.upsert(record)

    async def recall(self, query: str, top_k: int = 3, filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """The 'Recall' process: Search similar memories."""
        query_vector = await self.embedder.embed(query)
        results = await self.provider.query(query_vector, top_k=top_k, filters=filters or {})
        
        # Return relevant content, metadata, and outcome
        return [{
            "content": r.content, 
            "meta": r.metadata, 
            "outcome": r.execution_outcome,
            "timestamp": r.timestamp
        } for r in results]
