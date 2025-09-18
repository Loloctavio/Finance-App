import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./finanzas.db")
API_TOKEN = os.getenv("API_TOKEN", "cambia-esto")

