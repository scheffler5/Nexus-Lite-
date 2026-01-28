# Leaf Image: Swarm Logic
FROM nexus-base:latest

WORKDIR /app

# Swarm-Specific Lightweight Deps
# (Heavy deps like torch, chromadb are in nexus-base)
RUN pip install --no-cache-dir \
    langgraph \
    langchain \
    langchain-core \
    langchain-openai \
    aiosqlite \
    pandas

# 4. Copy Specific Source Directories (Minimize Layer Invalidation)
COPY src/layer3_swarm /app/src/layer3_swarm
COPY src/layer1_core /app/src/layer1_core
COPY src/layer6_governance /app/src/layer6_governance
# Need governance for key_vault/secrets if used
# Need layer1 for engines/memory
# Need layer3 for the agent logic

# PYTHONPATH
ENV PYTHONPATH=/app

# Entrypoint
CMD ["uvicorn", "src.layer3_swarm.server:app", "--host", "0.0.0.0", "--port", "8000"]
