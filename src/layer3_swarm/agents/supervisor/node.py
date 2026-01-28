import os
import yaml
import re
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from src.layer3_swarm.brain import Brain
from src.layer3_swarm.brain import Brain
from src.layer3_swarm.utils.circuit_breaker import CircuitBreaker
from src.layer5_telemetry.cost_tracker import cost_tracker

# Global Circuit Breaker instance
circuit_breaker = CircuitBreaker(max_repeats=3, window_seconds=60)

# --- CONFIGURAÇÃO ---
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROMPTS_PATH = os.path.join(CURRENT_DIR, "prompts.yaml")

def load_prompts():
    if not os.path.exists(PROMPTS_PATH): 
        print(f"⚠️ Prompt file missing: {PROMPTS_PATH}")
        return {}
    with open(PROMPTS_PATH, "r", encoding="utf-8") as f: return yaml.safe_load(f)

def extract_filename(text: str):
    """Extrai nome de arquivo do texto (ex: vendas.csv, server.log)"""
    match = re.search(r'(\w+\.(?:csv|json|xlsx|txt|log|parquet))', text.lower())
    return match.group(1) if match else None

def supervisor_node(state):
    """
    Nó Decisor: Implementa a lógica de orquestração via LLM (Brain)
    """
    messages = state.get("messages", [])
    if not messages: return {"messages": [SystemMessage(content="Nexus OS Online.")]}
    
    last_msg_obj = messages[-1]
    last_msg = last_msg_obj.content
    
    # Init Brain & Prompts
    brain = Brain(agent_name="supervisor")
    prompts = load_prompts()
    supervisor_prompt = prompts.get("supervisor", "You are a router.")
    
    print(f"\n🧠 [SUPERVISOR]: Analisando: '{last_msg[:60]}...'")
    
    next_step = "END"
    worker_order = ""
    
    # Circuit Breaker Loop Check
    if circuit_breaker.should_abort():
        return {"messages": [HumanMessage(content="LOOP_DETECTED")], "next_step": "END"}


    # --- ROUTING LOGIC ---
    
    # 1. OPS Return - Route based on file type (Priority)
    if "OPS_FOUND_MULTIPLE:" in last_msg:
        # Multiple files found - extract list
        files_str = last_msg.replace("OPS_FOUND_MULTIPLE:", "").strip()
        files = [f.strip() for f in files_str.split(",")]
        
        # Process first file and store rest for next iteration
        first_file = files[0]
        remaining = files[1:] if len(files) > 1 else []
        
        print(f"   👉 [AUTO] Processing {len(files)} files. Starting with: {os.path.basename(first_file)}")
        
        # Check if it's an image
        if any(ext in first_file.lower() for ext in ['.jpg', '.jpeg', '.png', '.bmp', '.gif', '.webp']):
            order = f"Analyze image at {first_file}"
            if remaining:
                order += f" | Remaining: {','.join(remaining)}"
            
            # TRACK ROUTING
            cost_tracker.track_routing(source="supervisor", target="vision", thread_id=state.get("thread_id", "unknown"))
            return {"next_step": "vision", "worker_order": order}
        else:
            # TRACK ROUTING
            cost_tracker.track_routing(source="supervisor", target="etl", thread_id=state.get("thread_id", "unknown"))
            return {"next_step": "etl", "worker_order": first_file}

    elif "OPS_FOUND:" in last_msg:
        found_path = last_msg.replace("OPS_FOUND:", "").strip()
        
        # Check if it's an image file -> route to Vision
        if any(ext in found_path.lower() for ext in ['.jpg', '.jpeg', '.png', '.bmp', '.gif', '.webp']):
            print(f"   👉 [AUTO] Ops encontrou imagem. Roteando para VISION.")
            # TRACK ROUTING
            cost_tracker.track_routing(source="supervisor", target="vision", thread_id=state.get("thread_id", "unknown"))
            return {"next_step": "vision", "worker_order": f"Analyze image at {found_path}"}
        else:
            # Data files -> route to ETL
            print(f"   👉 [AUTO] Ops encontrou arquivo. Roteando para ETL.")
            # TRACK ROUTING
            cost_tracker.track_routing(source="supervisor", target="etl", thread_id=state.get("thread_id", "unknown"))
            return {"next_step": "etl", "worker_order": found_path}

    # 2. Check if it's a final AI response (after checking for intermediate results)
    if isinstance(last_msg_obj, AIMessage):
        # NEW: Check if there was a queue in the worker_order field
        current_order = state.get("worker_order", "")
        if "Remaining:" in current_order:
            remaining_part = current_order.split("Remaining:")[-1].strip()
            files = [f.strip() for f in remaining_part.split(",")]
            
            if files:
                next_file = files[0]
                rest = files[1:] if len(files) > 1 else []
                
                print(f"   👉 [AUTO] Continuing queue. Next: {os.path.basename(next_file)} ({len(rest)} left)")
                
                # Check if it's an image
                if any(ext in next_file.lower() for ext in ['.jpg', '.jpeg', '.png', '.bmp', '.gif', '.webp']):
                    order = f"Analyze image at {next_file}"
                    if rest:
                        order += f" | Remaining: {','.join(rest)}"
                    return {
                        "next_step": "vision", 
                        "worker_order": order,
                        "messages": [AIMessage(content=f"Supervisor continuing: {order}")]
                    }
                else:
                    order = next_file
                    if rest:
                        order += f" | Remaining: {','.join(rest)}"
                    return {
                        "next_step": "etl", 
                        "worker_order": order,
                        "messages": [AIMessage(content=f"Supervisor continuing: {order}")]
                    }


        # Check if this is a Vision agent response
        if "Analysis Result:" in last_msg and "Metadata:" in last_msg:
            print("   👉 [AUTO] Vision analysis complete. Roteando para CONVERSATION para resposta ao usuário.")
            # TRACK ROUTING
            cost_tracker.track_routing(source="supervisor", target="conversation", thread_id=state.get("thread_id", "unknown"))
            return {
                "next_step": "conversation", 
                "worker_order": f"Explain vision analysis: {last_msg}"
            }
        
        print("   ✅ [SUPERVISOR] Resposta de Agente detectada. Aprovando e Finalizando.")
        return {"next_step": "END", "worker_order": ""}

    # 3. Heuristics for direct routing
    filename = extract_filename(last_msg)
    if filename and any(x in last_msg.lower() for x in ["processar", "etl", "csv"]):
        print(f"   🔍 [AUTO] Arquivo detectado. Roteando para OPS para busca.")
        # TRACK ROUTING
        cost_tracker.track_routing(source="supervisor", target="ops", thread_id=state.get("thread_id", "unknown"))
        return {"next_step": "ops", "worker_order": f"FIND: {filename}"}
        
    # 4. Brain Decision for new requests
    from src.layer3_swarm.schemas import SupervisorDecision
    decision = brain.think_structured(
        pydantic_model=SupervisorDecision,
        system_prompt=supervisor_prompt,
        user_message=last_msg
    )
    
    if decision:
        next_step = decision.next_agent
        worker_order = decision.worker_order or last_msg
        print(f"   🧠 [BRAIN]: Routing to {next_step.upper()}")
        
        # TRACK ROUTING
        cost_tracker.track_routing(source="supervisor", target=next_step, thread_id=state.get("thread_id", "unknown"))
    else:
        # Default safety
        next_step = "END"

    return {
        "next_step": next_step,
        "worker_order": worker_order
    }

