from langchain_core.messages import HumanMessage, AIMessage
from src.layer3_swarm.tools.etl import EtlTools
from src.layer2_mcp.context import ctx

async def etl_node(state):
    """
    ETL Agent: Runs data pipelines.
    Logs execution to Memory for audit/failure tracking.
    """
    from src.layer3_swarm.brain import Brain
    brain = Brain(agent_name="etl")
    
    tools = EtlTools()
    messages = state.get("messages", [])
    last_msg = messages[-1].content
    
    output = "ETL_STANDBY"
    
    # Heuristic Trigger
    if "processar" in last_msg or "bronze" in last_msg or "etl" in last_msg.lower():
        print(f"   ⚙️ [ETL] Triggering Pipeline for: {last_msg}")
        
        # Trigger Pipeline
        # Mocking file input based on message or default
        result = tools.run_pipeline("bronze_silver", "data.csv", "batch_manual_1")
        output = f"Pipeline Status: {result}"
        
        # Memory Log
        if ctx.memory_hub:
            outcome = "success" if "SUCCESS" in str(result) or "completed" in str(result) else "failure"
            await ctx.memory_hub.remember(
                text=f"ETL Execution: {result}",
                metadata={"batch": "manual_1", "pipeline": "bronze_silver"},
                outcome=outcome,
                source_type="etl_agent"
            )
            print(f"      🧠 [ETL] Logged execution to Memory.")
            
    return {"messages": [AIMessage(content=output)]}
