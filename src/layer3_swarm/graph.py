import asyncio
import os
import sys
from typing import Annotated, List, TypedDict
import operator
from langchain_core.messages import BaseMessage, HumanMessage
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

# --- 1. CONFIGURAÇÃO DE PATH ---
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, "../../..")) 
if project_root not in sys.path:
    sys.path.append(project_root)

# --- 2. IMPORTAÇÃO DOS DEPARTAMENTOS ---
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

# --- 2. IMPORTAÇÃO DOS DEPARTAMENTOS ---
# --- 2. IMPORTAÇÃO DOS DEPARTAMENTOS ---
try:
    from src.layer3_swarm.state import NexusState
    from src.layer3_swarm.agents.supervisor.node import supervisor_node
    from src.layer3_swarm.agents.vision.node import vision_node
    from src.layer3_swarm.agents.etl.node import etl_node
    from src.layer3_swarm.agents.ops.node import ops_node
    from src.layer3_swarm.agents.conversation.node import conversation_node
except ImportError:
    # Fallback for relative run
    from ..state import NexusState
    from .agents.supervisor.node import supervisor_node
    from .agents.vision.node import vision_node
    from .agents.etl.node import etl_node
    from .agents.ops.node import ops_node
    from .agents.conversation.node import conversation_node

# --- 3. MONTAGEM DO GRAFO ---
workflow = StateGraph(NexusState)

# Nodes
workflow.add_node("supervisor", supervisor_node)
workflow.add_node("ops", ops_node)
workflow.add_node("etl", etl_node)
workflow.add_node("vision", vision_node)
workflow.add_node("conversation", conversation_node)

# --- LAYER 8: DYNAMIC REGISTRY (Optional/Legacy support) ---
try:
    # Assuming layer8 is sibling to layer3
    from ...layer8_infrastructure.new.registry import RegistryManager
    loaded_agents = RegistryManager.load_custom_agents(workflow)
    if loaded_agents:
        print(f"🔌 Layer 8 Extensions: {loaded_agents}")
except ImportError:
    pass # Layer 8 ignored as per cleanup

# Entry Point
workflow.set_entry_point("supervisor")

# Conditional Edges (Router)
# Router Map Base
router_map = {
    "END": END,
    "ops": "ops",
    "etl": "etl",
    "vision": "vision",
    "conversation": "conversation",
}

# Add Dynamic Extensions to Router
try:
    if 'loaded_agents' in locals() and loaded_agents:
        for agent_id in loaded_agents:
            router_map[agent_id] = agent_id
            workflow.add_edge(agent_id, "supervisor")
except Exception as e:
    print(f"⚠️ Erro ao atualizar Router Map: {e}")

# Conditional Edges (Router)
workflow.add_conditional_edges(
    "supervisor",
    lambda x: x["next_step"],
    router_map
)

# Returns (All paths lead back to Supervisor)
workflow.add_edge("ops", "supervisor")
workflow.add_edge("etl", "supervisor")
workflow.add_edge("vision", "supervisor")
workflow.add_edge("conversation", "supervisor")


# --- LEVEL 1: PERSISTENCE (Default: Memory) ---
from langgraph.checkpoint.memory import MemorySaver
memory = MemorySaver()

# --- FACTORY FOR ASYNC PERSISTENCE ---
from contextlib import asynccontextmanager

@asynccontextmanager
async def get_compiled_graph_async():
    """
    Returns an ephemeral app instance with SQLite persistence enabled.
    """
    try:
        from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
        import aiosqlite
        
        db_path = os.path.join(project_root, "nexus_state.db")
        
        # Explicit Connection Management avoids 'unable to open' in some contexts
        async with aiosqlite.connect(db_path) as conn:
            memory = AsyncSqliteSaver(conn)
            await conn.execute("PRAGMA journal_mode=WAL;") 
            await conn.commit()
            
            # No interrupt needed for core agents in this pruned version
            yield workflow.compile(checkpointer=memory)
            
    except ImportError:
        print("⚠️ [GRAPH] AsyncSqliteSaver not found. using Memory.")
        yield workflow.compile(checkpointer=MemorySaver())
    except Exception as e:
         print(f"⚠️ [GRAPH] Factory Error: {e}. using Memory.")
         yield workflow.compile(checkpointer=MemorySaver())

# Compile (Sync fallback)
graph_app = workflow.compile(checkpointer=memory)

