from .base import McpAdapter, ToolResult

class EtlTools:
    def __init__(self):
        self.client = McpAdapter()

    def run_pipeline(self, pipeline_type: str, filename: str, batch_id: str) -> ToolResult:
        """
        pipeline_type: 'bronze', 'silver', 'gold'
        """
        tool_name = f"run_pipeline_{pipeline_type}"
        return self.client.call_tool(tool_name, filename=filename, batch_id=batch_id)
