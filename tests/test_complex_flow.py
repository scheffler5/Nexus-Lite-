import asyncio
import sys
import os
import json
from pathlib import Path
from unittest.mock import MagicMock

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from src.layer2_mcp.context import ctx
from src.layer3_swarm.agents.ops.node import ops_node
from src.layer3_swarm.agents.vision.node import vision_node
from src.layer3_swarm.agents.etl.node import etl_node
from langchain_core.messages import HumanMessage

async def run_complex_flow():
    print("\n🌪️ STARTING COMPLEX SWARM WORKFLOW TEST")
    print("="*60)

    # 1. SETUP INFRASTRUCTURE
    print("[1] Initializing Infrastructure...")
    ctx.load_engines()
    
    # Mock Structurer to intercept Active Learning calls
    mock_structurer = MagicMock()
    ctx.structurer = mock_structurer
    print("✅ Infrastructure Ready (Structurer Mocked).")

    # 2. SUPERVISOR -> OPS (Find Image)
    print("\n[2] STEP: Supervisor asks OPS to find defect image.")
    ops_instruction = "Find image of defect in silver zone"
    print(f"   👮 [SUPERVISOR] Command: {ops_instruction}")
    
    ops_state = {"messages": [HumanMessage(content=ops_instruction)]}
    ops_res = await ops_node(ops_state)
    ops_output = ops_res['messages'][0].content
    print(f"   🔧 [OPS] Output: {ops_output}")
    
    # Simulation: Ops returns a file path (mocked finding for test deterministic flow)
    found_image = "nexus://silver/defect.jpg"
    print(f"   ✅ [OPS] Found: {found_image}")

    # 3. SUPERVISOR -> VISION (Analyze Image)
    print("\n[3] STEP: Supervisor asks VISION to analyze the image.")
    vision_instruction = f"Analyze {found_image} and check for defects."
    print(f"   👮 [SUPERVISOR] Command: {vision_instruction}")
    
    vision_state = {"messages": [HumanMessage(content=vision_instruction)]}
    vision_res = await vision_node(vision_state)
    vision_output = vision_res['messages'][0].content
    print(f"   👁️ [VISION] Output: {vision_output}")

    # 4. VERIFY ACTIVE LEARNING (Feedback Loop)
    print("\n[4] STEP: Verifying Active Learning Feedback Loop.")
    # Check if ingest_gold_sample was called on the mock
    if mock_structurer.ingest_gold_sample.called:
        call_args = mock_structurer.ingest_gold_sample.call_args[0][0]
        print(f"   ✅ [FEEDBACK] Vision Agent triggered auto-feedback to Gold Layer.")
        print(f"   📝 [PAYLOAD] {json.dumps(call_args, indent=2)}")
    else:
        print(f"   ❌ [FEEDBACK] Vision Agent DID NOT trigger feedback.")
        # Note: Vision node only triggers if detections > 0. 
        # The dummy image analysis might return 0 detections if using the mock/random logic.
        # If so, we'll manually simulate a detection for the test if needed, 
        # OR ensure the vision tool returns a detection. 
        # For now, let's see what happens.

    # 5. SUPERVISOR -> ETL (Upgrade Data)
    print("\n[5] STEP: Supervisor triggers ETL (Bronze -> Silver).")
    etl_instruction = "Run pipeline bronze_silver to upgrade data."
    print(f"   👮 [SUPERVISOR] Command: {etl_instruction}")
    
    etl_state = {"messages": [HumanMessage(content=etl_instruction)]}
    etl_res = await etl_node(etl_state)
    etl_output = etl_res['messages'][0].content
    print(f"   ⚙️ [ETL] Output: {etl_output}")

    # 6. AUTO-TUNING TRIGGER
    print("\n[6] STEP: Verifying Auto-Tuning Trigger.")
    # In a real scenario, this would check the content of the Gold layer or a flag.
    # Here checking if the feedback mechanism was engaged is a proxy for the tuning trigger ready state.
    if mock_structurer.ingest_gold_sample.called:
        print(f"   ✅ [TUNING] New Gold sample available. Auto-Tuning condition MET.")
    else:
        print(f"   ⚠️ [TUNING] No new samples. Tuning condition NOT met.")

    print("\n🎉 COMPLEX WORKFLOW TEST COMPLETE")
    print("="*60)

if __name__ == "__main__":
    asyncio.run(run_complex_flow())
