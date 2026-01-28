# 🔌 Layer 2: Model Context Protocol (MCP) Gateway

Layer 2 is the **Standardized Interface** of Nexus. It decouples the AI Agents (Layer 3) from the Core Engines (Layer 1). By using the **Model Context Protocol**, any MCP-compliant client (Claude Desktop, Cursor, Custom Agents) can connect to this gateway and wield the full power of the Nexus Swarm.

---

## 🏗️ Architecture

The MCP Gateway is built on **FastMCP** (a high-performance Asyncio server) and features a unique **Interceptor Middleware** architecture that enforces security and stability before any tool is executed.

```
src/layer2_mcp/
├── server.py              # The FastMCP Server Entrypoint
├── context.py             # Dependency Injection & Lazy Loading
├── security/              # The "Firewall" Logic
│   ├── middleware.py      # Decorator @nexus_interceptor
│   ├── waf.py             # Input Inspection
│   └── redactor.py        # Output Sanitization
└── tools/                 # Domain Specific Capabilities
    ├── ai.py              # Vision & Audio Wrappers
    ├── filesystem.py      # Safe Data Lake Access
    └── pipelines.py       # ETL Triggers
```

---

## 🛡️ The Security Interceptor (`@nexus_interceptor`)

Nexus implements a defense-in-depth strategy. Every tool call must pass through the `middleware.py` gauntlet:

1.  **Identity Verification**: Checks the `NEXUS_ROLE` (Engineering, Viewer, Admin).
2.  **WAF (Web Application Firewall)**:
    *   Inspects arguments for Injection Attacks (SQLi, Command Injection).
    *   Example: Blocks inputs containing `; DROP TABLE` or `rm -rf`.
3.  **RBAC (Role Based Access Control)**:
    *   Verifies if `user_role` has permission to execute `tool_name`.
    *   *Example*: A "Viewer" cannot call `run_pipeline_silver_gold`.
4.  **Smart Caching**:
    *   Hashes inputs (MD5). If the result is in Redis/SQLite, returns immediately.
    *   *Bypass*: Real-time tools (`list_files`, `analyze_image`) explicitly bypass cache.
5.  **PII Redaction (The Mask)**:
    *   Scans **Output** for sensitive data (Emails, API Keys, AWS Secrets).
    *   Replaces matches with `<REDACTED_SECRET>`.

---

## 🧠 Context Injection (`context.py`)

To ensure millisecond-level startup times ("Cold Start"), the Gateway uses **Lazy Loading**.

*   **Problem**: Importing `PyTorch`, `ChromaDB`, and `Pandas` takes ~5 seconds.
*   **Solution**: The `NexusContext` class uses Python descriptors (`@property`).
    *   The `VisionEngine` is only imported/loaded *the first time* a user asks for image analysis.
    *   The `LogMiner` is only loaded when an ETL job runs.
*   **Result**: The MCP Server boots in `< 200ms`.

```python
# context.py snippet
@property
def cv_model(self):
    if self._cv_model is None:
        from src.layer1_core.engines.vision_engine import cv_model
        self._cv_model = cv_model
    return self._cv_model
```

---

## 🛠️ Tool Catalog

The Gateway exposes the following capabilities:

### **📂 Filesystem Tools**
*   `list_lake_files(zone)`: Safely lists Bronze/Silver/Gold directories.
*   `read_resource(uri)`: specific `nexus://` protocol reader.

### **👁️ AI & Vision**
*   `analyze_image_defects(image_uri)`: The "eyes" of the swarm.
*   `query_external_llm(prompt)`: Fallback to OpenAI/Anthropic.

### **🏭 Pipelines (ETL)**
*   `run_bronze_to_silver(file)`: Triggers metadata extraction.
*   `run_silver_to_gold(file)`: Triggers automatic promotion logic.

### **🔬 Knowledge (RAG)**
*   `query_knowledge_base(query)`: Searches Layer 1 Vector DB.
*   `ingest_documents(path)`: Feeds new PDFs into the brain.

---

## 🚀 How to Connect

The server runs on `http://localhost:8000` (via SSE).

**Usage in Claude Desktop config:**
```json
{
  "mcpServers": {
    "nexus-gateway": {
      "command": "python",
      "args": ["src/layer2_mcp/server.py"]
    }
  }
}
```

---
*Docs Version: 2.1.0 | Protocol: FastMCP SSE*
