# 🗄️ Database Architecture: The Hybrid Memory System

Nexus Swarm 3.0 moves beyond simple database storage to implement a **Cognitive Memory Architecture**. Instead of a single monolithic database, it distributes state across specialized storage engines optimized for specific cognitive functions: **Recall (Vector)**, **Speed (Cache)**, and **Audit (Logs)**.

---

## 🏗️ high-Level Topology

| Storage Layer | Technology | Location | Purpose |
| :--- | :--- | :--- | :--- |
| **Semantic (LTM)** | **ChromaDB** | `nexus_vector_db/` | Long-Term Memory (Knowledge Base). Stores embeddings of documents and "Gold" insights. |
| **Episodic (STM)** | **ChromaDB** | `nexus_memory_db/` | Short-Term Memory. Stores recent agent interactions and "stream of consciousness". |
| **Speed (L1)** | **SQLite** | `data/embeddings_cache.db` | High-performance cache. Prevents re-calculation of embeddings for known text. |
| **Audit (Logs)** | **JSONL** | `data/telemetry/` | Append-only logs for Telemetry, Billing, and replayability. |

---

## 🧠 1. The Vector Layer (ChromaDB)
*The system's "Hippocampus" - Responsible for semantic retrieval.*

Nexus runs **two distinct instances** of ChromaDB to separate general knowledge from agent experience.

### A. Knowledge Base (`nexus_vector_db`)
This DB stores "World Knowledge".
*   **Content**: PDF chunks, Documentation, and Silver/Gold insights from the Data Lake.
*   **Embedding Model**: `all-MiniLM-L6-v2` (Local, fast, 384 dimensions).
*   **Usage**: When an agent asks "How do I process this defect?", it queries this DB.

### B. Episodic Memory (`nexus_memory_db`)
This DB stores "Self Usage History".
*   **Content**: Logs of past actions, successful tool calls, and user corrections.
*   **Function**: Enables **few-shot learning**. Before executing a `Vision Tool`, the agent queries this DB: *"Have I seen a similar image before? What did the human say about it?"*
*   **Persistence**: Survives container restarts, giving the swarm "Personal Continuity".

---

## ⚡ 2. The Caching Layer (SQLite)
*The "Reflex System" - Responsible for sub-millisecond latency.*

Located at `data/embeddings_cache.db`, this is a raw SQLite file that acts as a hash map.
*   **Problem**: Generating embeddings (even with MiniLM) takes CPU time (e.g., 50ms).
*   **Solution**: Before asking the Vector DB, the system hashes the input text (MD5).
    *   `SELECT embedding FROM cache WHERE hash = 'abc123...'`
*   **Impact**: Reduces latency by 90% for repetitive queries (e.g., standard system prompts).

---

## 📜 3. The Telemetry Layer (JSON Lines)
*The "Black Box Recorder" - Responsible for truth and billing.*

Nexus avoids complex SQL setups for high-volume logs, preferring **JSONL (JSON Lines)** for its append-only speed and crash safety.

### Key Files in `data/telemetry/`:
1.  **`analyzed_images.jsonl`**:
    *   **Registry**: Lists every file ever touched.
    *   **Fields**: `timestamp`, `md5`, `status`, `detections_count`.
    *   **Rule**: If a file hash exists here, the Vision Agent *refuses* to process it again to save money.

2.  **`token_usage.jsonl`** (Cost Tracker):
    *   **Financials**: Records every token consumed by LLMs (Local or API).
    *   **Granularity**: Broken down by Model, Provider, and Agent.
    *   **Usage**: Feeds the "Est. Monthly Cost" widget in the Dashboard.

3.  **`routing_events.jsonl`**:
    *   **Graph Trace**: Logs every `Supervisor -> Node` transition.
    *   **Analytics**: Used to calculate "Hop Count" (Efficiency) and detect loops.

---

## 🔒 Data Integrity & Backups

*   **DVC (Data Version Control)**: While databases change state, the **Data Lake** (`data/silver`, `data/gold`) is the ultimate source of truth. If the Vector DB corrupts, it can be fully rebuilt by re-indexing the `data/gold` directory.
*   **Docker Volumes**: All DB folders (`nexus_*`) are mounted as Docker volumes, ensuring data persists across container rebuilds.

---
*Docs Version: 1.0.0 | Engine: Hybrid (Vector+SQL)*
