import re

class PIIRedactor:
    def __init__(self):
        self.patterns = {
            "CPF": r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b",
            "EMAIL": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",
            # Simple Credit Card (16 digits with or without separators)
            "CREDIT_CARD": r"\b(?:\d{4}[-\s]?){3}\d{4}\b"
        }

    def redact(self, text: str) -> str:
        """
        Scans text for PII patterns and replaces them with [REDACTED_{TYPE}].
        """
        if not isinstance(text, str):
            return text
            
        redacted_text = text
        
        for pii_type, pattern in self.patterns.items():
            def replacement(match):
                # Keep first 2 chars for context if possible (optional security trade-off)
                # Here we fully redact for maximum security "Fortress Mode"
                return f"[REDACTED_{pii_type}]"
            
            redacted_text = re.sub(pattern, replacement, redacted_text)
            
        return redacted_text

redactor = PIIRedactor()
