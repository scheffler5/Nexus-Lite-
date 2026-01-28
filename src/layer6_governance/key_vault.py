import os
try:
    from dotenv import load_dotenv
except ImportError:
    # Fallback if python-dotenv not installed
    def load_dotenv(path): pass

class KeyVault:
    """
    Gerenciador de Segredos Híbrido:
    1. Tenta carregar do arquivo .env (Dev Local)
    2. Lê de Variáveis de Ambiente (Docker/Prod)
    """
    def __init__(self):
        self._load_local_env()

    def _load_local_env(self):
        # Tenta localizar o .env na raiz do projeto
        # Current: src/layer6_governance/key_vault.py
        current_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.abspath(os.path.join(current_dir, "../../../"))
        env_path = os.path.join(project_root, ".env")
        
        if os.path.exists(env_path):
            print(f"🔓 [KeyVault] Carregando segredos de: {env_path}")
            load_dotenv(env_path)
        
    def get_secret(self, key: str, default: str = None) -> str:
        # Prioridade: Env Var (que agora inclui o que foi carregado do .env)
        val = os.environ.get(key, default)
        if val is None:
             # Opcional: Logar warning apenas se não for uma verificação opcional
             pass
        return val

# Singleton
key_vault = KeyVault()
