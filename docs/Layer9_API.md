# 🌐 Layer 9: API & Dashboard Gateway

Layer 9 is the **Face** of Nexus. It provides the REST API endpoints and the User Interface (UI) that allow humans to interact with the Swarm. It is built on **FastAPI** and serves as the bridge between the browser and the internal Docker network.

---

## 🏗️ Architecture

The API Gateway is a centralized router that aggregates services:

```
src/layer9_api/
├── main.py              # Application Entrypoint
├── routers/
│   ├── chat.py          # Chat Interface & File Uploads
│   ├── metrics.py       # Observability Datastream
│   ├── data.py          # Data Lake Explorer
│   └── logs.py          # Real-time Log Stream
└── templates/           # Jinja2 Frontend
    ├── observability.html
    └── index.html
```

---

## 🔌 API Endpoints

### 1. Chat Gateway (`/api/chat`)
This is the primary input method for the user.
*   **POST** `/message`:
    *   Accepts text and **File Uploads**.
    *   **Synchronization**: If you upload `scan.png`, this layer saves it to `data/bronze/` instantly.
    *   **Prompt Injection**: Detects the file upload and auto-appends: *"ATTENTION: A file has been uploaded..."* to the prompt, forcing the Supervisor to notice it.
    *   **Memory**: After the agent replies, this layer calls Layer 1 `MemoryHub` to index the conversation for future recall.

### 2. Observability Metrics (`/api/metrics`)
*   **GET** `/dashboard`:
    *   **Performance**: Reads `telemetry_watcher` to report Images Analyzed/sec.
    *   **Financials**: Calls `CostTracker` to return the real-time running cost.
    *   **Resilience**: Pings the Swarm Supervisor to check for "Loop Detects" or crashed agents.

### 3. Log Stream (`/api/logs`)
*   **GET** `/syslog`:
    *   Reads the tail of `data/nexus.log`.
    *   Allows the Frontend to display a "Matrix-style" scrolling log without needing SSH access to the server.

---

## 🖥️ The Dashboard (Frontend)

The UI is built with **Vanilla JS + Jinja2** for maximum speed and zero build steps.

### **Observability Panel (`/observability`)**
A mission-control interface displaying:
1.  **Metric Cards**: Real-time stats (Throughput, Cost, Success Rate).
2.  **Live Charts**: Chart.js visualizations of token usage.
3.  **Active Agents**: Status indicators for every node in the graph.

### **Chat Interface (`/`)**
A ChatGPT-like interface that supports:
*   Markdown Rendering (Tables, Code Blocks).
*   Drag-and-Drop file uploads to the Data Lake.
*   Thought Process Expansion (Click to see the Supervisor's routing logic).

---

## 🔄 The Request Lifecycle

1.  **User**: Clicks "Send" on the Dashboard.
2.  **Layer 9**:
    *   Receives request.
    *   Saves attachment to Docker Volume.
    *   Forwards request to **Layer 3 (Swarm)** via internal HTTP.
3.  **Layer 3**: Processes the request (Supervisor -> Vision -> etc).
4.  **Layer 9**:
    *   Receives final answer.
    *   **Indexes interaction** in Vector DB (LTM).
    *   Returns JSON to Frontend.

This separation ensures that the frontend never talks directly to the heavy IO/GPU layers, keeping the UI snappy.

---
*Docs Version: 9.0.0 | Stack: FastAPI + Bootstrap*
