import os
import threading
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import sys

# Ensure project root is in path for imports if run standalone (though usually imported by service.py)
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, "../../../"))
if project_root not in sys.path:
    sys.path.append(project_root)

# Adiciona src ao path para suportar imports 'from nexus...' (legado/interno)
src_path = os.path.join(project_root, "src")
if src_path not in sys.path:
    sys.path.append(src_path)

# Import Server Tool directly (Internal Call)
try:
    from src.layer2_mcp.server import submit_background_job
except ImportError:
    submit_background_job = None
    print("WARNING: Server tools not found.")

# Import Notification Service
try:
    from src.layer4_ops.integrations.notifications import notification_service
except ImportError:
    notification_service = None

# Pasta vigiada (Raiz Gold)
WATCH_DIR = os.path.abspath(os.path.join(project_root, "data", "lake", "gold"))

class NewDataHandler(FileSystemEventHandler):
    def on_created(self, event):
        if event.is_directory: return
        # Now we only care about the human verdict file to avoid multiple triggers per item
        if not event.src_path.endswith('gold_verdict.json'): return

        # Path structure: .../gold/{type}/{item_name}/gold_verdict.json
        # Parent = {item_name}
        # Grandparent = {type} (positive/correction)
        
        path_parts = event.src_path.replace("\\", "/").split("/")
        # Assumption: standard path length implies parts[-2] is item, parts[-3] is type
        
        try:
            item_name = path_parts[-2]
            task_group = path_parts[-3] # positive or correction
        except IndexError:
            return

        if task_group not in ['positive', 'correction']:
            return

        print(f"👀 [Watcher] Novo veredicto ({task_group}) para '{item_name}' em: {event.src_path}")
        
        # Dispara o Job de Fine-Tuning Async
        if submit_background_job:
            try:
                task_type = f"tune_{task_group}"
                # Batch ID is now the item name
                resp = submit_background_job(task_name=task_type, batch_id=item_name)
                print(f"   🚀 Trigger Response: {resp}")
                
                # Success Notification
                if notification_service:
                    notification_service.send_alert(
                        channel="discord",
                        severity="INFO",
                        message=f"🎨 Active Learning Triggered: {item_name} ({task_group})"
                    )
            except Exception as e:
                print(f"❌ [Watcher] Failed to submit job: {e}")
                if notification_service:
                    notification_service.send_alert(
                        channel="discord",
                        severity="CRITICAL",
                        message=f"🔥 Watcher Automation Failed for {item_name}: {str(e)}"
                    )
        else:
            print(f"⚠️ [Watcher] Submit Tool not available. Ignoring {event.src_path}")

class BucketWatcherService:
    def __init__(self):
        self.observer = Observer()
        os.makedirs(WATCH_DIR, exist_ok=True)
        self.is_running = False

    def start(self):
        if self.is_running: return
        
        event_handler = NewDataHandler()
        # Enable recursive to see inside gold/{type}/{item}/
        self.observer.schedule(event_handler, WATCH_DIR, recursive=True)
        self.observer.start()
        self.is_running = True
        print(f"👁️ [Automation] Watcher ativo em: {WATCH_DIR}")

    def stop(self):
        if not self.is_running: return
        self.observer.stop()
        self.observer.join()
        self.is_running = False

watcher_service = BucketWatcherService()
