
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

async def reproduce_error():
    print("\n🕵️ REPRODUCING 500 ERROR")
    print("="*60)
    
    # Sequence of events from user report:
    # 1. "analise esta foto para mim" -> [OPS] -> Files listed
    # 2. "imagem OIP (8)" -> [OPS] -> No files found in silver
    # 3. "analise na bronze" -> ERROR 500
    
    history = [
        HumanMessage(content="analise esta foto para mim"),
        AIMessage(content="[OPS]: Files in bronze: cat.jpg.jpg, dog.jpg.jpg, gatito.jpg, martelo.webp, OIP (8).webp, plane.jpg.jpg"),
        HumanMessage(content="imagem OIP (8)"),
        AIMessage(content="[OPS]: No files found in silver."),
        HumanMessage(content="analise na bronze")
    ]
    
    state = {
        "messages": history,
        "next_step": "",
        "worker_order": "",
        "user_id": "test_user"
    }
    
    print("\n[STEP] Running Supervisor with 'analise na bronze'...")
    try:
        res = supervisor_node(state)
        print(f"Decision: {res.get('next_step')}")
        state.update(res)
        
        if res.get("next_step") == "ops":
            print("\n[STEP] Running Ops agent...")
            ops_res = await ops_node(state)
            print(f"Ops Result: {ops_res['messages'][-1].content}")
            
    except Exception as e:
        print(f"\n❌ CAUGHT ERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(reproduce_error())
