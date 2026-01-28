from typing import Optional, Dict, Any, Literal
from pydantic import BaseModel, Field

# --- CORE DEFINITIONS ---

class SupervisorDecision(BaseModel):
    next_agent: Literal['vision', 'etl', 'ops', 'conversation', 'END'] = Field(
        description="The next agent to route the task to. Use 'END' if the task is complete."
    )
    worker_order: Optional[str] = Field(
        default="",
        description="The specific instruction or message to pass to the next agent."
    )
    reasoning: str = Field(
        default="",
        description="Explanation of why this agent was chosen based on the context."
    )


class OpsDecision(BaseModel):
    tool: str = Field(default="list_lake_files", description="The tool to execute (list_lake_files, find_file, fetch_url_content, run_readonly_sql, query_knowledge_base).")
    args: Dict[str, Any] = Field(default_factory=dict, description="Key-value arguments for the tool.")
    reasoning: str = Field(default="", description="Why this tool solves the user request.")

class VisionDecision(BaseModel):
    tool: str = Field(default="analyze_image_defects")
    args: Dict[str, Any] = Field(default_factory=dict, description="Must contain 'image_uri'.")
    reasoning: str = Field(default="", description="Confirmation of image analysis.")

class ETLDecision(BaseModel):
    tool: Literal['run_bronze_to_silver', 'run_silver_to_gold']
    args: Dict[str, Any] = Field(default_factory=dict)
    reasoning: str = Field(default="")
    dry_run: bool = False  # Flag para modo de planejamento sem execução


