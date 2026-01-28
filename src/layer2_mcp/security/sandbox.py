import subprocess
import os
import tempfile
import uuid

class DockerSandbox:
    def __init__(self, image="python:3.9-slim", network_mode="none"):
        self.image = image
        self.network_mode = network_mode

    def verify_docker(self):
        """Checks if Docker is available."""
        try:
            subprocess.run(["docker", "--version"], check=True, capture_output=True)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False

    def run_code(self, code: str, timeout: int = 10) -> dict:
        """
        Runs Python code inside an ephemeral Docker container.
        """
        if not self.verify_docker():
            return {"status": "ERROR", "output": "Docker not installed or not running on host."}

        # Create a temporary file for the script
        # We mount this file into the container
        script_name = f"script_{uuid.uuid4().hex}.py"
        temp_dir = tempfile.gettempdir()
        host_path = os.path.join(temp_dir, script_name)
        
        try:
            with open(host_path, "w", encoding="utf-8") as f:
                f.write(code)
                
            # Docker Command
            # --rm: Remove container after exit
            # --network none: No internet access
            # -v: Mount the script
            # --memory: Limit memory (e.g., 128m)
            # --cpus: Limit CPU (e.g., 0.5)
            cmd = [
                "docker", "run", "--rm",
                "--network", self.network_mode,
                "--memory", "128m",
                "--cpus", "0.5",
                "-v", f"{host_path}:/app/{script_name}",
                "-w", "/app",
                self.image,
                "python", script_name
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout
            )
            
            output = result.stdout
            if result.stderr:
                output += f"\n[STDERR]\n{result.stderr}"
                
            return {
                "status": "SUCCESS" if result.returncode == 0 else "FAILURE",
                "output": output,
                "exit_code": result.returncode
            }
            
        except subprocess.TimeoutExpired:
            return {"status": "TIMEOUT", "output": "Execution timed out."}
        except Exception as e:
            return {"status": "ERROR", "output": str(e)}
        finally:
            # Cleanup temp file
            if os.path.exists(host_path):
                try:
                    os.remove(host_path)
                except: pass

sandbox = DockerSandbox()
