from typing import Annotated, List, TypedDict
import operator
from langchain_core.messages import BaseMessage

class NexusState(TypedDict):
    """
    Shared State for the Nexus Swarm.
    - messages: The full conversation history (chat log).
    - next_step: The next agent to call (decided by Supervisor).
    - worker_order: Optional field to track execution order or priority.
    """
    messages: Annotated[List[BaseMessage], operator.add]
    next_step: str
    worker_order: str
    user_id: str # Identity for Memory
    pending_tool_call: dict  # To store the tool proposed by ETL
    feedback: str  # To store Critic's feedback
