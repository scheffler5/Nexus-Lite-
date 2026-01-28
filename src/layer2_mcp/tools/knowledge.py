import os
import json
from src.layer2_mcp.context import ctx
from src.layer2_mcp.security.middleware import nexus_interceptor

@nexus_interceptor("query_knowledge_base")
def query_knowledge_base(query: str) -> str:
    """Semantic Search in the Vector Database (Long Term Memory)."""
    if not ctx.rag_engine:
        return json.dumps({"error": "RAG Engine Offline"})
    
    results = ctx.rag_engine.query(query)
    return json.dumps({"results": results}, indent=2)

@nexus_interceptor("ingest_documents")
def ingest_documents(file_path: str) -> str:
    """Reads a text file and adds it to the Knowledge Base."""
    if not ctx.rag_engine:
        return json.dumps({"error": "RAG Engine Offline"})
    
    # Resolve Path
    real_path = ctx.resolver.parse_uri(file_path) if ctx.resolver and "nexus://" in file_path else file_path
    
    if not os.path.exists(real_path):
        return json.dumps({"error": "File not found"})
        
    try:
        with open(real_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
            
        chunks = ctx.rag_engine.ingest_text(os.path.basename(real_path), content)
        return json.dumps({"status": "success", "chunks_ingested": chunks})
    except Exception as e:
        return json.dumps({"error": str(e)})


