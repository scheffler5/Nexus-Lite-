# 🛡️ Layer 6 & 7: Governance & Integration

These two layers form the **Control Plane** of Nexus. Layer 6 controls *Configuration & Security*, while Layer 7 manages *External Connectivity*.

---

## 🏛️ Layer 6: Governance

This layer ensures that the Swarm operates within defined boundaries of security, identity, and configuration.

### 1. Key Vault (`key_vault.py`)
A centralized Secret Manager that abstracts where credentials come from.
*   **Hybrid Loading**:
    1.  Tries to load `project_root/.env` (best for Local Dev).
    2.  Falls back to System Environment Variables (best for Docker/Kubernetes).
*   **Benefit**: The code never calls `os.environ` directly. It calls `key_vault.get_secret()`, ensuring consistent behavior across environments.

### 2. Guardrails (`guardrails.py`)
*   **Role**: The "Safety Net".
*   **Checks**:
    *   **Input**: Prevents prompt injection or toxic content.
    *   **Output**: Ensures JSON validity (Pydantic Schema enforcement).

### 3. Agent Registry (`agent_models.yaml`)
A YAML configuration file that defines which model powers which agent.
```yaml
agents:
  vision:
    provider: "openai"
    model: "gpt-4-vision"
  etl:
    provider: "ollama"
    model: "llama3.2"
```
*   **Dynamic Swapping**: You can switch the Vision Agent from Llama to GPT-4o just by editing this file, without touching Python code.

---

## 🔌 Layer 7: Integration (The Bridge)

Layer 7 is the **Diplomat**. It translates internal swarm requests into the specific dialects of external APIs (OpenAI, Anthropic, Ollama).

### 1. LLM Bridge (`llm_bridge.py`)
The unified interface for text generation.
*   **Standardization**: The Brain calls `bridge.request(...)`. The Bridge handles the differences between `client.chat.completions.create` (OpenAI) and `/api/generate` (Ollama).
*   **Intelligent Fallback**:
    *   **Primary**: Tries the specific model requested (e.g., GPT-4).
    *   **Secondary**: If the internet is down or API fails, it automatically falls back to the **Local Model** (Ollama) to keep the system alive.
    
### 2. Response Parsing
*   **JSON Sanitation**: automatically strips markdown code blocks (````json ... ````) often emitted by LLMs, ensuring the return value is a clean Python Dictionary.

---

## 🔄 The Control Flow

1.  **Startup**: Layer 6 loads secrets from `.env`.
2.  **Config**: Layer 6 reads `agent_models.yaml` to see that "Supervisor" needs "GPT-4".
3.  **Execution**: Supervisor calls `Brain.think()`.
4.  **Routing**: Layer 7 (`LLMBridge`) sees the request is for "GPT-4".
5.  **Fallback**: If OpenAI times out, Layer 7 catches the error, logs a warning, and reroutes the request to local Llama 3.2.

This architecture ensures **Resilience**. The Swarm prefers degradation over death.

---
*Docs Version: 1.0.0 | Pattern: Circuit Breaker + Adapter*
