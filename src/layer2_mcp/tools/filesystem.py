import os
import json
import yaml
from src.layer2_mcp.context import ctx
from src.layer2_mcp.security.middleware import nexus_interceptor

@nexus_interceptor("list_lake_files")
def list_lake_files(zone: str) -> str:
    """Lists files in a specific data lake zone (bronze, silver, gold)."""
    try:
        target_path = os.path.join(ctx.data_path, zone)
        if not os.path.exists(target_path): 
            return json.dumps({"error": f"Zone '{zone}' not found at {target_path}"})
        
        files = []
        for root, _, filenames in os.walk(target_path):
            for f in filenames:
                if not f.startswith("_") and not f.startswith("."):
                    rel = os.path.relpath(os.path.join(root, f), target_path)
                    files.append(f"nexus://{zone}/{rel.replace(os.sep, '/')}")
        return json.dumps(files, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)})

@nexus_interceptor("read_resource")
def read_resource(uri: str) -> str:
    """Reads a file content safely given a nexus:// URI."""
    try:
        if not ctx.resolver: return json.dumps({"error": "Resolver not initialized"})
        return ctx.resolver.read_file(uri)
    except ValueError as ve: 
        return json.dumps({"error": "Security Block", "details": str(ve)})
    except Exception as e:
        return json.dumps({"error": "Read Error", "details": str(e)})

def scan_client_infrastructure(path: str) -> str:
    """Scans directory structure (max depth 2)."""
    if not os.path.exists(path): return json.dumps({"error": "Path not found"})
    
    structure = []
    base_depth = path.rstrip(os.sep).count(os.sep)
    
    for root, dirs, files in os.walk(path):
        current_depth = root.count(os.sep)
        level = current_depth - base_depth
        
        if level >= 2: dirs[:] = [] 
        
        indent = ' ' * 4 * level
        folder_name = os.path.basename(root)
        structure.append(f"{indent}📁 {folder_name}/")
        
        subindent = ' ' * 4 * (level + 1)
        relevant_exts = ('.py', '.yml', '.yaml', '.json', '.env', '.dockerfile', '.js', '.txt', '.md')
        relevant_files = [f for f in files if f.lower().endswith(relevant_exts)]
        
        for i, f in enumerate(relevant_files):
            if i > 10: 
                structure.append(f"{subindent}... (+{len(relevant_files)-10} files)")
                break
            structure.append(f"{subindent}📄 {f}")
            
    return "\n".join(structure)

def read_client_file(file_path: str) -> str:
    """Reads a client config file."""
    if not os.path.exists(file_path): return json.dumps({"error": "File not found"})
    if os.path.getsize(file_path) > 50000: return json.dumps({"error": "File too large"})
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            return f.read()
    except Exception as e:
        return json.dumps({"error": str(e)})

def update_nexus_configuration(section: str, key: str, value: str) -> str:
    """Updates nexus_config.yaml."""
    # Assumes project root is parent of src if not set, handled in context
    # Use context project root but go up if needed or assume it references correct root
    # server.py had: os.path.abspath(os.path.join(project_root, "nexus_config.yaml"))
    
    config_path = os.path.abspath(os.path.join(ctx.project_root, "../nexus_config.yaml"))
    # Correction: Server.py used project_root which was dirname(__file__)/... 
    # Let's assume nexus_config.yaml is in the actual project root (above src)
    
    try:
        if os.path.exists(config_path):
             with open(config_path, 'r') as f: config = yaml.safe_load(f) or {}
        else:
             config = {}
             
        if section not in config: config[section] = {}
        
        # Type Inference
        real_value = value
        if value.lower() == "true": real_value = True
        elif value.lower() == "false": real_value = False
        elif value.isdigit(): real_value = int(value)
        
        config[section][key] = real_value
        
        with open(config_path, 'w') as f: yaml.dump(config, f, default_flow_style=False)
            
        return json.dumps({"status": "success", "field": f"{section}.{key}", "value": real_value})
    except Exception as e:
        return json.dumps({"error": str(e)})
