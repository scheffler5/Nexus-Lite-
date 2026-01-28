# 🐝 Layer 3: The Swarm (Autonomous Agents)

Layer 3 is the **Cognitive Center** of Nexus. It implements a **Multi-Agent System** using LangGraph to orchestrate complex workflows. Unlike linear pipelines, the Swarm is dynamic: it can loop, retry, and delegate tasks intelligently.

---

## 🏗️ Architecture: The Graph

The Swarm is modeled as a **State Graph** (`src/layer3_swarm/graph.py`).

*   **Nodes**: Individual Agents (`Supervisor`, `Vision`, `ETL`, `Ops`, `Conversation`).
*   **Edges**: Communication channels. All edges lead back to the **Supervisor**, creating a Hub-and-Spoke topology.
*   **State**: A shared memory object (`NexusState`) passed between agents.

```mermaid
graph TD
    User --> Supervisor
    Supervisor -->|Route| Vision
    Supervisor -->|Route| ETL
    Supervisor -->|Route| Ops
    Supervisor -->|Route| Conversation
    Vision --> Supervisor
    ETL --> Supervisor
    Ops --> Supervisor
    Conversation --> Supervisor
```

---

## 💾 The Shared State (`NexusState`)

Defined in `state.py`, this `TypedDict` is the "Short-Term Memory" of the current execution thread.

| Field | Type | Description |
| :--- | :--- | :--- |
| `messages` | `List[BaseMessage]` | Full chat history (Human, AI, System). |
| `next_step` | `str` | The ID of the next agent to execute (e.g., "vision"). |
| `worker_order` | `str` | Specific instruction for the worker (e.g., "Analyze file X"). |
| `user_id` | `str` | Identity for context retrieval. |
| `pending_tool_call` | `dict` | Temporary storage for multi-step tool execution. |

---

## 🧠 The Agent Brain

Every agent uses the `Brain` class (`src/layer3_swarm/brain.py`) to "think". This classes abstracts the provider (OpenAI, Anthropic, Local) and handles:

1.  **Cost Tracking**: Automatically logs token usage to `cost_tracker`.
2.  **Structured Output**: Uses `think_structured` to force Pydantic/JSON validation on LLM responses.
3.  **Bridge Integration**: Routes calls through Layer 7 (Integration) to support model aliasing.

---

## 👮 The Supervisor (Orchestrator)

The **Supervisor Node** (`agents/supervisor/node.py`) is the boss. It never executes tools; it only decides **who** should work next.

### Routing Logic
1.  **Heuristics (Fast Path)**:
    *   If ` OPS_FOUND_MULTIPLE` -> Check file extensions -> Route Image to Vision, CSV to ETL.
    *   If `Analysis Result` received -> Route to Conversation.
2.  **LLM Decision (Slow Path)**:
    *   If no heuristic matches, it asks the LLM: *"Given this conversation, who should act next?"*.
    *   Output: `SupervisorDecision` (JSON).

### Circuit Breaker
*   To prevent infinite loops (e.g., Supervisor -> Ops -> Supervisor -> Ops...), the Supervisor includes a `CircuitBreaker`.
*   **Limit**: 3 repeats of the same route in 60 seconds.
*   **Action**: Forcefully terminates the graph with `LOOP_DETECTED`.

---

## 🕵️ The Agents

### 1. Vision Agent (`agents/vision`)
*   **Role**: The eyes.
*   **Capabilities**:
    *   Detects defects (cracks, rust).
    *   Classifies scenes (Medical, Satellite).
*   **Flow**: Checks `TelemetryWatcher` (duplicate?) -> Calls Layer 1 `VisionEngine` -> Returns JSON Metadata.

### 2. ETL Agent (`agents/etl`)
*   **Role**: The data engineer.
*   **Capabilities**:
    *   Converts Bronze (Raw) -> Silver (JSON).
    *   Promotes Silver -> Gold (Training).
*   **Flow**: Filesystem Scan -> Log Mining -> DVC Commit.

### 3. Ops Agent (`agents/ops`)
*   **Role**: The hands.
*   **Capabilities**:
    *   Finds files (`fs.find`).
    *   Reads/Writes config.
*   **Flow**: Receives loose instruction ("Find the log") -> Returns absolute path.

### 4. Conversation Agent (`agents/conversation`)
*   **Role**: The voice.
*   **Capabilities**:
    *   Synthesizes technical JSON into human-friendly text.
*   **Flow**: `{"defect_count": 5}` -> "I found 5 defects in the image, focusing on the upper left quadrant."

---

## 🔄 Execution Flow Example: "Analyze image.jpg"

1.  **User**: "/invoke Analyze image.jpg"
2.  **Supervisor**: Sees "image.jpg". Heuristic triggers. Sets `next_step="ops"`, `order="FIND image.jpg"`.
3.  **Ops**: Finds `data/bronze/image.jpg`. Returns `OPS_FOUND: .../image.jpg`.
4.  **Supervisor**: Sees `OPS_FOUND`. Checks extension (.jpg). Sets `next_step="vision"`.
5.  **Vision**: Calls Layer 1. Generates Silver JSON. Returns `Analysis Result: {box: ...}`.
6.  **Supervisor**: Sees result. Sets `next_step="conversation"`.
7.  **Conversation**: Formats result. "Found a crack."
8.  **Supervisor**: Sees final answer. Sets `next_step="END"`.

---
*Docs Version: 3.0.0 | Framework: LangGraph*
