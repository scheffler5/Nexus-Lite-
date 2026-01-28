from .base import McpAdapter, ToolResult

class VisionTools:
    def __init__(self):
        self.client = McpAdapter()

    def analyze_image(self, image_uri: str) -> ToolResult:
        return self.client.call_tool("analyze_image_defects", image_uri=image_uri)
