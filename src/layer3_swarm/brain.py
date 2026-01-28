import yaml
import logging
import os
import json

logger = logging.getLogger(__name__)

# --- CONFIG ---
GOVERNANCE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "layer6_governance")
AGENT_MODELS_PATH = os.path.join(GOVERNANCE_DIR, "agent_models.yaml")

from src.layer5_telemetry.cost_tracker import cost_tracker

class Brain:
    def __init__(self, agent_name=None, model_name=None, base_url=None):
        try:
            from src.layer7_integration.llm_bridge import LLMBridge
            self.bridge = LLMBridge()
            
            # Resolve Model Config
            self.agent_name = agent_name
            self.model = model_name
            self.provider = None
            self.url = base_url
            
            if agent_name:
                self._load_agent_config(agent_name)
            
            # Apply overrides
            if model_name: self.model = model_name
            if base_url: self.url = base_url
            
            self.online = True 
        except Exception as e:
            logger.error(f"Failed to load LLMBridge: {e}")
            self.online = False

    def _load_agent_config(self, agent_name):
        """Loads agent-specific LLM config from governance registry."""
        if not os.path.exists(AGENT_MODELS_PATH):
            logger.warning(f"Agent models config missing: {AGENT_MODELS_PATH}")
            return

        try:
            with open(AGENT_MODELS_PATH, "r", encoding="utf-8") as f:
                config = yaml.safe_load(f)
                
            agents_map = config.get("agents", {})
            default_config = config.get("default", {})
            
            agent_cfg = agents_map.get(agent_name, default_config)
            
            raw_model = agent_cfg.get("model")
            self.provider = agent_cfg.get("provider")
            self.url = agent_cfg.get("base_url") or default_config.get("base_url")
            
            # Resolve Alias via Bridge
            self.model = self.bridge.resolve_model(raw_model, self.provider)
            
            logger.info(f"🧠 [BRAIN] Agent '{agent_name}' resolved to {self.model} via {self.provider}")
            
        except Exception as e:
            logger.error(f"Error loading agent config for {agent_name}: {e}")

    def think(self, system_prompt, user_message, format="json"):
        """
        Legacy untyped think method.
        """
        if not self.online:
            raise ConnectionError(f"Brain is OFFLINE. Bridge failed to load.")
            
        result = self.bridge.request(
            system_prompt, 
            user_message, 
            format,
            model=self.model,
            provider=self.provider,
            base_url=self.url
        )
        if result is None:
            raise ConnectionError(f"Brain received NO RESPONSE from Bridge (Provider: {self.provider}).")
            
        # TRACK COST
        try:
            # Estimate tokens: 1 token ~= 4 chars
            in_len = len(str(system_prompt)) + len(str(user_message))
            out_len = len(str(result))
            cost_tracker.track_usage(
                agent=self.agent_name or "unknown",
                provider=self.provider or "unknown",
                model=self.model or "unknown",
                input_tokens=int(in_len / 4),
                output_tokens=int(out_len / 4)
            )
        except Exception as e:
            logger.warning(f"Failed to track usage: {e}")

        return result

    def think_structured(self, pydantic_model, system_prompt, user_message):
        """
        Guarantees response matches the Pydantic Model.
        """
        if not self.online:
             raise ConnectionError(f"Brain is OFFLINE.")
            
        schema = pydantic_model.model_json_schema()
        
        # Enforce Schema in Prompt
        detailed_prompt = (
            f"{system_prompt}\n\n"
            f"CRITICAL INSTRUCTION: You MUST respond with a valid JSON object strictly matching this schema:\n"
            f"{json.dumps(schema, indent=2)}\n\n"
            f"IMPORTANT: Do NOT output the schema itself. Output an INSTANCE of the schema.\n"
            f"Do not include markdown blocks (```json). Just the raw JSON string."
        )
        
        # Try up to 2 times
        for attempt in range(2):
            response_json = self.bridge.request(detailed_prompt, user_message, format="json")
            
            if response_json is None:
                continue

            # Validation logic
            try:
                if isinstance(response_json, dict):
                    # Check if LLM returned the schema instead of instance
                    if "properties" in response_json and "type" in response_json:
                        logger.warning(f"LLM returned schema instead of instance. Retrying...")
                        continue
                    
                    # TRACK COST (Dict)
                    try:
                        in_len = len(detailed_prompt) + len(user_message)
                        out_len = len(json.dumps(response_json))
                        cost_tracker.track_usage(
                            agent=self.agent_name or "unknown",
                            provider=self.provider or "unknown",
                            model=self.model or "unknown",
                            input_tokens=int(in_len / 4),
                            output_tokens=int(out_len / 4)
                        )
                    except Exception as e:
                        logger.warning(f"Failed to track structured usage: {e}")

                    return pydantic_model.model_validate(response_json)
                else: 
                    # TRACK COST (JSON String)
                    try:
                        in_len = len(detailed_prompt) + len(user_message)
                        out_len = len(json.dumps(response_json))
                        cost_tracker.track_usage(
                            agent=self.agent_name or "unknown",
                            provider=self.provider or "unknown",
                            model=self.model or "unknown",
                            input_tokens=int(in_len / 4),
                            output_tokens=int(out_len / 4)
                        )
                    except Exception as e:
                        logger.warning(f"Failed to track structured usage: {e}")

                    return pydantic_model.model_validate_json(json.dumps(response_json))
                     
            except Exception as e:
                logger.warning(f"Validation failed (Attempt {attempt+1}): {e}")
                logger.warning(f"Validation failed (Attempt {attempt+1}): {e}")
        
        # Fallback if all fails
        logger.error("Structured output failed. Returning mock/error.")
        raise ValueError("Structured output failed after retries.")

    def _execute_request(self, system_prompt, user_message, format="json"):
        """internal request handler - now delegates to bridge"""
        return self.think(system_prompt, user_message, format)

