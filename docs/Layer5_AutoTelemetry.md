# 🤖 Layer 5: Automation & Telemetry

Layer 5 is the **Nervous System** of Nexus. It operates in the background, handling tasks that don't require conscious agent intervention (Automation) and tracking the health/cost of the swarm (Telemetry).

---

## ⚡ Automation Service (`src/layer5_automation`)

This module enables "Zero-Touch" operations. It watches the file system and triggers pipelines automatically.

### 1. Smart Bronze Trigger (`service.py`)
A `Watchdog` event handler that monitors `data/bronze/`.
*   **Logic**:
    1.  **Detects** new file creation (e.g., `image.jpg` dropped via FTP or API).
    2.  **Classifies** file type via extension.
    3.  **Routes** to the correct engine *without* spinning up a full agent graph.
        *   `Images` -> **Vision Engine** (ResNet/YOLO) -> Saves `metadata.json` to Silver.
        *   `Logs/CSV` -> **Miner Pipeline** -> Extractions.
*   **Benefit**: High-speed ingestion. An image dropped in Bronze is "understood" and indexed in Silver within milliseconds, ready for agent review.

### 2. The Scheduler
A `BackgroundScheduler` (Cron-like) that maintains data hygiene.
*   **Job**: `scheduled_kpi_update` (Every 60s).
*   **Action**: Runs `miner.run_silver_to_gold()`. Promotes consolidated insights to the Gold layer for reporting.

### 3. Pipeline Manager (`pipeline_manager.py`)
Orchestrates long-running jobs (ETL) and reports status to the Dashboard.
*   **Features**:
    *   **Progress Tracking**: Calculates % complete for batch moves.
    *   **Audit Logging**: Integrates with Layer 6 Audit Manager.
    *   **Visualization**: Feeds the "Pipelines" widget in the UI.

---

## 📡 Telemetry System (`src/layer5_telemetry`)

This module provides **Self-Awareness** regarding resource consumption and efficiency.

### 1. Cost Tracker (`cost_tracker.py`)
The "Financial Controller" of the swarm.
*   **Function**: Intercepts every LLM call (via `Brain`) and logs token usage.
*   **Pricing Engine**:
    *   **OpenAI/Anthropic**: Uses real API pricing (e.g., $0.015/1k output).
    *   **Local (Ollama)**: Uses *Simulated Pricing* (requested feature) to show "Ghost Costs" – helping you estimate cloud bills before migrating.
*   **Storage**: writes to `data/telemetry/token_usage.jsonl`.

### 2. Telemetry Watcher (`watcher.py`)
*   **Role**: Deduplication & Efficiency.
*   **Mechanism**:
    *   Calculates MD5 hash of every incoming image.
    *   Checks `analyzed_images.jsonl`.
    *   **Action**: If hash exists, aborts processing. "The Swarm never looks at the same thing twice."

### 3. Routing Stats
*   Tracks the "Hop Count" of agents.
*   **Metric**: `routing_events.jsonl` logs `Supervisor -> Vision`, `Vision -> Conversation`.
*   **Insight**: Helps identify inefficient prompts (e.g., loops where Supervisor keeps asking Ops for the same file).

---

## 🔄 Interaction Flow

1.  **Input**: User drops `scan_01.png` into `data/bronze`.
2.  **Layer 5 (Automation)**: `SmartBronzeTrigger` fires. Calls `VisionEngine`.
3.  **Observation**: `Watcher` logs MD5. `CostTracker` logs GPU inference "cost".
4.  **Output**: `scan_01.json` appears in `data/silver`.
5.  **Later**: Agent Swarm (Layer 3) wakes up, sees the Silver file, and acts on it.

Layer 5 ensures the Swarm wakes up to a prepared breakfast, not a raw ingredients list.

---
*Docs Version: 5.0.0 | Engine: Watchdog + APScheduler*
