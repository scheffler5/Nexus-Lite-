
import asyncio
import sys
import os
from pathlib import Path
import json

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from src.layer3_swarm.agents.supervisor.node import supervisor_node
from src.layer3_swarm.agents.ops.node import ops_node
from src.layer3_swarm.agents.vision.node import vision_node
from langchain_core.messages import HumanMessage, AIMessage

# Force UTF-8 for Windows Terminal
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

async def test_full_orchestration():
    print("\n🕵️ VERIFYING FULL ORCHESTRATION FLOW")
    print("="*60)
    
    # 1. INITIAL REQUEST
    msg = "ola, analise esta foto na bronze"
    print(f"\n[USER]: {msg}")
    
    state = {
        "messages": [HumanMessage(content=msg)],
        "next_step": "",
        "worker_order": "",
        "user_id": "test_user"
    }
    
    # STEP 1: Supervisor
    print("\n[SUPERVISOR]: processing...")
    res = supervisor_node(state)
    state.update(res)
    print(f"Decision: {state['next_step']} | Order: {state['worker_order']}")
    
    # STEP 2: Ops
    if state["next_step"] == "ops":
        print("\n[OPS]: searching...")
        ops_res = await ops_node(state)
        new_msg = ops_res["messages"][-1]
        state["messages"].append(new_msg)
        print(f"Output: {new_msg.content}")
        
        # STEP 3: Supervisor again (process Ops result)
        print("\n[SUPERVISOR]: processing ops result...")
        res = supervisor_node(state)
        state.update(res)
        print(f"Decision: {state['next_step']} | Order: {state['worker_order']}")
        
        # STEP 4: Vision (process first image)
        if state["next_step"] == "vision":
            print("\n[VISION]: analyzing...")
            vis_res = await vision_node(state)
            new_msg = vis_res["messages"][-1]
            state["messages"].append(new_msg)
            print(f"Output: {new_msg.content}")
            
            # STEP 5: Supervisor again (continue queue)
            print("\n[SUPERVISOR]: processing vision result (queue check)...")
            res = supervisor_node(state)
            state.update(res)
            print(f"Decision: {state['next_step']} | Order: {state['worker_order']}")
            
            if "Remaining:" in state.get("worker_order", ""):
                 print("✅ SUCCESS: Supervisor is iterating correctly.")
            else:
                 print("⚠️ Finishing.")

if __name__ == "__main__":
    asyncio.run(test_full_orchestration())
