import chromadb
from chromadb.config import Settings
import os
from typing import List, Dict, Any, Optional
from ..interfaces import BaseVectorProvider, MemoryRecord

class ChromaVectorProvider(BaseVectorProvider):
    def __init__(self, host: str, port: int, collection_name: str = "nexus_episodic_memory"):
        print(f"🔌 [ChromaProvider] Connecting to Vector DB at {host}:{port}...")
        try:
            self.client = chromadb.HttpClient(
                host=host, 
                port=str(port),
                settings=Settings(allow_reset=True, anonymized_telemetry=False)
            )
            # Ensure collection exists
            self.collection = self.client.get_or_create_collection(
                name=collection_name,
                metadata={"hnsw:space": "cosine"}
            )
            print(f"✅ [ChromaProvider] Connected to Collection: {collection_name}")
        except Exception as e:
            print(f"❌ [ChromaProvider] Connection Failed: {e}")
            raise e

    async def upsert(self, record: MemoryRecord) -> bool:
        """
        Push data to the Vector DB Container.
        Logic (Masking) already happened in the Hub (Agent Container).
        """
        try:
            self.collection.upsert(
                ids=[record.id],
                embeddings=[record.vector],
                metadatas=[{
                    **record.metadata,
                    "timestamp": record.timestamp,
                    "execution_outcome": str(record.execution_outcome),
                    "source_type": record.source_type,
                    "agent_version": record.agent_version
                }],
                documents=[record.content]
            )
            return True
        except Exception as e:
            print(f"❌ [ChromaProvider] Upsert Error: {e}")
            return False

    async def query(self, vector: List[float], top_k: int = 3, filters: Optional[Dict[str, Any]] = None) -> List[MemoryRecord]:
        """
        Pull data from the Vector DB Container.
        """
        try:
            # Chroma filters syntax
            target_where = filters if filters else {}
            
            results = self.collection.query(
                query_embeddings=[vector],
                n_results=top_k,
                where=target_where
            )
            
            records = []
            if results["ids"] and results["ids"][0]:
                for i, doc_id in enumerate(results["ids"][0]):
                    meta = results["metadatas"][0][i]
                    content = results["documents"][0][i]
                    
                    rec = MemoryRecord(
                        id=doc_id,
                        vector=[], # Optimization: Don't pull vector back unless needed
                        content=content,
                        metadata=meta,
                        execution_outcome=meta.get("execution_outcome"),
                        source_type=meta.get("source_type", "user"),
                        agent_version=meta.get("agent_version", "0.0.0"),
                        timestamp=float(meta.get("timestamp", 0.0))
                    )
                    records.append(rec)
            return records
            
        except Exception as e:
            print(f"❌ [ChromaProvider] Query Error: {e}")
            return []
