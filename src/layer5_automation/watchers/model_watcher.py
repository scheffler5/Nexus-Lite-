import os
import time
import threading
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import sqlite3
import sys

# Ensure backend root is in path to import 'app'
# This is a bit hacky but ensures standalone robustness or when imported from main
try:
    from app.core.database import DB_PATH
except ImportError:
    # Fallback or try to find it if running standalone (unlikely for this service)
    # Using the hardcoded path found in database.py as absolute fallback/truth
    DB_PATH = r"c:\Users\gabri\Documents\Projeto Nexus 2.0\data\nexus.db"

class ModelEventHandler(FileSystemEventHandler):
    def on_created(self, event):
        if event.is_directory:
            return
            
        filename = os.path.basename(event.src_path)
        if not filename.endswith((".gguf", ".bin", ".pt", ".safetensors")):
            return

        print(f"⚡ [LAYER 5] New Brain Detected: {filename}")
        self._register_model(filename)

    def on_deleted(self, event):
        if event.is_directory:
            return
            
        filename = os.path.basename(event.src_path)
        if not filename.endswith((".gguf", ".bin", ".pt", ".safetensors")):
            return

        print(f"🗑️ [LAYER 5] Model Deletion Detected: {filename}")
        self._remove_model(filename)

    def _register_model(self, filename):
        for attempt in range(3):
            try:
                # Add timeout and check_same_thread=False for robustness
                conn = sqlite3.connect(DB_PATH, timeout=10, check_same_thread=False)
                cursor = conn.cursor()
                
                model_id = filename.split('.')[0].lower() # simple ID generation
                name = filename.replace("_", " ").title()
                
                # Check if exists
                cursor.execute("SELECT id FROM models WHERE id = ?", (model_id,))
                if cursor.fetchone():
                    print(f"   ℹ️ Model {model_id} already registered. Updating status...")
                    cursor.execute("UPDATE models SET status = 'ACTIVE' WHERE id = ?", (model_id,))
                else:
                    print(f"   ✨ Registering new Neural Engine: {name}")
                    cursor.execute("""
                        INSERT INTO models (id, name, provider, parameters, status, context_window)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (model_id, name, 'Local/Ollama', 'Unknown', 'ACTIVE', 32000))
                    
                conn.commit()
                conn.close()
                print(f"   ✅ Database updated. Agent configuration unlocked for: {model_id}")
                break

            except sqlite3.OperationalError as e:
                # If DB is locked, wait and retry
                print(f"   ⏳ [LAYER 5] DB Locked, retrying ({attempt+1}/3)...")
                time.sleep(1)
            except Exception as e:
                print(f"   ⚠️ [LAYER 5 ERROR] Failed to register model: {e}")
                break

    def _remove_model(self, filename):
        for attempt in range(3):
            try:
                conn = sqlite3.connect(DB_PATH, timeout=10, check_same_thread=False)
                cursor = conn.cursor()
                
                model_id = filename.split('.')[0].lower()
                
                # Check if exists
                cursor.execute("SELECT id FROM models WHERE id = ?", (model_id,))
                if cursor.fetchone():
                    cursor.execute("DELETE FROM models WHERE id = ?", (model_id,))
                    print(f"   ❌ Unregistered Neural Engine: {model_id}")
                else:
                    print(f"   ℹ️ Model {model_id} clean up skipped (not found in DB).")
                    
                conn.commit()
                conn.close()
                break
                
            except sqlite3.OperationalError:
                print(f"   ⏳ [LAYER 5] DB Locked, retrying ({attempt+1}/3)...")
                time.sleep(1)
            except Exception as e:
                print(f"   ⚠️ [LAYER 5 ERROR] Failed to remove model: {e}")
                break

class ModelDiscoveryService:
    def __init__(self, watch_dir):
        self.watch_dir = watch_dir
        self.observer = Observer()

    def start(self):
        if not os.path.exists(self.watch_dir):
            os.makedirs(self.watch_dir, exist_ok=True)
            
        event_handler = ModelEventHandler()
        self.observer.schedule(event_handler, self.watch_dir, recursive=False)
        self.observer.start()
        print(f"👁️ [LAYER 5] Model Watcher Active on: {self.watch_dir}")
        
    def stop(self):
        self.observer.stop()
        self.observer.join()
