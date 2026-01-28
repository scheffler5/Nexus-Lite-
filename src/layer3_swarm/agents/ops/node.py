from langchain_core.messages import HumanMessage, AIMessage
from src.layer3_swarm.tools.ops import OpsTools
from src.layer2_mcp.context import ctx
import os
import re

# Lazy load telemetry watcher
telemetry_watcher = None

def extract_target_keywords(text: str):
    """Extracts specific keywords from user message, excluding common instructions."""
    stop_words = ["analise", "a", "imagem", "o", "arquivo", "por", "favor", "please", "analyze", "image", "as", "os", "imagens", "arquivos"]
    words = re.findall(r'\w+', text.lower())
    return [w for w in words if w not in stop_words]

async def ops_node(state):
    """
    Ops Agent: Scans data lake for new files and routes them.
    Supports precision routing (specific filenames) and discovery (all new files).
    """
    from src.layer3_swarm.brain import Brain
    brain = Brain(agent_name="ops")

    global telemetry_watcher
    if telemetry_watcher is None:
        try:
            from src.layer5_telemetry.watcher import telemetry_watcher as tw
            telemetry_watcher = tw
        except ImportError:
            print("⚠️ [OPS] Telemetry watcher not available")
    
    messages = state.get("messages", [])
    last_msg_obj = messages[-1] if messages else None
    last_msg = last_msg_obj.content if last_msg_obj else ""
    msg_lower = last_msg.lower()
    
    tools = OpsTools()
    output = "Ops standby."
    
    print(f"   📁 [OPS] Processing: {last_msg}")
    
    # --- PRE-PROCESSING: Detect if user mentions a specific filename ---
    import re
    # Look for common image extensions or file patterns
    filename_pattern = r'(?:imagem|foto|arquivo|file|image)\s+([a-zA-Z0-9_\-\(\)\s]+\.(?:jpg|jpeg|png|webp|gif|bmp|csv|json|parquet))'
    filename_match = re.search(filename_pattern, last_msg, re.IGNORECASE)
    
    # Also check for standalone filenames (e.g., "cat.jpg", "OIP (8).webp")
    standalone_pattern = r'\b([a-zA-Z0-9_\-\(\)\s]+\.(?:jpg|jpeg|png|webp|gif|bmp|csv|json|parquet))\b'
    standalone_match = re.search(standalone_pattern, last_msg, re.IGNORECASE)
    
    detected_filename = None
    if filename_match:
        detected_filename = filename_match.group(1).strip()
    elif standalone_match:
        detected_filename = standalone_match.group(1).strip()
    
    # --- LLM DECISION ---
    from src.layer3_swarm.schemas import OpsDecision
    
    ops_prompt = """
    You are the Ops Agent of the Nexus Swarm.
    Your goal is to find files, search memory, or list directories in the data lake.
    
    ZONES: 'bronze' (raw), 'silver' (processed), 'gold' (validated).
    
    TOOLS:
    - list_lake_files: Use ONLY if user wants to see ALL files in a zone (e.g. "what files are there?", "list bronze files").
    - find_file: Use if user mentions a SPECIFIC filename, subject, or wants to analyze/process a particular file (e.g. 'cat.jpg', 'gatito', 'analyze image X', 'process file Y').
    - query_knowledge_base: Use if user asks a factual question (e.g. 'what is nexus?').
    
    CRITICAL: If the user mentions ANY filename (even partially), use find_file, NOT list_lake_files.
    
    Output JSON.
    """
    
    
    decision = brain.think_structured(
        pydantic_model=OpsDecision,
        system_prompt=ops_prompt,
        user_message=last_msg
    )
    
    # --- OVERRIDE: If we detected a filename, force find_file ---
    if detected_filename:
        print(f"      🎯 [OPS OVERRIDE] Detected filename: '{detected_filename}' - forcing find_file")
        decision = OpsDecision(
            tool="find_file",
            args={"filename": detected_filename, "zone": "bronze"},
            reasoning=f"User mentioned specific file: {detected_filename}"
        )
    
    if decision:
        tool_name = decision.tool
        args = decision.args
        print(f"      🧠 [OPS BRAIN]: Decided to {tool_name} with {args}")
        
        if tool_name == "list_lake_files":
            zone = args.get("zone", "bronze")
            file_paths = tools.list_files(zone)
            if file_paths:
                output = f"Files in {zone}: {', '.join([os.path.basename(f) for f in file_paths])}"
            else:
                output = f"No files found in {zone}."
                
        elif tool_name == "find_file" or tool_name == "scan_client_infrastructure": # Support both names
            filename = args.get("filename", args.get("path", "")).lower()
            zone = args.get("zone", "bronze")
            file_paths = tools.list_files(zone)
            
            # Smart match
            matched = [f for f in file_paths if filename in os.path.basename(f).lower()]
            if matched:
                if len(matched) == 1:
                    output = f"OPS_FOUND: {matched[0]}"
                else:
                    output = f"OPS_FOUND_MULTIPLE: {','.join(matched)}"
            else:
                output = f"File matching '{filename}' not found in {zone}."
                
        elif tool_name == "query_knowledge_base":
            if ctx.memory_hub:
                results = await ctx.memory_hub.recall(last_msg, top_k=3)
                output = f"Memory Recall: {results}"
            else:
                output = "Memory Offline."
        else:
            output = f"Ops Tool {tool_name} not implemented yet."
    else:
        # Fallback to simple heuristics
        if "list" in msg_lower:
             result = tools.list_files("bronze")
             output = f"Files: {result}"
        else:
             output = "Ops standby. Command not recognized by Brain."

    return {"messages": [AIMessage(content=output)]}
