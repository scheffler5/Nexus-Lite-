# --- CONFIG ---
import sys
import os

# Add Project Root to Path FIRST
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, ".."))
if project_root not in sys.path:
    sys.path.append(project_root)

import asyncio
from langchain_core.messages import HumanMessage
from src.layer3_swarm.graph import workflow, memory

async def run_cli():
    print("🤖 Nexus Swarm CLI (v3.0) - Connected to Graph")
    print("-------------------------------------------------")
    print("Type 'exit' to quit.\n")

    # Compile Graph
    app = workflow.compile(checkpointer=memory)
    
    # Thread Config (Simulating session)
    config = {"configurable": {"thread_id": "cli-user-1"}}

    while True:
        try:
            user_input = input("You > ")
            if user_input.lower() in ["exit", "quit"]:
                break
                
            if not user_input.strip():
                continue
            
            inputs = {"messages": [HumanMessage(content=user_input)]}
            
            print("  Thinking...", end="\r")
            
            async for event in app.astream(inputs, config=config):
                for key, value in event.items():
                    if 'messages' in value and value['messages']:
                        # The last message is usually the output of that node
                        last_msg = value['messages'][-1]
                        sender = key.upper()
                        print(f"\n[{sender}]: {last_msg.content}")

            print("\n")
            
        except KeyboardInterrupt:
            print("\nExiting...")
            break
        except Exception as e:
            print(f"\n❌ Error: {e}")

if __name__ == "__main__":
    try:
        if sys.platform == 'win32':
             asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
        asyncio.run(run_cli())
    except KeyboardInterrupt:
        pass
