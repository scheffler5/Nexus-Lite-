import json
from src.layer2_mcp.context import ctx
from src.layer2_mcp.security.middleware import nexus_interceptor
from src.layer2_mcp.security.waf import waf

def get_waf_status() -> str:
    """Returns blocked IPs and traffic stats."""
    return json.dumps({
        "blocked_ips": list(waf.blocked_ips),
        "active_requests": len(waf.traffic_log)
@nexus_interceptor("submit_background_job")
def submit_background_job(job_type: str, payload: str) -> str:
    """Submits a job to the background worker (Redis/Celery)."""
    return json.dumps({"job_id": "mock_job_123", "status": "queued", "type": job_type})

def security_action_ban(user_id: str) -> str:
    """Forcefully bans a User ID or IP."""
    waf.ban_user(user_id)
    return json.dumps({"status": "banned", "user": user_id})

@nexus_interceptor("report_external_incident")
def report_external_incident(source_app: str, ip_address: str, payload: str, severity: str) -> str:
    """Reports a security incident."""
    jailbreak_keywords = ["ignore previous instructions", "act as a hacker", "system override"]
    if any(k in payload.lower() for k in jailbreak_keywords):
        waf.ban_user(ip_address) 
        return json.dumps({
            "alert": "CRITICAL", 
            "action": "BANNED", 
            "ip": ip_address, 
            "reason": "Jailbreak attempt"
        })
    return json.dumps({"status": "logged", "threat": "none"})

@nexus_interceptor("execute_safe_python")
def execute_safe_python(code: str) -> str:
    """Executes Python code in a secure Docker Sandbox."""
    from src.layer2_mcp.security.sandbox import sandbox
    result = sandbox.run_code(code)
    return json.dumps(result, indent=2)

@nexus_interceptor("create_api_access")
def create_api_access(client_name: str, permission_level: str = "read_only") -> str:
    """[ADMIN] Generates a new Secure API Key for an external client."""
    from src.layer7_integration.tools import create_api_access as _gen_key
    return _gen_key(client_name, permission_level)

@nexus_interceptor("register_webhook")
def register_webhook(event: str, target_url: str) -> str:
    """[ADMIN] Registers a Webhook URL for system events."""
    from src.layer7_integration.tools import register_webhook as _reg_hook
    return _reg_hook(event, target_url)
