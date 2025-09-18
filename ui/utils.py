import os
import requests
from dotenv import load_dotenv

load_dotenv()

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:5000")
API_TOKEN = os.getenv("API_TOKEN")
# API_TOKEN = "lolo_tongo"
HEADERS = {"Authorization": f"Bearer {API_TOKEN}"}

def api_get(path, params=None):
    r = requests.get(f"{API_BASE_URL}{path}", headers=HEADERS, params=params or {})
    r.raise_for_status()
    return r.json()

def api_post(path, json):
    r = requests.post(f"{API_BASE_URL}{path}", headers=HEADERS, json=json)
    r.raise_for_status()
    return r.json()

def api_delete(path):
    r = requests.delete(f"{API_BASE_URL}{path}", headers=HEADERS)
    if r.status_code not in (200, 204):
        r.raise_for_status()

