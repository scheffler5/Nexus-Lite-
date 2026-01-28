import os
import sys
from src.layer6_governance.key_vault import key_vault
from src.layer1_core.memory import get_memory_hub

class NexusContext:
    def __init__(self):
        self.project_root = self._find_project_root()
        self.data_path = os.path.join(self.project_root, "data")
        self.resolver = None
        self.memory_hub = get_memory_hub() # RAG 2.0 Hub
        
        # Internal Cache for Lazy Loading
        self._miner = None
        self._dvc = None
        self._cv_model = None
        self._structurer = None
        self._rag_engine = None
        self._web_scraper = None
        self._db_engine = None
        self._notification_service = None

    def _find_project_root(self):
        current = os.path.dirname(os.path.abspath(__file__))
        return os.path.abspath(os.path.join(current, "../../"))

    def load_engines(self):
        """
        No longer eagerly loads engines. 
        Just verifies environment or logs start.
        """
        print("⚙️ Nexus Lite: Lazy Loading Enabled. Engines will start on demand.", file=sys.stderr)

    # --- LAZY LOADED ENGINES ---

    @property
    def miner(self):
        if self._miner is None:
            try:
                from src.layer1_core.pipelines.log_miner import LogMiner
                self._miner = LogMiner()
                print("✅ Miner: ONLINE (Lazy Loaded)", file=sys.stderr)
            except Exception as e:
                print(f"❌ Miner: OFFLINE ({e})", file=sys.stderr)
        return self._miner

    @property
    def dvc(self):
        if self._dvc is None:
            try:
                from src.layer1_core.engines.dvc_engine import DVCEngine
                self._dvc = DVCEngine()
                print("✅ DVC Engine: ONLINE (Lazy Loaded)", file=sys.stderr)
            except Exception as e:
                print(f"❌ DVC Engine: OFFLINE ({e})", file=sys.stderr)
        return self._dvc

    @property
    def cv_model(self):
        if self._cv_model is None:
            try:
                from src.layer1_core.engines.vision_engine import cv_model
                self._cv_model = cv_model
                print("✅ Vision Engine: ONLINE (Lazy Loaded)", file=sys.stderr)
            except Exception as e:
                print(f"❌ Vision Engine: OFFLINE ({e})", file=sys.stderr)
        return self._cv_model

    @property
    def structurer(self):
        if self._structurer is None:
            try:
                from src.layer1_core.pipelines.training_structurer import TrainingStructurer
                self._structurer = TrainingStructurer()
                print("✅ Structurer: ONLINE (Lazy Loaded)", file=sys.stderr)
            except Exception as e:
                print(f"❌ Structurer: OFFLINE ({e})", file=sys.stderr)
        return self._structurer

    @structurer.setter
    def structurer(self, value):
        self._structurer = value

    @property
    def rag_engine(self):
        if self._rag_engine is None:
            try:
                from src.layer1_core.engines.rag_engine import rag
                self._rag_engine = rag
                print("✅ RAG Engine: ONLINE (Lazy Loaded)", file=sys.stderr)
            except Exception as e:
                print(f"❌ RAG Engine: OFFLINE ({e})", file=sys.stderr)
        return self._rag_engine

    @property
    def web_scraper(self):
        if self._web_scraper is None:
            try:
                from src.layer1_core.engines.web_scraper import web_scraper
                self._web_scraper = web_scraper
                print("✅ Web Scraper: ONLINE (Lazy Loaded)", file=sys.stderr)
            except Exception as e:
                print(f"❌ Web Scraper: OFFLINE ({e})", file=sys.stderr)
        return self._web_scraper

    @property
    def db_engine(self):
        if self._db_engine is None:
            try:
                from src.layer1_core.engines.db_engine import db_engine
                self._db_engine = db_engine
                print("✅ DB Engine: ONLINE (Lazy Loaded)", file=sys.stderr)
            except Exception as e:
                print(f"❌ DB Engine: OFFLINE ({e})", file=sys.stderr)
        return self._db_engine

    @property
    def notification_service(self):
        if self._notification_service is None:
            try:
                from src.layer4_ops.integrations.notifications import notification_service
                self._notification_service = notification_service
                print("✅ Notifications: ONLINE (Lazy Loaded)", file=sys.stderr)
            except Exception as e:
                print(f"❌ Notifications: OFFLINE ({e})", file=sys.stderr)
        return self._notification_service

# Singleton Instance
ctx = NexusContext()
