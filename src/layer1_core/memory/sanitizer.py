import re

class MemorySanitizer:
    """
    Zero-Leakage Policy: Intercepts data before indexing.
    """
    
    PATTERNS = {
        "email": (r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+', '[EMAIL]'),
        "phone": (r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b', '[PHONE]'),
        "api_key": (r'(sk-[a-zA-Z0-9]{32,})', '[API_KEY_REDACTED]'),
        "ip_address": (r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b', '[IP]')
    }

    @staticmethod
    def mask_sensitive_data(text: str) -> str:
        masked_text = text
        for label, (pattern, replacement) in MemorySanitizer.PATTERNS.items():
            masked_text = re.sub(pattern, replacement, masked_text)
        return masked_text
