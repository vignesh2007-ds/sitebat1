import os
import requests

URL = "https://api.groq.com/openai/v1/chat/completions"


def chat(messages, json_mode=False, temperature=0.2):
    key = os.getenv("GROQ_API_KEY", "")
    if not key or key.startswith("your_"):
        raise RuntimeError("GROQ_API_KEY is not set. Add it to the .env file and restart the server.")
    body = {"model": os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"), "messages": messages,
            "temperature": temperature, "max_tokens": 2048}
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    try:
        r = requests.post(URL, json=body, headers={"Authorization": f"Bearer {key}"}, timeout=60)
    except requests.RequestException as e:
        raise RuntimeError(f"Could not reach Groq: {e}")
    if r.status_code != 200:
        raise RuntimeError(f"Groq API error {r.status_code}: {r.text[:200]}")
    return r.json()["choices"][0]["message"]["content"]
