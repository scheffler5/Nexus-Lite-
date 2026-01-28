# ⚙️ Layer 1: Core Engine Specifications (Deep Dive)

Layer 1 is the **Operating System of Nexus Swarm**. It abstracts the chaotic reality of GPU drivers, disk I/O, and neural weights into clean Python interfaces. This document details the internal algorithms and data structures of the Core engines.

---

## 🏗️ Architecture Overview

The Core Layer is divided into four pillars:
1.  **Engines**: Wrappers for raw compute (Vision, Audio, Vector Search).
2.  **Memory**: Neurological implementation of storage (Embeddings, Context).
3.  **Pipelines**: Background batch processes (ETL, Mining).
4.  **Storage**: Physical persistence abstraction (DVC, Snapshots).

Folder Structure:
```
src/layer1_core/
├── engines/       # Neural Wrappers (ModelSelector, VisionEngine)
├── memory/        # Embedding & Context logic (MemoryHub)
├── pipelines/     # Batch Jobs (TrainingStructurer)
└── storage/       # File I/O & DVC
```

---

## 🔧 1. The Engines (`engines/`)
*The "Muscle" of the system.*

### **A. Model Selector (`model_selector.py`)**
This component implements an **Intelligent Fallback Strategy** to balance cost vs. accuracy.

*   **Heuristic Detection (`detect_image_type`)**:
    *   **Medical**: Checks for Grayscale (`L` mode) or keywords (`xray`, `ct`).
    *   **Satellite**: Checks for High-Res (>2000px) or keywords (`landsat`).
    *   **Document**: Checks for text-heavy keywords (`invoice`, `receipt`).
    *   **General**: Default fallback.

*   **Selection Logic**:
    Each registered strategy (YOLO, GPT-4o, etc.) is scored based on suitability.
    ```python
    # Priority Sorting
    scored_strategies.sort(key=lambda x: (x[1], -x[0].priority), reverse=True)
    ```

*   **Fallback Execution (`predict_with_fallback`)**:
    1.  Tries the highest-scored strategy (e.g., Local YOLO).
    2.  If confidence < `0.7` (Threshold), it catches the result but **continues** to the next strategy.
    3.  Escalates to "smarter" models (e.g., GPT-4o) until a confident result is found.

---

## 🧠 2. Memory Subsystem (`memory/`)
*The "Neurology" of the system.*

### **A. Memory Hub (`hub.py`)**
The central coordinator for all memory operations.

*   **The Learning Process (`remember`)**:
    1.  **Sanitization**: `MemorySanitizer.mask_sensitive_data(text)` removes PII.
    2.  **L1 Caching**: Checks `PersistentEmbeddingCache` (SQLite).
        *   If `MD5(text)` exists, returns vector immediately (1ms).
        *   If missing, calls GPU Embedder (50ms).
    3.  **Persist**: Saves `MemoryRecord` to ChromaDB (`nexus_vector_db`).

*   **The Recall Process (`recall`)**:
    *   Generates query embedding.
    *   Performs K-Nearest Neighbors (KNN) search in ChromaDB.
    *   Returns top `K` results with metadata.

### **B. Embedders (`embedders.py`)**
*   **Model**: `all-MiniLM-L6-v2` (Sentence Transformers).
*   **Stats**: 384 dimensions, optimized for semantic similarity.
*   **Performance**: ~50ms on CPU, ~5ms on GPU.

---

## 🏭 3. Pipelines (`pipelines/`)
*The "Digestive System" - Processes data in the background.*

### **A. Training Structurer (`training_structurer.py`)**
The bridge between "Operations" and "Training".

*   **Gold Promotion (`promote_to_gold`)**:
    *   Moves validated data from `data/silver` to `data/gold`.
    *   **Automatic Zone**: High confidence + Stable entropy.
    *   **Feedback Zone**: Human-corrected errors.
    *   **Structure**: Creates timestamped folders (`20260128_camera01/`) containing image + metadata.

*   **Fine-Tune Formatting (`transform_logs_to_finetune`)**:
    *   Converts CSV logs into **JSONL Instruction Format** for Alpaca/Llama tuning.
    *   **Format**:
        ```json
        {
            "instruction": "Analise o log do sistema...",
            "input": "[timestamp] Error in module X...",
            "output": "ERROR"
        }
        ```
    *   **DVC Tracking**: Automatically logs the creation of this dataset to DVC.

---

## 🛡️ 4. Storage & DVC (`storage/`)
*   **DVC Engine**: Programmatic wrapper around `dvc` CLI.
*   **Snapshot Manager**: Implements LangGraph Checkpointing.
    *   Serializes the entire state (variables, thread history) to disk.
    *   Enables **"Time Travel"**: Agents can resume a conversation from days ago with full context.

---
*Docs Version: 1.1.0 | Detailed Technical Breakdown*
