import sys
import os
import logging

# Set PYTHONPATH
sys.path.append(os.getcwd())

from src.layer3_swarm.brain import Brain

# Setup logging
logging.basicConfig(level=logging.INFO)

def test_resolution():
    print("\n--- Verificando Resolução de Modelos por Agente ---\n")
    
    # 1. Supervisor -> Alias 'externo' (deve resolver dinamicamente para o modelo do .env)
    b_sup = Brain(agent_name="supervisor")
    expected_external_model = b_sup.bridge.external_model
    print(f"Agent: supervisor -> Alias: externo -> Model Resolved: {b_sup.model}, Provider: {b_sup.provider}")
    assert b_sup.model == expected_external_model
    assert b_sup.provider == "openai"
    
    # 2. Vision -> Llama
    b_vis = Brain(agent_name="vision")
    print(f"Agent: vision -> Model: {b_vis.model}, Provider: {b_vis.provider}")
    assert b_vis.model == "llama3.2"
    assert b_vis.provider == "ollama"
    
    # 3. ETL -> Llama
    b_etl = Brain(agent_name="etl")
    print(f"Agent: etl -> Model: {b_etl.model}, Provider: {b_etl.provider}")
    assert b_etl.model == "llama3.2"
    assert b_etl.provider == "ollama"
    
    # 4. Unknown -> Default (Llama)
    b_unk = Brain(agent_name="unknown_agent")
    print(f"Agent: unknown -> Model: {b_unk.model}, Provider: {b_unk.provider}")
    assert b_unk.model == "llama3.2"
    assert b_unk.provider == "ollama"

    print("\n✅ Resolução de modelos verificada com sucesso!")

if __name__ == "__main__":
    try:
        test_resolution()
    except AssertionError as e:
        print(f"\n❌ Falha na verificação: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Erro Inesperado: {e}")
        sys.exit(1)
