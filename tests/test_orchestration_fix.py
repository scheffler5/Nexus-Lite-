
import asyncio
import sys
import os
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from src.layer3_swarm.agents.supervisor.node import supervisor_node
from src.layer3_swarm.agents.ops.node import ops_node
from langchain_core.messages import HumanMessage, AIMessage
# Force UTF-8 for Windows Terminal
import io
import sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

async def test_orchestration():
    print("\n🕵️ VERIFYING ORCHESTRATION FIX")
    print("="*60)
    
    # Test Case 1: Greeting + Analysis request
    msg = "ola, analise a foto gabriel no bronze"
    print(f"User Message: '{msg}'")
    
    state = {
        "messages": [HumanMessage(content=msg)],
        "next_step": "",
        "worker_order": "",
        "user_id": "test_user"
    }
    
    print("\n[STEP 1] Running Supervisor...")
    try:
        res = supervisor_node(state)
    except Exception:
        import traceback
        traceback.print_exc()
        return
    print(f"Next Step: {res.get('next_step')}")
    print(f"Worker Order: {res.get('worker_order')}")
    
    if res.get("next_step") == "ops":
        print("✅ SUCCESS: Supervisor correctly routed to OPS despite the greeting.")
        
        # Now test OPS
        print("\n[STEP 2] Running Ops with Supervisor's order...")
        ops_state = {
            "messages": [HumanMessage(content=res.get("worker_order"))],
            "user_id": "test_user"
        }
        # We need brain to be working for this (Ollama must be up)
        try:
             ops_res = await ops_node(ops_state)
             ops_msg = ops_res["messages"][-1].content
             print(f"Ops Output: {ops_msg}")
             if "OPS_FOUND" in ops_msg:
                 print("✅ SUCCESS: Ops found the file using LLM intent.")
             else:
                 print("⚠️ Ops didn't find the file, but let's check the output.")
        except Exception as e:
             print(f"❌ Ops Failed (probably Ollama connection): {e}")
    else:
        print(f"❌ FAILURE: Supervisor routed to {res.get('next_step')}")

if __name__ == "__main__":
    asyncio.run(test_orchestration())
