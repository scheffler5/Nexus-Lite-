from abc import ABC, abstractmethod
import os
import json

class ToolResult(dict):
    """Standardized Result Object"""
    def __init__(self, status="SUCCESS", data=None, error=None):
        self["status"] = status
        self["data"] = data
        self["error"] = error

class BaseSwarmTool(ABC):
    """Abstract Base Class for Agent Tools"""
    
    @abstractmethod
    def run(self, **kwargs) -> ToolResult:
        pass

class McpAdapter:
    """
    Adapter to communicate with Layer 2 MCP tools via direct imports.
    This is more efficient than HTTP for local execution.
    """
    def __init__(self):
        self.mcp_url = os.environ.get("MCP_SERVER_URL", "http://localhost:8002")
    
    def call_tool(self, tool_name: str, **kwargs) -> ToolResult:
        """
        Call MCP tools directly via imports.
        """
        print(f"   🔌 [MCP-ADAPTER] Calling {tool_name} with {kwargs}")
        
        try:
            # Import MCP tools based on tool name
            if tool_name == "analyze_image_defects":
                from src.layer2_mcp.tools.ai import analyze_image_defects
                result_json = analyze_image_defects(**kwargs)
                print(f"   📊 [MCP-ADAPTER] Raw response: {result_json[:200]}...")  # Debug
                
                if not result_json or not result_json.strip():
                    return ToolResult("ERROR", None, "Empty response from MCP tool")
                
                result_data = json.loads(result_json)
                
                # Check if there was an error in the result
                if "error" in result_data:
                    return ToolResult("ERROR", None, result_data["error"])
                
                return ToolResult("SUCCESS", result_data)
            
            elif tool_name == "list_lake_files":
                from src.layer2_mcp.tools.filesystem import list_lake_files
                result_json = list_lake_files(**kwargs)
                result_data = json.loads(result_json)
                return ToolResult("SUCCESS", result_data)
            
            elif tool_name == "read_resource":
                from src.layer2_mcp.tools.filesystem import read_resource
                result_json = read_resource(**kwargs)
                result_data = json.loads(result_json)
                return ToolResult("SUCCESS", result_data)
            
            else:
                # Unknown tool - return error
                return ToolResult("ERROR", None, f"Unknown MCP tool: {tool_name}")
                
        except Exception as e:
            print(f"   ❌ [MCP-ADAPTER] Error calling {tool_name}: {e}")
            import traceback
            traceback.print_exc()
            return ToolResult("ERROR", None, str(e))
