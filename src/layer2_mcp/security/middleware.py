import functools
import time
import sys
import os
from .waf import waf
from .snitch import snitch
from .access_control import security

# Import Logic from Layer 6
try:
    from src.layer6_governance.guardrails import validate_guardrails
except ImportError:
    # Fallback if imports messy
    def validate_guardrails(t, a, k): return True, ""

def nexus_interceptor(tool_name: str, required_role: str = "ENGINEER"):
    """
    Decorator that acts as the Security Gateway for MCP Tools.
    1. WAF Inspection (Anti-Imjection, Rate Limit, IP Ban).
    2. RBAC Access Control.
    3. Audit Logging (Snitch).
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # 1. Identity (In a real scenario, this comes from context/token)
            # For local MCP, we assume a default user or get from env
            from src.layer6_governance.key_vault import key_vault
            user_id = "USER_SYSTEM" 
            user_role = key_vault.get_secret("NEXUS_ROLE", "ENGINE")  # Default: ENGINE (permite Bronze→Silver)
            
            # --- 2. WAF CHECK (The Shield) ---
            payload = f"Args: {str(args)} Kwargs: {str(kwargs)}"
            security_check = waf.inspect_request(user_id, tool_name, payload)
            
            if not security_check['allow']:
                reason = security_check['reason']
                error_msg = f"⛔ ACCESS DENIED: {reason}"
                # Log attempt
                snitch.log_event(tool_name, "BLOCKED", {"reason": reason, "user": user_id}, 0)
                return error_msg

            # --- 2.2 GUARDRAILS (The Rails) ---
            is_safe, guard_msg = validate_guardrails(tool_name, args, kwargs)
            if not is_safe:
                snitch.log_event(tool_name, "BLOCKED_GUARDRAIL", {"reason": guard_msg, "user": user_id}, 0)
                return f"⛔ GUARDRAIL BLOCKED: {guard_msg}"

            # --- 2.5 CACHE CHECK (The RAM) ---
            # Skip cache for file listing operations and vision analysis (need real-time data)
            non_cacheable_tools = ["list_lake_files", "scan_client_infrastructure", "analyze_image_defects"]
            
            if tool_name not in non_cacheable_tools:
                from .cache_manager import nexus_cache
                cached_result = nexus_cache.get(tool_name, args, kwargs)
                if cached_result:
                    snitch.log_event(tool_name, "CACHE_HIT", {}, 0.001)
                    # Ensure we still redact cached sensitive data
                    result = cached_result
                    if isinstance(result, str):
                        from .redactor import redactor
                        result = redactor.redact(result)
                    return result

            # --- 3. RBAC CHECK (The Lock) ---
            if not security.verify_access(user_role, tool_name):
                 reason = f"Role '{user_role}' cannot execute '{tool_name}'"
                 snitch.log_event(tool_name, "BLOCKED_RBAC", {"reason": reason, "user": user_id}, 0)
                 return f"⛔ PERMISSION DENIED: {reason}"

            # --- 4. EXECUTION ---
            start_time = time.time()
            status = "SUCCESS"
            result_details = {}
            
            try:
                result = func(*args, **kwargs)
                
                # Don't cache file listing operations (need real-time data)
                if tool_name not in non_cacheable_tools:
                    nexus_cache.set(tool_name, args, kwargs, result) # Update Cache
                
                # Preview result for log (truncate)
                res_str = str(result)
                result_details = {"args": str(kwargs), "result_preview": res_str[:200]}
            except Exception as e:
                result = f"INTERNAL TOOL ERROR: {str(e)}"
                status = "ERROR"
                result_details = {"args": str(kwargs), "error": str(e)}
            
            duration = time.time() - start_time
            
            # --- 5. LOGGING (The Snitch) ---
            snitch.log_event(tool_name, status, result_details, duration)
            
            # --- 6. PII REDACTION (The Mask) ---
            # Protection Layer: Ensure no sensitive data leaks back to the LLM
            from .redactor import redactor
            if isinstance(result, str):
                result = redactor.redact(result)
            
            return result
        return wrapper
    return decorator
