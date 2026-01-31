import requests
import sys

try:
    response = requests.get("http://localhost:8501")
    if response.status_code == 200:
        print("✅ ORANGE FACTORY is Online!")
        print("Status: 200 OK")
    else:
        print(f"⚠️ Server returned status: {response.status_code}")
except Exception as e:
    print(f"❌ Connection Failed: {e}")
