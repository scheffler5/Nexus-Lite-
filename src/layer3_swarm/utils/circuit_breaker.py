"""
Circuit Breaker Pattern for Supervisor
Detecta loops infinitos e aborta graciosamente
"""
from typing import Dict, List, Optional
from datetime import datetime, timedelta

class CircuitBreaker:
    """
    Detecta padrões de loop no roteamento de agentes.
    
    Exemplo de loop:
    Supervisor → ETL → Critic → Supervisor → ETL → Critic → Supervisor (LOOP!)
    """
    
    def __init__(self, max_repeats: int = 3, window_seconds: int = 60):
        """
        Args:
            max_repeats: Número máximo de vezes que o mesmo agente pode ser chamado
            window_seconds: Janela de tempo para considerar loop
        """
        self.max_repeats = max_repeats
        self.window = timedelta(seconds=window_seconds)
        self.history: List[Dict] = []
    
    def record_routing(self, from_agent: str, to_agent: str, reason: str = ""):
        """Registra um roteamento"""
        self.history.append({
            "from": from_agent,
            "to": to_agent,
            "reason": reason,
            "timestamp": datetime.now()
        })
        
        # Limpar histórico antigo
        self._cleanup_old_history()
    
    def _cleanup_old_history(self):
        """Remove entradas antigas da janela de tempo"""
        cutoff = datetime.now() - self.window
        self.history = [h for h in self.history if h["timestamp"] > cutoff]
    
    def detect_loop(self) -> Optional[Dict]:
        """
        Detecta se há um loop no roteamento.
        
        Returns:
            Dict com informações do loop ou None se não houver loop
        """
        if len(self.history) < self.max_repeats:
            return None
        
        # Verificar padrão repetitivo nos últimos N roteamentos
        recent = self.history[-self.max_repeats:]
        
        # Caso 1: Mesmo agente de destino repetido
        to_agents = [h["to"] for h in recent]
        if len(set(to_agents)) == 1:
            return {
                "type": "same_destination",
                "agent": to_agents[0],
                "count": len(to_agents),
                "pattern": " → ".join([h["from"] for h in recent] + [recent[-1]["to"]])
            }
        
        # Caso 2: Padrão cíclico (A → B → A → B → A)
        if len(recent) >= 4:
            pattern = [h["to"] for h in recent[-4:]]
            if pattern[0] == pattern[2] and pattern[1] == pattern[3]:
                return {
                    "type": "cyclic_pattern",
                    "agents": [pattern[0], pattern[1]],
                    "count": 2,
                    "pattern": " → ".join(pattern)
                }
        
        return None
    
    def should_abort(self) -> bool:
        """Verifica se deve abortar execução"""
        loop = self.detect_loop()
        return loop is not None
    
    def get_loop_info(self) -> Optional[str]:
        """Retorna informação formatada sobre o loop"""
        loop = self.detect_loop()
        if not loop:
            return None
        
        if loop["type"] == "same_destination":
            return (f"🔴 LOOP DETECTADO: Agente '{loop['agent']}' foi chamado "
                   f"{loop['count']}x seguidas. Padrão: {loop['pattern']}")
        elif loop["type"] == "cyclic_pattern":
            return (f"🔴 LOOP CÍCLICO DETECTADO: Alternando entre "
                   f"{loop['agents'][0]} ↔ {loop['agents'][1]}. Padrão: {loop['pattern']}")
        
        return "🔴 LOOP DETECTADO (tipo desconhecido)"
    
    def reset(self):
        """Reseta o histórico"""
        self.history = []
    
    def get_stats(self) -> Dict:
        """Retorna estatísticas do circuit breaker"""
        if not self.history:
            return {"total_routings": 0, "agents": {}}
        
        agents = {}
        for h in self.history:
            agents[h["to"]] = agents.get(h["to"], 0) + 1
        
        return {
            "total_routings": len(self.history),
            "agents": agents,
            "window_start": self.history[0]["timestamp"].isoformat() if self.history else None,
            "window_end": self.history[-1]["timestamp"].isoformat() if self.history else None
        }
