from .interfaces import MemoryRecord
from .hub import MemoryHub
from .providers.jsonl import LocalJSONLProvider
from .embedders import MockEmbeddingProvider, OllamaEmbeddingProvider
from src.layer6_governance.key_vault import key_vault
import os

_hub_instance = None

def get_memory_hub() -> MemoryHub:
    """
    Factory pattern to get the singleton Memory Hub.
    1. Check if ChromaDB is configured (Prod/Docker).
    2. Fallback to LocalJSONL (Lite/Dev).
    """
    global _hub_instance
    if _hub_instance:
        return _hub_instance
    
    # 1. Embedder selection
    # TRY OLLAMA FIRST (Real Memory)
    try:
        # Check if Ollama is reachable (simple heuristic or just instantiate)
        # We assume if it's in the code, we try it.
        embedder = OllamaEmbeddingProvider()
    except:
        print("⚠️ [Memory] Ollama Embedder failed to init. Using Mock.")
        embedder = MockEmbeddingProvider()
        
    # 2. Provider Selection
    chroma_host = key_vault.get_secret("CHROMA_SERVER_HOST")
    
    if chroma_host and chroma_host != "nexus-vector-db": # Ensure not just default string if resolving inside same network
        # But wait, inside docker "nexus-vector-db" IS the host.
        # If running from host machine, it should be "localhost".
        # We need a way to distinguishing context.
        pass

    # Simplified Logic: If CHROMA_SERVER_PORT is set, try it.
    # Note: Running from HOST trying to hit Container mapped port 8000.
    
    # Let's try to grab config, if fails, fallback.
    try:
        if os.environ.get("USE_CHROMA_DB") == "TRUE" or chroma_host:
            from .providers.chroma import ChromaVectorProvider
            # Determine correct host (localhost if outside docker, container_name if inside)
            # For this test on HOST, we might need to force localhost if Env says container name
            # But let's respect the env var.
            host = chroma_host if chroma_host else "localhost"
            port = int(key_vault.get_secret("CHROMA_SERVER_PORT", "8000"))
            
            provider = ChromaVectorProvider(host=host, port=port)
            print("🧠 [Memory] Production RAG Hub Initialized (ChromaDB)")
            _hub_instance = MemoryHub(provider, embedder)
            return _hub_instance
    except Exception as e:
        print(f"⚠️ [Memory] Failed to connect to Chroma ({e}). Falling back to Local.")

    # Fallback Default (Lite)
    provider = LocalJSONLProvider()
    
    # Determinando caminho do cache persistente
    try:
        current_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.abspath(os.path.join(current_dir, "../../../"))
        cache_path = os.path.join(project_root, "data", "embeddings_cache.db")
    except:
        cache_path = None

    _hub_instance = MemoryHub(provider, embedder, cache_path=cache_path)
    print(f"🧠 [Memory] Local RAG Hub Initialized (JSONL + {type(embedder).__name__})")
    return _hub_instance
