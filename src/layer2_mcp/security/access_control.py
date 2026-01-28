class AccessControl:
    def __init__(self):
        # Permission Matrix (Role -> Allowed Actions)
        self.rbac_policy = {
            "GUEST": ["list_lake_files", "read_resource", "get_system_capabilities"],
            "VISION_AGENT": ["analyze_image_defects", "read_resource", "list_lake_files"],
            "OPS_AGENT": [
                "list_lake_files", "read_resource", "scan_client_infrastructure", 
                "read_client_file", "get_waf_status", "fetch_url_content", "send_alert",
                "submit_background_job", "query_knowledge_base", "ingest_documents",
                "install_plugin"
            ],
            "ETL_AGENT": [
                 "run_pipeline_bronze_silver", "run_pipeline_silver_gold", "submit_background_job",
                 "run_bronze_to_silver", "run_silver_to_gold"  # Aliases
            ],
            "ENGINE": [
                # Role ENGINE: Permite Bronze→Silver automático, mas NÃO Silver→Gold
                "run_pipeline_bronze_silver", "run_bronze_to_silver",
                "list_lake_files", "read_resource", "analyze_image_defects"
            ],
            "ENGINEER": [
                "list_lake_files", "read_resource", "get_system_capabilities",
                "run_pipeline_bronze_silver", "run_pipeline_silver_gold", 
                "run_bronze_to_silver", "run_silver_to_gold",  # Aliases
                "build_training_dataset", "analyze_image_defects",
                "execute_safe_python", "run_readonly_sql", "fetch_url_content", "send_alert",
                "submit_background_job", "query_knowledge_base", "ingest_documents",
                "geo_get_coordinates", "geo_calculate_route", # Maps
                "browser_search", "browser_read_url", # Browser
                "query_external_llm", # Polyglot
                "install_plugin",
                "transcribe_audio", "train_audio_model" # Audio
            ],
            "ADMIN": ["*"] # God Mode
        }

    def verify_access(self, role: str, tool_name: str) -> bool:
        """Verifies if the Role has permission for the Tool."""
        allowed_tools = self.rbac_policy.get(role, [])
        
        if "*" in allowed_tools:
            return True
            
        return tool_name in allowed_tools

# Global Security Instance
security = AccessControl()
