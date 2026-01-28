import os
import sys

# --- 1. CONFIGURAÇÃO DE PATH ---
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, "../../../")) 
if project_root not in sys.path:
    sys.path.append(project_root)

# Correctly add 'src' to path
src_path = os.path.join(project_root, "src")
if src_path not in sys.path:
    sys.path.append(src_path)

# --- 2. IMPORTS ---
try:
    from mcp.server.fastmcp import FastMCP
except ImportError:
    print("CRITICAL: 'mcp' library not found. Please pip install mcp.")
    sys.exit(1)

from src.layer2_mcp.context import ctx
from src.layer2_mcp.security.resolver import ResourceResolver

# --- 3. INITIALIZATION ---
print(f"🚀 Nexus Gateway Booting...", file=sys.stderr)

# Init Context & Engines
ctx.resolver = ResourceResolver(ctx.project_root)
ctx.load_engines()

# Init Server
mcp = FastMCP("Nexus Data Lake Enterprise")

# --- 4. TOOL REGISTRATION (DECOUPLED) ---
# Import Tool Modules
from src.layer2_mcp.tools import (
    ai,
    filesystem,
    knowledge,
    connectivity,
    pipelines,
    security,
    system,
    native
)

# --- SYSTEM ---
mcp.tool()(system.get_system_capabilities)

# --- FILESYSTEM ---
mcp.tool()(filesystem.list_lake_files)
mcp.tool()(filesystem.read_resource)
mcp.tool()(filesystem.scan_client_infrastructure)
mcp.tool()(filesystem.read_client_file)
mcp.tool()(filesystem.update_nexus_configuration)

# --- AI & VISION ---
mcp.tool()(ai.analyze_image_defects)
mcp.tool()(ai.transcribe_audio)
mcp.tool()(ai.train_audio_model)
mcp.tool()(ai.query_external_llm)

# --- PIPELINES (ETL) ---
mcp.tool()(pipelines.run_pipeline_bronze_silver)
mcp.tool()(pipelines.run_pipeline_silver_gold)
mcp.tool()(pipelines.build_training_dataset)
mcp.tool()(pipelines.run_bronze_to_silver)
mcp.tool()(pipelines.run_silver_to_gold)

# --- KNOWLEDGE (RAG) ---
mcp.tool()(knowledge.query_knowledge_base)
mcp.tool()(knowledge.ingest_documents)

# --- CONNECTIVITY ---

# --- SECURITY & OPS ---
mcp.tool()(security.submit_background_job)
mcp.tool()(security.execute_safe_python)
mcp.tool()(security.get_waf_status) # If kept for monitoring

# --- NATIVE/BROWSER ---
mcp.tool()(native.geo_get_coordinates)
mcp.tool()(native.geo_calculate_route)
mcp.tool()(native.browser_search)
mcp.tool()(native.browser_read_url)


# --- 5. DISCOVERY & PLUGINS ---
if __name__ == "__main__":
    
    # Auto-Discovery (Layer 4)
    try:
        from src.layer4_ops.backend.services.discovery_service import discovery_service
        # Register tools dynamically
        if hasattr(mcp, '_tools'):
             for name, tool_obj in mcp._tools.items():
                 # Handle cases where tool description might be missing or different format
                 desc = getattr(tool_obj, 'description', "No description")
                 discovery_service.register_manual_tool(name, desc)
        print("✅ Auto-Discovery: Synced.", file=sys.stderr)
    except Exception as e:
        print(f"⚠️ Discovery Service Error: {e}", file=sys.stderr)

    print(f"🚀 Nexus Gateway Listening...", file=sys.stderr)
    mcp.run()
