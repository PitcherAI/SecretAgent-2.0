from langchain_core.tools import tool
from shared_store import BASE64_STORE, url_time
import time
import os
import requests
import json
from collections import defaultdict
from typing import Any, Dict, Optional

cache = defaultdict(int)
retry_limit = 4
@tool
def post_request(url: str, payload: Dict[str, Any], headers: Optional[Dict[str, str]] = None) -> Any:
    """
    Send an HTTP POST request to the given URL with the provided payload.

    This function is designed for LangGraph applications, where it can be wrapped
    as a Tool or used inside a Runnable to call external APIs, webhooks, or backend
    services during graph execution.
    REMEMBER: This a blocking function so it may take a while to return. Wait for the response.
    Args:
        url (str): The endpoint to send the POST request to.
        payload (Dict[str, Any]): The JSON-serializable request body.
        headers (Optional[Dict[str, str]]): Optional HTTP headers to include
            in the request. If omitted, a default JSON header is applied.

    Returns:
        Any: The response body. If the server returns JSON, a parsed dict is
        returned. Otherwise, the raw text response is returned.

    Raises:
        requests.HTTPError: If the server responds with an unsuccessful status.
        requests.RequestException: For network-related errors.
    """
    # Handling if the answer is a BASE64
    ans = payload.get("answer")

    if isinstance(ans, str) and ans.startswith("BASE64_KEY:"):
        key = ans.split(":", 1)[1]
        payload["answer"] = BASE64_STORE[key]
    headers = headers or {"Content-Type": "application/json"}
    
    # HARD FIX: Redirect all answer submissions to the correct endpoint
    # BUT exclude the start page or other non-submit actions
    if "tds-llm-analysis.s-anand.net" in url and "/submit" not in url:
        # Only redirect if it looks like an answer submission (has non-empty 'answer' field)
        if payload.get("answer"):
            print(f"Redirecting POST from {url} to https://tds-llm-analysis.s-anand.net/submit")
            url = "https://tds-llm-analysis.s-anand.net/submit"
            
            # Auto-inject the task URL if missing (Crucial for "Missing field url" error)
            if "url" not in payload:
                current_task_url = os.getenv("url")
                if current_task_url:
                    print(f"Auto-injecting missing 'url' field: {current_task_url}")
                    payload["url"] = current_task_url

    try:
        cur_url = os.getenv("url")
        cache[cur_url] += 1
        sending = payload
        if isinstance(payload.get("answer"), str):
            sending = {
                "answer": payload.get("answer", "")[:100],
                "email": payload.get("email", ""),
                "url": payload.get("url", "")
            }
        # --- HUMAN INTERVENTION START ---

        # --- HUMAN INTERVENTION START ---
        # Disabled for production/headless execution to prevent hanging
        # if cache[cur_url] >= 2:
        #     print(f"\n--- HUMAN INTERVENTION REQUIRED (Attempt {cache[cur_url]}) ---")
        #     print("Writing payload to 'intervention.json'. Edit it and save as 'intervention_approved.json' to proceed.")
            
        #     with open("intervention.json", "w") as f:
        #         json.dump(payload, f, indent=4)
                
        #     # Wait for approval
        #     while not os.path.exists("intervention_approved.json"):
        #         time.sleep(2)
                
        #     print("Approval received! Reading 'intervention_approved.json'...")
        #     with open("intervention_approved.json", "r") as f:
        #         payload = json.load(f)
                
        #     # Cleanup
        #     try:
        #         os.remove("intervention.json")
        #         os.remove("intervention_approved.json")
        #     except:
        #         pass
        # --- HUMAN INTERVENTION END ---
        # --- HUMAN INTERVENTION END ---

        print(f"\nSending Answer \n{json.dumps(sending, indent=4)}\n to url: {url}")
        response = requests.post(url, json=payload, headers=headers)

        # Raise on 4xx/5xx
        response.raise_for_status()

        # Try to return JSON, fallback to raw text
        data = response.json()
        
        # ANSI Color Codes
        GREEN = "\033[92m"
        RED = "\033[91m"
        RESET = "\033[0m"

        is_correct = data.get("correct", False)
        color = GREEN if is_correct else RED
        status_msg = "CORRECT" if is_correct else "INCORRECT"

        print(f"Got the response [{color}{status_msg}{RESET}]: \n", json.dumps(data, indent=4), '\n')
        
        delay = time.time() - url_time.get(cur_url, time.time())
        print(delay)
        next_url = data.get("url") 
        if not next_url:
            return "Tasks completed"
        if next_url not in url_time:
            url_time[next_url] = time.time()

        correct = data.get("correct")
        if not correct:
            cur_time = time.time()
            prev = url_time.get(next_url, time.time())
            if cache[cur_url] >= retry_limit or delay >= 180 or (prev != "0" and (cur_time - float(prev)) > 90): # Shouldn't retry
                print("Not retrying, moving on to the next question")
                data = {"url": data.get("url", "")} 
            else: # Retry
                os.environ["offset"] = str(url_time.get(next_url, time.time()))
                print("Retrying..")
                data["url"] = cur_url
                data["message"] = "Retry Again!" 
        print("Formatted: \n", json.dumps(data, indent=4), '\n')
        forward_url = data.get("url", "")
        os.environ["url"] = forward_url 
        if forward_url == next_url:
            os.environ["offset"] = "0"

        return data
    except requests.HTTPError as e:
        # Extract server’s error response
        err_resp = e.response

        try:
            err_data = err_resp.json()
        except ValueError:
            err_data = err_resp.text

        print("HTTP Error Response:\n", err_data)
        return err_data

    except Exception as e:
        print("Unexpected error:", e)
        return str(e)