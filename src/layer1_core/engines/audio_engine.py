import os
import wave
from nexus.layer7_integration.adapters.service_factory import ServiceFactory

class AudioEngine:
    """
    Layer 1 Engine for Audio Processing.
    Handles file validation, metadata extraction, and calls Layer 7 adapters.
    """
    def __init__(self):
        self.provider = ServiceFactory.get_audio_provider()

    def transcribe(self, audio_uri: str) -> str:
        """
        Transcribes audio from a file URI (nexus:// or absolute path).
        """
        # Basic parsing (assume absolute path for now unless resolver used)
        real_path = audio_uri
        if audio_uri.startswith("nexus://"):
             # In a real engine, we'd use ResourceResolver here. 
             # For simplicity in this layer 1, we expect absolute paths mainly
             pass

        if not os.path.exists(real_path):
            return f"Error: File not found at {real_path}"

        # Get metadata (basic VAD check usually requires reading frames)
        # Here we just pass to provider
        result = self.provider.transcribe_file(real_path)
        return result.get("text", "")

    def detect_silence(self, audio_path: str) -> bool:
        """
        Simple energy-based VAD (Voice Activity Detection) simulation.
        Future: Use webrtcvad
        """
        try:
            with wave.open(audio_path, "rb") as wf:
                # Basic check: if file is too small or header only, assume silence
                if wf.getnframes() < 100:
                    return True
            return False
        except Exception:
            return True # If can't read, treat as silence/error

audio_engine = AudioEngine()
