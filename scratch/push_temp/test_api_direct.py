import requests

try:
    res = requests.post("http://localhost:8001/api/generate", json={"url": "linear.app"}, timeout=45.0)
    print("STATUS:", res.status_code)
    print(res.json())
except Exception as e:
    print("Error:", e)
