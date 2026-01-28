from .base import McpAdapter, ToolResult
import json

class OpsTools:
    def __init__(self):
        self.client = McpAdapter()

    def scan_infra(self, path: str) -> ToolResult:
        return self.client.call_tool("scan_client_infrastructure", path=path)

    def find_file(self, filename: str) -> ToolResult:
        # Logic to search file (simulating complex Ops logic)
        scan = self.scan_infra(".")
        if filename in str(scan):
            return ToolResult("SUCCESS", f"OPS_FOUND: {filename}")
        return ToolResult("NOT_FOUND", "File not found")
    
    def list_files(self, zone: str = "bronze"):
        """List files in data lake zone using MCP tool"""
        result = self.client.call_tool("list_lake_files", zone=zone)
        if result["status"] == "SUCCESS":
            # result["data"] is already a list, not a JSON string
            data = result["data"] if isinstance(result["data"], list) else json.loads(result["data"])
            # Convert nexus:// URIs to local paths
            return [uri.replace("nexus://", "data/").replace("bronze/", "bronze/") for uri in data]
        return []


