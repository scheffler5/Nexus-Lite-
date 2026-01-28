"""
MCP S3 Watcher - Dynamic Tool Injection System

Monitors the 'nexus-tools' S3 bucket for new or modified tool scripts (.py).
Downloads them to the local tools directory and triggers hot-reloading.

Architecture:
  S3 Bucket (nexus-tools) -> Polling (5s) -> Local FS (/app/data/tools) -> Plugin Loader
"""

import os
import time
import threading
import boto3
from botocore.exceptions import ClientError
from src.layer7_integration.plugins.tools import load_and_register_plugins

class S3Watcher:
    def __init__(self, mcp_server, bucket_name="nexus-tools", poll_interval=5):
        self.mcp_server = mcp_server
        self.bucket_name = bucket_name
        self.poll_interval = poll_interval
        self.running = False
        
        # Configuration matches docker-compose.yml
        self.s3_endpoint = os.getenv('AWS_ENDPOINT_URL', 'http://nexus-s3:9000')
        self.aws_access_key = os.getenv('AWS_ACCESS_KEY_ID', 'minioadmin')
        self.aws_secret_key = os.getenv('AWS_SECRET_ACCESS_KEY', 'minio123')
        
        # Target directory (same as Layer 7 loader default)
        self.local_tools_path = os.getenv("NEXUS_TOOLS_PATH", "/app/data/tools")
        
        # State tracking to avoid re-downloading unchanged files
        self.known_files = {}  # filename -> etag

        # Ensure local directory exists
        os.makedirs(self.local_tools_path, exist_ok=True)

    def start(self):
        """Start the watcher thread"""
        self.running = True
        self.thread = threading.Thread(target=self._poll_loop, daemon=True)
        self.thread.start()
        print(f"👀 [S3 WATCHER] Started monitoring s3://{self.bucket_name}/mcp/ -> {self.local_tools_path}")

    def stop(self):
        """Stop the watcher thread"""
        self.running = False
        if self.thread.is_alive():
            self.thread.join(timeout=1)

    def _poll_loop(self):
        """Main polling loop"""
        
        # Initialize S3 client
        try:
            s3 = boto3.client(
                's3',
                endpoint_url=self.s3_endpoint,
                aws_access_key_id=self.aws_access_key,
                aws_secret_access_key=self.aws_secret_key
            )
        except Exception as e:
            print(f"❌ [S3 WATCHER] Failed to create S3 client: {e}")
            return

        while self.running:
            try:
                self._check_bucket(s3)
            except Exception as e:
                print(f"⚠️ [S3 WATCHER] Error polling bucket: {e}")
            
            time.sleep(self.poll_interval)

    def _check_bucket(self, s3):
        """Check for updates in the bucket"""
        try:
            # List objects in mcp/ prefix
            response = s3.list_objects_v2(Bucket=self.bucket_name, Prefix="mcp/")
            
            if 'Contents' not in response:
                return

            changes_detected = False
            
            for obj in response['Contents']:
                key = obj['Key']
                etag = obj['ETag']
                
                # Only process .py files
                if not key.endswith('.py'):
                    continue
                
                filename = os.path.basename(key)
                
                # Check if file is new or modified
                if filename not in self.known_files or self.known_files[filename] != etag:
                    print(f"📥 [S3 WATCHER] Detected change: {key}")
                    
                    # Download file
                    local_path = os.path.join(self.local_tools_path, filename)
                    s3.download_file(self.bucket_name, key, local_path)
                    
                    # Update state
                    self.known_files[filename] = etag
                    changes_detected = True
            
            # Check for Alien Tools (dynamic injection experiments)
            # Prefix: alien/
            response_alien = s3.list_objects_v2(Bucket=self.bucket_name, Prefix="alien/")
            if 'Contents' in response_alien:
                 for obj in response_alien['Contents']:
                    key = obj['Key']
                    etag = obj['ETag']
                    if not key.endswith('.py'): continue
                    
                    filename = os.path.basename(key)
                    if filename not in self.known_files or self.known_files[filename] != etag:
                        print(f"👽 [S3 WATCHER] Detected ALIEN TOOL: {key}")
                        local_path = os.path.join(self.local_tools_path, filename)
                        s3.download_file(self.bucket_name, key, local_path)
                        self.known_files[filename] = etag
                        changes_detected = True

            # Trigger Reload if needed
            if changes_detected:
                print("🔄 [S3 WATCHER] Triggering Plugin Reload...")
                count = load_and_register_plugins(self.mcp_server)
                print(f"✅ [S3 WATCHER] Reload Complete. Total Plugins: {count}")

        except ClientError as e:
            # Handle NoSuchBucket gracefully (it might be created later)
            if e.response['Error']['Code'] == 'NoSuchBucket':
                pass # Wait for bucket to be created
            else:
                raise e
