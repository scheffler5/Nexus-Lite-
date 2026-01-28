from typing import List
import random
from .interfaces import BaseEmbeddingProvider

class MockEmbeddingProvider(BaseEmbeddingProvider):
    def __init__(self, dim: int = 384):
        self.dim = dim

    async def embed(self, text: str) -> List[float]:
        # Deterministic pseudo-random vector based on text hash
        # This ensures same text = same vector even in mock mode
        seed = sum(ord(c) for c in text)
        rng = random.Random(seed)
        return [rng.uniform(-1, 1) for _ in range(self.dim)]

import httpx
from typing import List

class OllamaEmbeddingProvider(BaseEmbeddingProvider):
    def __init__(self, base_url: str = "http://nexus-ollama:11434", model: str = "llama3.2"):
        self.base_url = base_url
        self.model = model

    async def embed(self, text: str) -> List[float]:
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/api/embeddings",
                    json={"model": self.model, "prompt": text},
                    timeout=30.0
                )
                if response.status_code == 200:
                    return response.json().get("embedding", [])
                else:
                    print(f"⚠️ [OllamaEmbedding] Error {response.status_code}: {response.text}")
                    return []
        except Exception as e:
            # Fallback for localhost if running outside docker but config points to container
            if "nexus-ollama" in self.base_url:
                try:
                    # Retry with localhost
                    local_url = self.base_url.replace("nexus-ollama", "localhost")
                    async with httpx.AsyncClient() as client:
                        response = await client.post(
                            f"{local_url}/api/embeddings",
                            json={"model": self.model, "prompt": text},
                            timeout=10.0
                        )
                        if response.status_code == 200:
                            return response.json().get("embedding", [])
                except:
                    pass
            print(f"⚠️ [OllamaEmbedding] Connection Failed: {e}")
            return []
