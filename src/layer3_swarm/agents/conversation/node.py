import os
import yaml
from langchain_core.messages import AIMessage
from src.layer3_swarm.brain import Brain
from src.layer2_mcp.context import ctx
import re
# --- CONFIGURAÇÃO ---
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROMPTS_PATH = os.path.join(CURRENT_DIR, "prompts.yaml")

def load_prompts():
    if not os.path.exists(PROMPTS_PATH): 
        return {"conversation": "You are a helpful assistant."}
    with open(PROMPTS_PATH, "r", encoding="utf-8") as f: 
        return yaml.safe_load(f)

async def conversation_node(state):
    """
    Agente de Conversação: Lida com chat geral, saudações e dúvidas.
    Também processa resultados de análise de imagem do Vision agent.
    """
    messages = state.get("messages", [])
    worker_order = state.get("worker_order", "")
    last_msg = messages[-1].content if messages else ""
    
    # Init Brain & Prompts
    brain = Brain(agent_name="conversation") 
    prompts = load_prompts()
    sys_prompt = prompts.get("conversation", "You are Nexus, a helpful AI assistant.")
    
    # Check if this is a Vision analysis result
    if "Explain vision analysis:" in worker_order and "Metadata:" in last_msg:
        print(f"   🖼️ [CHAT] Processing vision analysis result...")
        
        # Extract metadata path from Vision agent message
        import re
        import json
        
        # Updated Regex: Capture everything until newline, handling spaces in filenames
        metadata_match = re.search(r'Metadata:\s*(.+)', last_msg)
        if metadata_match:
            metadata_path = metadata_match.group(1).strip()
            # If path ends with a period (common in sentence ending), remove it
            if metadata_path.endswith('.') and not metadata_path.endswith('.json'):
                metadata_path = metadata_path[:-1]
            
            try:
                # Read metadata file
                with open(metadata_path, 'r', encoding='utf-8') as f:
                    metadata = json.load(f)
                
                # Extract key information
                image_file = metadata.get('file_analyzed', 'unknown')
                detected_class = metadata.get('class', 'unknown')
                confidence = metadata.get('confidence', 0.0)
                model_used = metadata.get('strategy_used', 'unknown')
                top_5 = metadata.get('top_5', [])
                
                # Create context for LLM to generate friendly response
                context = f"""
The vision system analyzed the image '{image_file}' and detected:
- Main classification: {detected_class} (confidence: {confidence:.1%})
- Model used: {model_used}
- Top 5 predictions:
"""
                for i, pred in enumerate(top_5[:5], 1):
                    context += f"\n  {i}. {pred.get('class', 'unknown')}: {pred.get('confidence', 0):.1%}"
                
                # Ask LLM to create a friendly, conversational response
                response = brain.think(
                    system_prompt="""You are Nexus, a friendly AI assistant. 
You just analyzed an image using computer vision. 
Create a natural, conversational response explaining what you found in the image.
Be enthusiastic and helpful. Mention the confidence level naturally.
Keep it concise (2-3 sentences).""",
                    user_message=context,
                    format="text"
                )
                
                print(f"   ✅ [CHAT] Created user-friendly response for vision analysis")
                
            except Exception as e:
                print(f"   ⚠️ [CHAT] Failed to read metadata: {e}")
                response = f"I analyzed the image, but had trouble reading the detailed results. The analysis was saved to {metadata_path}."
        else:
            response = "I completed the image analysis, but couldn't find the metadata file."
    
    else:
        # Regular conversation
        print(f"   💬 [CHAT] Responding to user...")
        
        # Generate conversational response
        response = brain.think(
            system_prompt=sys_prompt,
            user_message=last_msg,
            format="text"
        )

        # --- FACT EXTRACTION ---
        try:
            # 1. Name Extractor
            name_patterns = [
                r"(?i)my name is\s+([a-zA-Z]+)",
                r"(?i)i am\s+([a-zA-Z]+)",
                r"(?i)call me\s+([a-zA-Z]+)"
            ]
            for pattern in name_patterns:
                match = re.search(pattern, last_msg)
                if match:
                    name = match.group(1)
                    print(f"   🧠 [MEMORY] Detected User Name: {name}")
                    await ctx.memory_hub.remember(
                        text=f"The user's name is {name}.",
                        metadata={"type": "user_fact", "key": "name", "value": name},
                        source_type="conversation_agent"
                    )
                    break
        except Exception as e:
            print(f"   ⚠️ [MEMORY] Extraction failed: {e}")
    
    # If the response is a dict (error or unexpected), stringify it
    if isinstance(response, dict):
        response = response.get("response", str(response))

    return {"messages": [AIMessage(content=response)]}
