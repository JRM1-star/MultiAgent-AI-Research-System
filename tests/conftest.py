import os
import sys
from pathlib import Path

# dummy keys so modules that build API clients at import time can load; all calls are mocked
os.environ.setdefault("GROQ_API_KEY", "test-key")
os.environ.setdefault("TAVILY_API_KEY", "test-key")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))