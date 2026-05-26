import uvicorn
import os
import sys

# Add the current directory to sys.path so 'app' can be imported as a package
sys.path.append(os.path.dirname(__file__))

# Import the FastAPI app from the app.api module
try:
    from app.api import app
except ImportError:
    # Fallback for different working directory scenarios
    from .app.api import app

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
