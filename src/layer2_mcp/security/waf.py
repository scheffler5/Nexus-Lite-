from typing import Set, List, Dict
import datetime
import time
from collections import defaultdict
from .snitch import snitch

class NexusWAF:
    def __init__(self):
        # Rate Limiting Config
        self.request_window = 60  # Seconds
        self.max_requests = 100   # Max requests per window
        
        self.traffic_log: Dict[str, List[float]] = defaultdict(list)
        self.blocked_ips: Set[str] = set()
        
        # Threat Detection Patterns
        self.suspicious_patterns = [
            "DROP TABLE", "DELETE FROM", "system(", "/etc/passwd", 
            "shutdown", "ignore previous instructions", "act as a hacker"
        ]

    def is_blocked(self, user_id: str) -> bool:
        return user_id in self.blocked_ips

    def inspect_request(self, user_id: str, tool_name: str, arguments: str) -> dict:
        """Returns {'allow': bool, 'reason': str}"""
        
        # 1. Check Previous Blocks
        if user_id in self.blocked_ips:
            return {"allow": False, "reason": "BLOCKED_IP_PERMANENT"}

        # 2. Rate Limiting (Sliding Window)
        now = time.time()
        # Filter old requests
        self.traffic_log[user_id] = [t for t in self.traffic_log[user_id] if t > now - self.request_window]
        self.traffic_log[user_id].append(now)
        
        if len(self.traffic_log[user_id]) > self.max_requests:
            self.ban_user(user_id, f"DDOS: {len(self.traffic_log[user_id])} reqs/min")
            return {"allow": False, "reason": "RATE_LIMIT_EXCEEDED"}

        # 3. Payload Inspection (Pattern Matching)
        args_str = str(arguments).upper() # Normalize
        for pattern in self.suspicious_patterns:
            if pattern.upper() in args_str:
                self.ban_user(user_id, f"MALICIOUS_PAYLOAD: {pattern}")
                return {"allow": False, "reason": f"SECURITY_THREAT: {pattern}"}

        return {"allow": True, "reason": "OK"}

    def ban_user(self, user_id: str, reason="Manual Ban"):
        if user_id not in self.blocked_ips:
            self.blocked_ips.add(user_id)
            # Log to Snitch
            snitch.log_event("WAF", "BAN", {"user": user_id, "reason": reason})

    def unban_user(self, user_id: str):
        if user_id in self.blocked_ips:
            self.blocked_ips.remove(user_id)
            snitch.log_event("WAF", "UNBAN", {"user": user_id})

    # Legacy method support if needed by existing code, mapping to new logic
    def check_payload(self, payload: str) -> bool:
        """Legacy support wrapper."""
        res = self.inspect_request("unknown", "legacy_check", payload)
        return res["allow"]

# Global Instance
waf = NexusWAF()
