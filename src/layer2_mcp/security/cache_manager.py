import os
import hashlib
import json
import functools

# Robust local caching library
# Reduces dependency on external Redis service for MVP/Local
try:
    from diskcache import Cache
except ImportError:
    Cache = None

class CacheManager:
    def __init__(self, cache_dir=".nexus_cache"):
        self.enabled = False
        if Cache:
            # Persistent cache on disk
            self.cache = Cache(cache_dir)
            self.enabled = True
        else:
            print("⚠️ DiskCache not installed. Caching DISABLED.")

    def _generate_key(self, tool_name, args, kwargs):
        """Creates a deterministic key for the request."""
        # Sort keys to ensure {"a":1, "b":2} == {"b":2, "a":1}
        payload = {
            "tool": tool_name,
            "args": args,
            "kwargs": kwargs
        }
        payload_str = json.dumps(payload, sort_keys=True, default=str)
        return hashlib.md5(payload_str.encode()).hexdigest()

    def get(self, tool_name, args, kwargs):
        if not self.enabled: return None
        key = self._generate_key(tool_name, args, kwargs)
        return self.cache.get(key)

    def set(self, tool_name, args, kwargs, value, ttl=3600):
        """Default TTL: 1 hour"""
        if not self.enabled: return
        key = self._generate_key(tool_name, args, kwargs)
        self.cache.set(key, value, expire=ttl)

nexus_cache = CacheManager()
