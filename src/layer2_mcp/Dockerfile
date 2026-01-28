# Leaf Image: MCP Gateway
FROM nexus-base:latest

WORKDIR /app

# MCP-Specific Lightweight Deps
# (Heavy deps like torch, sqlalchemy, requests are in nexus-base)
RUN pip install --no-cache-dir \
    mcp \
    beautifulsoup4 \
    boto3 \
    apscheduler

# 4. Copy Specific Source Directories
COPY src/layer2_mcp /app/src/layer2_mcp
COPY src/layer1_core /app/src/layer1_core
COPY src/layer6_governance /app/src/layer6_governance

# PYTHONPATH
ENV PYTHONPATH=/app

# Entrypoint
CMD ["python", "src/layer2_mcp/server.py"]
