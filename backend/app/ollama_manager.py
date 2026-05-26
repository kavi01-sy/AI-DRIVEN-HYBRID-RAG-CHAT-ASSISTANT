import subprocess
import time
import requests
import os
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s', datefmt='%Y-%m-%d %H:%M:%S')

def is_ollama_running():
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=2)
        return response.status_code == 200
    except requests.exceptions.RequestException:
        return False

def start_ollama_serve():
    if not is_ollama_running():
        logging.info("Ollama service not detected. Starting 'ollama serve'...")
        try:
            # Launch ollama serve in a new process group/background
            subprocess.Popen(["ollama", "serve"], 
                             stdout=subprocess.DEVNULL, 
                             stderr=subprocess.DEVNULL,
                             creationflags=subprocess.CREATE_NEW_CONSOLE if os.name == 'nt' else 0)
            
            # Wait for it to wake up
            for _ in range(10):
                time.sleep(2)
                if is_ollama_running():
                    logging.info("Ollama service successfully started.")
                    return True
            logging.error("Ollama failed to start within 20 seconds.")
            return False
        except Exception as e:
            logging.error(f"Error starting Ollama: {e}")
            return False
    else:
        logging.info("Ollama service is already running.")
        return True

def ensure_model_available(model_name="llama3"):
    try:
        response = requests.get("http://localhost:11434/api/tags")
        if response.status_code == 200:
            models = [m['name'] for m in response.json().get('models', [])]
            if any(model_name in m for m in models):
                logging.info(f"Model '{model_name}' is available.")
                return True
            else:
                logging.info(f"Model '{model_name}' not found. Pulling now (this may take a few minutes)...")
                subprocess.run(["ollama", "pull", model_name], check=True)
                logging.info(f"Model '{model_name}' successfully pulled.")
                return True
    except Exception as e:
        logging.error(f"Error checking/pulling model: {e}")
        return False

def init_ollama():
    if start_ollama_serve():
        ensure_model_available()
