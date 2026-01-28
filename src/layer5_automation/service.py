import time
import sys
import os
import logging
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from apscheduler.schedulers.background import BackgroundScheduler

# --- CONFIGURAÇÃO DE PATH ---
current_dir = os.path.dirname(os.path.abspath(__file__))
# layer5 -> nexus -> src -> RAIZ
project_root = os.path.abspath(os.path.join(current_dir, "../../../"))
if project_root not in sys.path:
    sys.path.append(project_root)

# Adiciona src ao path para suportar imports 'from nexus...' (legado/interno)
src_path = os.path.join(project_root, "src")
if src_path not in sys.path:
    sys.path.append(src_path)

# Importa os Motores do Core
from src.nexus.layer1_core.pipelines.mining import miner
# from src.nexus.layer1_core.engines.dvc_engine import dvc
from src.nexus.settings import LAKE_PATH
from src.nexus.layer5_automation.bucket_watcher import watcher_service

# Configura Log
logging.basicConfig(level=logging.INFO, format='%(asctime)s - [AUTOMAÇÃO] - %(message)s')

# --- 1. O GATILHO (TRIGGER - Watchdog) ---
class SmartBronzeTrigger(FileSystemEventHandler):
    """
    Dispatcher Inteligente:
    - Analisa formato do arquivo (MIME/Extensão)
    - Roteia para o Agente/Engine correto (Vision vs Miner)
    - Salva metadados na Silver para orquestração
    """
    
    def on_created(self, event):
        if event.is_directory: return
        
        filename = os.path.basename(event.src_path)
        if filename.startswith(".") or filename.startswith("_"): return

        logging.info(f"⚡ TRIGGER DETECTADO: Novo arquivo '{filename}' na Bronze.")
        
        try:
            # 1. Identificação do Tipo
            file_ext = os.path.splitext(filename)[1].lower()
            
            # 2. Roteamento Dinâmico
            if file_ext in ['.jpg', '.jpeg', '.png', '.bmp', '.gif']:
                self.handle_image(event.src_path, filename)
            elif file_ext in ['.log', '.txt', '.csv']:
                self.handle_structured_data(event.src_path, filename)
            else:
                logging.warning(f"⚠️ Formato desconhecido '{file_ext}'. Enviando para Triage Humana.")
                # TODO: Mover para pasta 'quarantine' ou notificar via MCP
                
        except Exception as e:
            logging.error(f"   ❌ Falha no Smart Trigger: {e}")

    def handle_image(self, filepath, filename):
        logging.info(f"   🤖 Acionando VISION ENGINE (ResNet) para: {filename}...")
        try:
            # Lazy Import para economizar memória se não for usado
            from src.nexus.layer1_core.engines.vision_engine import cv_model
            
            # Analisa
            result = cv_model.predict(filepath)
            
            # Persiste Resultado na Silver (Metadados para Orquestração)
            import json
            silver_path = os.path.join(LAKE_PATH, "silver", "vision_metadata")
            os.makedirs(silver_path, exist_ok=True)
            
            meta_file = os.path.join(silver_path, f"{filename}.json")
            with open(meta_file, 'w') as f:
                json.dump(result, f, indent=2)
                
            logging.info(f"   👁️ Visão Computacional Concluída. Classificação: {result.get('detections', 'N/A')}")
            logging.info(f"   💾 Metadados salvos em: {meta_file}")
            
        except Exception as e:
            logging.error(f"   ❌ Erro no Vision Agent: {e}")

    def handle_structured_data(self, filepath, filename):
        logging.info(f"   📄 Acionando MINER PIPELINE para logs: {filename}...")
        # Nota: Passamos o nome do arquivo, o miner sabe buscar na bronze
        result = miner.run_bronze_to_silver(f"nexus://bronze/{filename}")
        logging.info(f"   ✅ Ação Executada: {result}")

# --- 2. O AGENDADOR (SCHEDULER - Cron) ---
def scheduled_kpi_update():
    """Tarefa que roda periodicamente (ex: Fechamento Diário)."""
    logging.info("⏰ EVENTO AGENDADO: Iniciando Geração de KPIs (Silver -> Gold)...")
    try:
        result = miner.run_silver_to_gold()
        logging.info(f"   ✅ KPIs Atualizados: {result}")
    except Exception as e:
        logging.error(f"   ❌ Erro no Agendamento: {e}")

# --- 3. PROCESSO PRINCIPAL (DAEMON / API INTEGRATION) ---
def start_background_services():
    """
    Inicia os serviços de automação (Watchdog + Scheduler) em background (non-blocking).
    Retorna (observer, scheduler) para que possam ser parados no shutdown.
    """
    logging.info("🚀 INICIANDO NEXUS AUTOMATION SERVICE (Background Mode)...")
    
    observer = Observer()
    scheduler = BackgroundScheduler()
    
    try:
        # A. Configura o Watchdog (Trigger) - Bronze
        logging.info("   [DEBUG] Setting up Bronze Watcher...")
        bronze_path = os.path.join(LAKE_PATH, "bronze")
        os.makedirs(bronze_path, exist_ok=True)
        
        event_handler = SmartBronzeTrigger()
        observer.schedule(event_handler, bronze_path, recursive=False)
        observer.start()
        logging.info(f"👀 Vigiando pasta (Background): {bronze_path}")
    except Exception as e:
        logging.error(f"❌ CRITICAL ERROR IN BRONZE WATCHER: {e}")
        # Continue to see if others work

    try:
        # B. Configura o Scheduler (Relógio)
        logging.info("   [DEBUG] Setting up Scheduler...")
        scheduler.add_job(scheduled_kpi_update, 'interval', seconds=60)
        scheduler.start()
        logging.info("⏳ Agendador iniciado (Ciclo: 60s)")
    except Exception as e:
        logging.error(f"❌ CRITICAL ERROR IN SCHEDULER: {e}")

    # try:
    #     # C. Inicia o Watcher de Treinamento (Swarm Trigger)
    #     logging.info("   [DEBUG] Setting up Gold Watcher...")
    #     watcher_service.start()
    #     logging.info(f"👁️ Vigiando Gold (Positive/Correction) (Background)")
    # except Exception as e:
    #      logging.error(f"❌ CRITICAL ERROR IN GOLD WATCHER: {e}")
    pass

    return observer, scheduler, watcher_service

def start_automation_service():
    """Modo Standalone (Blocking)"""
    observer, scheduler, _ = start_background_services()
    
    # C. Watcher já iniciado no background
    # watcher_service.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
        scheduler.shutdown()
        watcher_service.stop()
        logging.info("🛑 Serviço de Automação Parado.")
    observer.join()

if __name__ == "__main__":
    start_automation_service()
