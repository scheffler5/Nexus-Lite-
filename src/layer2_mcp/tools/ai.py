import json
from src.layer2_mcp.context import ctx
from src.layer2_mcp.security.middleware import nexus_interceptor

@nexus_interceptor("analyze_image_defects")
def analyze_image_defects(image_uri: str) -> str:
    """Runs Computer Vision model on a given image URI."""
    if not ctx.cv_model: 
        return json.dumps({"error": "Vision Engine not loaded", "status": "ERROR"})
    
    try:
        # Handle both direct paths and nexus:// URIs
        if image_uri.startswith("nexus://"):
            # Parse nexus URI: nexus://zone/file.jpg -> data/zone/file.jpg
            real_path = image_uri.replace("nexus://", "data/")
        else:
            # Already a direct path
            real_path = image_uri
        
        result = ctx.cv_model.predict(real_path)
        return json.dumps(result, indent=2)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return json.dumps({"error": str(e), "status": "ERROR"})

@nexus_interceptor("transcribe_audio")
def transcribe_audio(audio_uri: str) -> str:
    """[APP] Native Audio: Transcribes audio file (Whisper)."""
    # Note: Audio engine currently imported locally in server.py
    # Ideally should be in ctx, but sticking to logic:
    from src.layer1_core.engines.audio_engine import audio_engine
    return json.dumps({"text": audio_engine.transcribe(audio_uri)})

@nexus_interceptor("train_audio_model")
def train_audio_model(batch_id: str) -> str:
    """[ML] Trains a custom Whisper model (Fine-Tuning)."""
    from src.layer1_core.engines.factory import ModelFactory
    trainer = ModelFactory.get_trainer("whisper")
    result = trainer.train(data_path=f"gold/{batch_id}", params={"epochs": 5})
    return json.dumps(result)

@nexus_interceptor("query_external_llm")
def query_external_llm(prompt: str, provider: str = "auto") -> str:
    """[APP] Native Polyglot: External LLM (OpenAI/Gemini)."""
    from src.layer7_integration.app_tools import query_external_llm as _llm
    return _llm(prompt, provider)
