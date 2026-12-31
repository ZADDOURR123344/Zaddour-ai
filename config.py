import os

API_KEY = os.getenv("API_KEY", "")
BASE_URL = os.getenv("BASE_URL", "https://api.groq.com/openai/v1")
MODEL = "qwen/qwen3.8-27b"
TIMEOUT = int(os.getenv("TIMEOUT", "60"))
