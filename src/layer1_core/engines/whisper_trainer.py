import os
import time
import json
import logging
from typing import Any, List, Dict
from datetime import datetime

# Real ML Imports
try:
    import torch
    from torch.utils.data import Dataset, DataLoader
    from transformers import (
        WhisperProcessor, 
        WhisperForConditionalGeneration,
        Seq2SeqTrainingArguments,
        Seq2SeqTrainer
    )
    import librosa
    ML_AVAILABLE = True
except ImportError as e:
    ML_AVAILABLE = False
    MISSING_LIB = str(e)

from .base import BaseTrainer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("WhisperTrainer")

class GoldAudioDataset(Dataset):
    """
    Dataset for Whisper Fine-Tuning.
    Scans gold/{positive|correction}/{item} for:
    - {item}.wav (or .mp3, .m4a)
    - gold_verdict.json (containing 'transcription' or 'text' field)
    """
    def __init__(self, root_dir, processor, sample_rate=16000):
        self.root_dir = root_dir
        self.processor = processor
        self.sample_rate = sample_rate
        self.samples = []
        
        self._scan_lake()

    def _scan_lake(self):
        # Scan Positive and Correction
        for category in ['positive', 'correction']:
            cat_path = os.path.join(self.root_dir, category)
            if not os.path.exists(cat_path): continue
            
            for item_name in os.listdir(cat_path):
                item_path = os.path.join(cat_path, item_name)
                if not os.path.isdir(item_path): continue
                
                # Check for verdict with transcription
                verdict_path = os.path.join(item_path, "gold_verdict.json")
                if not os.path.exists(verdict_path): continue
                
                try:
                    with open(verdict_path, 'r') as f:
                        data = json.load(f)
                        # Expecting 'final_label' to be the transcription text for audio tasks?
                        # Or maybe a specific 'transcription' field?
                        # Using 'final_label' as generic truth.
                        text = data.get("final_label") or data.get("transcription")
                        
                    if not text: continue
                    
                    # Find Audio File
                    audio_path = None
                    for f in os.listdir(item_path):
                        if f.lower().endswith(('.wav', '.mp3', '.m4a', '.flac')):
                            audio_path = os.path.join(item_path, f)
                            break
                    
                    if audio_path:
                        self.samples.append((audio_path, text))
                        
                except Exception as e:
                    logger.warning(f"Failed to load audio sample {item_name}: {e}")

        logger.info(f"🎤 Audio Dataset Loaded: {len(self.samples)} samples")

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        audio_path, text = self.samples[idx]
        
        # Load Audio
        # Librosa loads as float32, usually normalized
        audio, _ = librosa.load(audio_path, sr=self.sample_rate)
        
        # Process Input Features
        input_features = self.processor(audio, sampling_rate=self.sample_rate, return_tensors="pt").input_features
        
        # Process Labels
        labels = self.processor(text=text, return_tensors="pt").input_ids
        
        return {
            "input_features": input_features[0],
            "labels": labels[0]
        }

class WhisperTrainer(BaseTrainer):
    def __init__(self):
        # Save to data/models/audio
        self.models_dir = os.path.join(os.getcwd(), "data", "models", "audio")
        self.gold_dir = os.path.join(os.getcwd(), "data", "lake", "gold")
        os.makedirs(self.models_dir, exist_ok=True)
        
    def train(self, batch_id: str, intensity: int = 1) -> Any:
        """
        Train Whisper Model.
        Intensity (1-5) determines epochs and learning rate.
        """
        if not ML_AVAILABLE:
            error_msg = f"Missing libraries for Whisper Training: {MISSING_LIB}"
            logger.error(error_msg)
            return {"status": "error", "message": error_msg}
            
        logger.info(f"🎧 [WHISPER] Starting Fine-Tuning (Intensity: {intensity})")
        
        # Config based on Intensity
        # 1: Quick update (1 epoch)
        # 5: Deep learn (10 epochs)
        epochs = intensity * 2
        lr = 1e-5 * intensity
        
        device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info(f"   ⚙️ Device: {device} | Epochs: {epochs}")

        try:
            # Load Model & Processor (Using 'tiny' for resource efficiency as planned)
            model_id = "openai/whisper-tiny"
            processor = WhisperProcessor.from_pretrained(model_id)
            model = WhisperForConditionalGeneration.from_pretrained(model_id)
            model.to(device)
            
            # Prepare Data
            dataset = GoldAudioDataset(self.gold_dir, processor)
            if len(dataset) == 0:
                logger.warning("Empty Audio Dataset. Skipping.")
                return {"status": "skipped", "reason": "no_data"}

            # Data Collator (Padding)
            def collate_fn(batch):
                return {
                    "input_features": torch.stack([x["input_features"] for x in batch]).to(device),
                    "labels": torch.nn.utils.rnn.pad_sequence([x["labels"] for x in batch], batch_first=True, padding_value=-100).to(device)
                }
            
            # Using Custom Loop for Transparency/Control (Simpler than Trainer boilerplate for this MVP)
            # But Trainer is more robust. Let's use a simple Loop since we want to handle 'intensity' dynamically.
            
            model.train()
            optimizer = torch.optim.AdamW(model.parameters(), lr=lr)
            dataloader = DataLoader(dataset, batch_size=2, shuffle=True, collate_fn=collate_fn)
            
            final_loss = 0.0
            
            for epoch in range(epochs):
                running_loss = 0.0
                for batch in dataloader:
                    optimizer.zero_grad()
                    
                    outputs = model(
                        input_features=batch["input_features"],
                        labels=batch["labels"]
                    )
                    
                    loss = outputs.loss
                    loss.backward()
                    optimizer.step()
                    
                    running_loss += loss.item()
                    
                avg_loss = running_loss / len(dataloader)
                final_loss = avg_loss
                logger.info(f"   Ep {epoch+1}/{epochs} - Loss: {avg_loss:.4f}")
            
            # Save
            timestamp = int(time.time())
            save_path = os.path.join(self.models_dir, f"whisper_tuned_{timestamp}")
            model.save_pretrained(save_path)
            processor.save_pretrained(save_path)
            
            logger.info(f"✅ [WHISPER] Model Saved: {save_path}")
            
            return {
                "status": "success", 
                "model_path": save_path, 
                "metrics": {"final_loss": final_loss}
            }
            
        except Exception as e:
            logger.error(f"Whisper Training Failed: {e}")
            return {"status": "error", "message": str(e)}

# Singleton
whisper_trainer = WhisperTrainer()
