import os
import time
import json
import logging
from datetime import datetime

# Real ML Imports
try:
    import torch
    import torch.nn as nn
    import torch.optim as optim
    from torch.utils.data import Dataset, DataLoader
    from torchvision import models, transforms
    from PIL import Image
    ML_AVAILABLE = True
except ImportError as e:
    ML_AVAILABLE = False
    MISSING_LIB = str(e)

from .base import BaseTrainer

# Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ResNetTrainer")

class GoldLakeDataset(Dataset):
    """
    Custom Dataset that reads from the Nexus Gold Lake structure:
    gold/
      positive/
        {item_name}/
          {item_name}.jpg
          gold_verdict.json
      correction/
        {item_name}/
          {item_name}.jpg
          gold_verdict.json
    """
    def __init__(self, root_dir, transform=None):
        self.root_dir = root_dir
        self.transform = transform
        self.samples = []
        self.class_to_idx = {}
        self.classes = []
        
        self._scan_lake()
        
    def _scan_lake(self):
        classes_set = set()
        temp_samples = []
        
        # Scan Positive and Correction
        for category in ['positive', 'correction']:
            cat_path = os.path.join(self.root_dir, category)
            if not os.path.exists(cat_path): continue
            
            # Each subdir is an item
            for item_name in os.listdir(cat_path):
                item_path = os.path.join(cat_path, item_name)
                if not os.path.isdir(item_path): continue
                
                # Find the Verdict
                verdict_path = os.path.join(item_path, "gold_verdict.json")
                if not os.path.exists(verdict_path): continue
                
                try:
                    with open(verdict_path, 'r') as f:
                        data = json.load(f)
                        label = data.get("final_label")
                        
                    if not label: continue
                    
                    # Find the image
                    # Image name usually matches item_name, but extensions vary
                    image_path = None
                    for f in os.listdir(item_path):
                        if f.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp')) and f != "gold_verdict.json":
                            image_path = os.path.join(item_path, f)
                            break
                    
                    if image_path:
                        classes_set.add(label)
                        temp_samples.append((image_path, label))
                        
                except Exception as e:
                    logger.warning(f"Failed to load sample {item_name}: {e}")

        # Map classes to indices
        self.classes = sorted(list(classes_set))
        self.class_to_idx = {cls_name: i for i, cls_name in enumerate(self.classes)}
        
        # Finalize samples
        for img_path, label in temp_samples:
            self.samples.append((img_path, self.class_to_idx[label]))
            
        logger.info(f"📊 Dataset Loaded: {len(self.samples)} images, {len(self.classes)} classes: {self.classes}")

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        img_path, target = self.samples[idx]
        # Ensure RGB
        image = Image.open(img_path).convert("RGB")
        
        if self.transform:
            image = self.transform(image)
            
        return image, target


class ResNetTrainer(BaseTrainer):
    def __init__(self):
        self.models_dir = os.path.join(os.getcwd(), "data", "models", "vision")
        self.gold_dir = os.path.join(os.getcwd(), "data", "lake", "gold")
        os.makedirs(self.models_dir, exist_ok=True)
        
    def train(self, batch_id: str, epochs: int = 5):
        if not ML_AVAILABLE:
            error_msg = f"Missing ML libraries for Real Training: {MISSING_LIB}"
            logger.error(error_msg)
            return {"status": "error", "message": error_msg}
            
        logger.info(f"🧠 [TRAINER] Starting Real Fine-Tuning (Batch {batch_id})")
        
        # 1. Setup Data
        transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
        ])
        
        dataset = GoldLakeDataset(self.gold_dir, transform=transform)
        if len(dataset) == 0:
            logger.warning("Empty Custom Dataset. Skipping Training.")
            return {"status": "skipped", "reason": "no_data"}
            
        # Small batch size for stability with few samples
        dataloader = DataLoader(dataset, batch_size=4, shuffle=True)
        
        # 2. Setup Model
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        logger.info(f"   ⚙️ Device: {device}")
        
        # Load Pretrained ResNet
        try:
            model = models.resnet50(pretrained=True)
        except Exception as e:
            logger.error(f"Failed to download/load ResNet50: {e}")
            return {"status": "error", "message": "Model load failed"}
        
        # Freeze early layers
        for param in model.parameters():
            param.requires_grad = False
            
        # Replace Head
        num_ftrs = model.fc.in_features
        num_classes = len(dataset.classes)
        
        # Handle single-class case (need at least 2 outputs for CrossEntropy usually, or use BCE)
        # We will force 2 outputs if strictly 1 class to avoid crash, but it won't learn much.
        effective_classes = num_classes if num_classes > 1 else 2
        
        model.fc = nn.Linear(num_ftrs, effective_classes)
        model = model.to(device)
        
        criterion = nn.CrossEntropyLoss()
        # Optimize only the new head
        optimizer = optim.SGD(model.fc.parameters(), lr=0.001, momentum=0.9)
        
        # 3. Training Loop
        model.train()
        final_acc = 0.0
        
        for epoch in range(epochs):
            running_loss = 0.0
            correct = 0
            total = 0
            
            for inputs, labels in dataloader:
                inputs = inputs.to(device)
                labels = labels.to(device)
                
                optimizer.zero_grad()
                
                outputs = model(inputs)
                loss = criterion(outputs, labels)
                
                loss.backward()
                optimizer.step()
                
                running_loss += loss.item() * inputs.size(0)
                _, predicted = torch.max(outputs, 1)
                total += labels.size(0)
                correct += (predicted == labels).sum().item()
                
            epoch_loss = running_loss / len(dataset)
            epoch_acc = correct / total
            final_acc = epoch_acc
            logger.info(f"   Ep {epoch+1}/{epochs} - Loss: {epoch_loss:.4f} - Acc: {epoch_acc:.2%}")

        # 4. Save Model
        timestamp = int(time.time())
        model_name = f"resnet_tuned_{timestamp}.pt"
        save_path = os.path.join(self.models_dir, model_name)
        
        # Save state dict AND class mapping
        save_dict = {
            'model_state': model.state_dict(),
            'classes': dataset.classes,
            'timestamp': timestamp,
            'base_model': 'resnet50',
            'accuracy': final_acc
        }
        
        torch.save(save_dict, save_path)
        logger.info(f"✅ [TRAINER] Real Model Saved: {model_name}")
        
        return {
            "status": "success",
            "model": model_name,
            "path": save_path,
            "accuracy": final_acc,
            "classes": dataset.classes
        }

# Singleton
resnet_trainer = ResNetTrainer()
