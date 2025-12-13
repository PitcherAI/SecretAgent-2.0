import httpx
import json

# url = "http://localhost:9000/solve"  <-- Change this
url = "https://secretagent-2-0.onrender.com/solve"

payload = {
  "email": "21f2000516@ds.study.iitm.ac.in",
  "secret": "NoSecrets@all",
  "url": "https://tds-llm-analysis.s-anand.net/project2"
}

try:
    response = httpx.post(url, json=payload, timeout=30.0)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text}")
except Exception as e:
    print(f"Error: {e}")
