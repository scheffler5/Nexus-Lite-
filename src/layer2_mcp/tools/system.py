import json

def get_system_capabilities() -> str:
    """
    A2A: Returns a JSON list of all available tools and their schemas.
    Used by Supervisor Agent to understand what this server can do.
    """
    capabilities = {
        "server_name": "Nexus Data Lake Enterprise",
        "version": "2.0",
        "roles": ["data_storage", "security_enforcement", "vision_inference", "pipeline_execution"],
        "status": "active"
    }
    return json.dumps(capabilities, indent=2)
