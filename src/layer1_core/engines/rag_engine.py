import os
import uuid
import sys

# --- SAFE IMPORTS ---
try:
    import chromadb
    from sentence_transformers import SentenceTransformer
    RAG_AVAILABLE = True
except ImportError:
    RAG_AVAILABLE = False
    print("⚠️ RAG Engine: ChromaDB/SentenceTransformer not installed. Knowledge Base is OFFLINE.")

class RagEngine:
    def __init__(self, persistence_path="./nexus_vector_db"):
        self.client = None
        self.collection = None
        self.model = None
        self.enabled = RAG_AVAILABLE
        
        if self.enabled:
            try:
                # Configuration for Remote vs Local
                chroma_host = os.environ.get("CHROMA_SERVER_HOST")
                chroma_port = os.environ.get("CHROMA_SERVER_PORT", "8000")

                if chroma_host:
                    print(f"🧠 RAG Engine: Connecting to ChromaDB Server at {chroma_host}:{chroma_port}")
                    self.client = chromadb.HttpClient(host=chroma_host, port=int(chroma_port))
                else:
                    print(f"🧠 RAG Engine: Using Local Persistence at {persistence_path}")
                    self.client = chromadb.PersistentClient(path=persistence_path)
                
                # Retrieve or Create Collection
                self.collection = self.client.get_or_create_collection(name="nexus_knowledge")
                
                # Load Embedding Model (MiniLM is fast and good)
                print("🧠 RAG Engine: Loading Embedding Model...")
                self.model = SentenceTransformer('all-MiniLM-L6-v2')
                print("✅ RAG Engine: ONLINE")
            except Exception as e:
                print(f"❌ RAG Engine Init Failed: {e}")
                self.enabled = False

    def ingest_text(self, document_id: str, text: str, metadata: dict = None):
        """Chunk text and store embeddings."""
        if not self.enabled or not self.collection: return False
        
        # Simple Chunking (Paragraph based or fixed size)
        chunks = [c.strip() for c in text.split('\n\n') if c.strip()]
        
        ids = []
        embeddings = []
        metadatas = []
        documents = []
        
        for i, chunk in enumerate(chunks):
            chunk_id = f"{document_id}_part_{i}"
            embedding = self.model.encode(chunk).tolist()
            
            ids.append(chunk_id)
            embeddings.append(embedding)
            documents.append(chunk)
            metadatas.append(metadata or {"source": document_id})
            
        if ids:
            self.collection.add(
                ids=ids,
                embeddings=embeddings,
                metadatas=metadatas,
                documents=documents
            )
            return len(ids)
        return 0

    def query(self, query_text: str, n_results: int = 3):
        """Semantic Search."""
        if not self.enabled or not self.collection: 
            return ["RAG Engine Unavailable."]
            
        query_embedding = self.model.encode(query_text).tolist()
        
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results
        )
        
        # Chroma returns list of lists (batch support)
        return results['documents'][0] if results['documents'] else []

    def delete_document(self, document_id: str):
        """Deletes all chunks associated with a document ID."""
        if not self.enabled or not self.collection: return False
        
        self.collection.delete(where={"source": document_id})
        return True

rag = RagEngine()
