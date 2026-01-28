import os
import requests
import json
import logging
from src.layer6_governance.key_vault import key_vault

logger = logging.getLogger(__name__)

class LLMBridge:
    """
    Bridge para conexões com LLMs (Locais e Externas).
    Lida com a lógica de roteamento entre Ollama e APIs de terceiros.
    """
    def __init__(self):
        # Carrega configurações prioritárias da Layer 7
        self._load_layer7_config()
        
        self.provider = self.config.get("LLM_PROVIDER", "ollama").lower()
        self.local_model = self.config.get("LLM_MODEL_NAME", "llama3.2")
        self.local_url = self.config.get("LLM_BASE_URL", "http://localhost:11434")
        
        self.external_key = self.config.get("EXTERNAL_LLM_API_KEY")
        self.external_model = self.config.get("EXTERNAL_LLM_MODEL", "gpt-4o")
        self.external_url = self.config.get("EXTERNAL_LLM_BASE_URL", "https://api.openai.com/v1")

    def _load_layer7_config(self):
        """
        Carrega o .env específico da Layer 7 se existir.
        Caso contrário, usa o KeyVault global.
        """
        self.config = {}
        layer7_env = os.path.join(os.path.dirname(__file__), ".env")
        
        if os.path.exists(layer7_env):
            try:
                from dotenv import dotenv_values
                self.config = dotenv_values(layer7_env)
                logger.info(f"🔓 [Layer7] Configurações carregadas de: {layer7_env}")
            except ImportError:
                # Fallback manual simplificado se não tiver python-dotenv
                with open(layer7_env, 'r') as f:
                    for line in f:
                        if '=' in line and not line.startswith('#'):
                            k, v = line.strip().split('=', 1)
                            self.config[k] = v
        
        # Merge com KeyVault (KeyVault tem prioridade global se definido em env vars)
        for key in ["LLM_PROVIDER", "LLM_MODEL_NAME", "LLM_BASE_URL", "EXTERNAL_LLM_API_KEY"]:
            vault_val = key_vault.get_secret(key)
            if vault_val:
                self.config[key] = vault_val

    def resolve_model(self, model, provider=None):
        """Resolves aliases like 'externo' or 'local' to actual model names."""
        target_provider = provider or self.provider
        if model in ["externo", "external"]:
            return self.external_model
        if model == "local":
            return self.local_model
        return model or (self.external_model if target_provider != "ollama" else self.local_model)

    def request(self, system_prompt, user_message, format="json", model=None, provider=None, base_url=None):
        """
        Roteia a requisição prioritariamente para o provedor externo se solicitado ou se houver chave.
        """
        target_provider = provider or self.provider
        target_model = self.resolve_model(model, target_provider)
        target_url = base_url or (self.external_url if target_provider != "ollama" else self.local_url)

        # 1. Tentativa com LLM Externa
        if target_provider != "ollama":
            logger.info(f"🌐 [BRIDGE] Tentando LLM Externa ({target_model}) via {target_provider}...")
            result = self._call_external_openai(system_prompt, user_message, format, model=target_model, base_url=target_url)
            if result and "error" not in str(result).lower():
                return result
            logger.warning(f"⚠️ [BRIDGE] Falha na LLM Externa {target_model}. Acionando Fallback Local...")

        # 2. Fallback para Ollama Local
        logger.info(f"🏠 [BRIDGE] Usando Ollama Local ({target_model})...")
        return self._call_ollama(system_prompt, user_message, format, model=target_model, base_url=target_url)

    def _call_ollama(self, system_prompt, user_message, format="json", model=None, base_url=None):
        target_url = base_url or self.local_url
        target_model = model or self.local_model
        
        url = f"{target_url}/api/generate"
        prompt = f"System: {system_prompt}\nUser: {user_message}"
        
        payload = {
            "model": target_model,
            "prompt": prompt,
            "stream": False
        }
        
        if format == "json":
            payload["format"] = "json"
        
        try:
            response = requests.post(url, json=payload, timeout=90)
            response.raise_for_status()
            result = response.json()
            text = result.get("response", "")
            return self._parse_response(text, format)
        except Exception as e:
            logger.error(f"Erro no Ollama: {e}")
            return None

    def _call_external_openai(self, system_prompt, user_message, format="json", model=None, base_url=None):
        if not self.external_key:
            logger.error("EXTERNAL_LLM_API_KEY não configurada.")
            return None
            
        target_url = base_url or self.external_url
        target_model = model or self.external_model
        
        url = f"{target_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.external_key}",
            "Content-Type": "application/json"
        }
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message}
        ]
        
        payload = {
            "model": target_model,
            "messages": messages,
            "temperature": 0.1
        }
        
        if format == "json":
            payload["response_format"] = {"type": "json_object"}

        try:
            response = requests.post(url, json=payload, headers=headers, timeout=60)
            response.raise_for_status()
            result = response.json()
            text = result["choices"][0]["message"]["content"]
            return self._parse_response(text, format)
        except Exception as e:
            logger.error(f"Erro na LLM Externa ({target_model}): {e}")
            return None

    def _parse_response(self, text, format):
        if format == "json":
            try:
                # Remove markdown blocks if present
                clean_text = text.replace("```json", "").replace("```", "").strip()
                return json.loads(clean_text)
            except json.JSONDecodeError:
                logger.error(f"Falha ao parsear JSON: {text}")
                return {"error": "Invalid JSON", "raw": text}
        return text
