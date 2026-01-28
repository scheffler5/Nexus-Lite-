import os
import base64
import mimetypes

class ResourceResolver:
    def __init__(self, root_path: str):
        self.root = os.path.abspath(root_path)

    def parse_uri(self, uri: str) -> str:
        """
        Interprets URIs: nexus://zone/path/file.ext -> C:/.../zone/path/file.ext
        Prevents Path Traversal.
        """
        # 1. Clean Protocol
        if uri.startswith("nexus://"):
            clean_path = uri.replace("nexus://", "")
        else:
            # Fallback for relative paths (legacy support)
            clean_path = uri
            
        # 2. Construct Path
        # We assume clean_path starts with zone (e.g. bronze/file.txt)
        # So we join root + data + clean_path 
        
        # Adjusting based on standard folder structure: ProjectNexus/data/
        parts = clean_path.split("/")
        
        # If the input is just "bronze/file.txt" and root is ProjectNexus
        real_path = os.path.join(self.root, "data", *parts)
        real_path = os.path.abspath(real_path)

        # 3. Security Check (Jail)
        data_root = os.path.abspath(os.path.join(self.root, "data"))
        
        if not real_path.startswith(data_root):
             if not real_path.startswith(self.root):
                 raise ValueError(f"SECURITY ALERT: Path Traversal Attempt ({uri})")
             
        return real_path

    def read_file(self, uri: str) -> str:
        """Reads file detecting Text or Binary/Base64."""
        full_path = self.parse_uri(uri)
        
        if not os.path.exists(full_path):
            raise FileNotFoundError(f"Resource not found: {uri}")

        # MIME Type Detection
        mime_type, _ = mimetypes.guess_type(full_path)
        ext = os.path.splitext(full_path)[1].lower()

        # Binary Extensions list
        binary_extensions = ['.png', '.jpg', '.jpeg', '.pdf', '.zip', '.parquet', '.db']

        if ext in binary_extensions or (mime_type and not mime_type.startswith('text')):
            # Binary -> Base64 String
            with open(full_path, "rb") as f:
                encoded = base64.b64encode(f.read()).decode('utf-8')
                return f"data:{mime_type};base64,{encoded}"
        else:
            # Text Normal (.txt, .json, .log, .csv)
            with open(full_path, "r", encoding="utf-8", errors='ignore') as f:
                return f.read()
