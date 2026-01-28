import os
import json
import logging
from datetime import datetime
from threading import Lock
from pathlib import Path

logger = logging.getLogger("Nexus.CostTracker")

class CostTracker:
    """
    Tracks token usage and calculates costs for LLM interactions.
    Persists data to JSONL for auditability.
    """
    
    def __init__(self, data_dir="data/telemetry"):
        self.data_dir = data_dir
        self.usage_file = os.path.join(data_dir, "token_usage.jsonl")
        self.routing_file = os.path.join(data_dir, "routing_events.jsonl")
        self._lock = Lock()
        
        os.makedirs(data_dir, exist_ok=True)
        
        # Default Pricing (Per 1k tokens)
        self.pricing = {
            "openai": {
                "gpt-4o": {"input": 0.005, "output": 0.015},
                "gpt-4-turbo": {"input": 0.01, "output": 0.03},
                "gpt-3.5-turbo": {"input": 0.0005, "output": 0.0015}
            },
            "anthropic": {
                "claude-3-opus": {"input": 0.015, "output": 0.075},
                "claude-3-sonnet": {"input": 0.003, "output": 0.015}
            },
            "ollama": {
                # Simulated Pricing (as requested by user)
                # Mimics roughly GPT-4o-mini / Standard API rates for visibility
                "default": {"input": 0.005, "output": 0.015}
            }
        }

    def _get_price(self, provider: str, model: str) -> dict:
        """Get pricing for provider/model"""
        prov = self.pricing.get(provider.lower(), {})
        # Try exact model match
        if model in prov:
            return prov[model]
        # Try partial match (e.g. gpt-4o-2024...)
        for k, v in prov.items():
            if k in model:
                return v
        # Default to whatever "default" is, or zero
        return prov.get("default", {"input": 0.0, "output": 0.0})

    def track_usage(self, agent: str, provider: str, model: str, input_tokens: int, output_tokens: int):
        """Record a detailed usage event"""
        price = self._get_price(provider, model)
        cost = (input_tokens / 1000 * price["input"]) + (output_tokens / 1000 * price["output"])
        
        entry = {
            "timestamp": datetime.now().isoformat(),
            "type": "usage",
            "agent": agent,
            "provider": provider,
            "model": model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "cost_usd": round(cost, 6)
        }
        
        with self._lock:
            with open(self.usage_file, "a") as f:
                f.write(json.dumps(entry) + "\n")
                
    def track_routing(self, source: str, target: str, thread_id: str = "unknown"):
        """Record a routing event between agents"""
        entry = {
            "timestamp": datetime.now().isoformat(),
            "type": "routing",
            "source": source,
            "target": target,
            "thread_id": thread_id
        }
        
        with self._lock:
            with open(self.routing_file, "a") as f:
                f.write(json.dumps(entry) + "\n")

    def get_aggregated_cost(self) -> float:
        """Calculate total accumulated cost"""
        total = 0.0
        if not os.path.exists(self.usage_file):
            return 0.0
            
        try:
            with open(self.usage_file, "r") as f:
                for line in f:
                    try:
                        data = json.loads(line)
                        total += data.get("cost_usd", 0.0)
                    except:
                        continue
        except Exception as e:
            logger.error(f"Error reading cost file: {e}")
            
        return total

    def get_routing_stats(self) -> dict:
        """Get stats on agent interactions"""
        stats = {} # "source->target": count
        if not os.path.exists(self.routing_file):
            return {}
            
        try:
            with open(self.routing_file, "r") as f:
                for line in f:
                    try:
                        data = json.loads(line)
                        key = f"{data['source']}->{data['target']}"
                        stats[key] = stats.get(key, 0) + 1
                    except:
                        continue
        except Exception:
            pass
            
        return stats

# Global Singleton
cost_tracker = CostTracker()
