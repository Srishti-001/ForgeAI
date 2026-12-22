"""All model calls go through here (Ollama's local HTTP API)."""
import json, os
import requests
from pydantic import ValidationError

HOST = os.getenv("OLLAMA_HOST_URL", "http://localhost:11434")
MODEL = os.getenv("FORGE_MODEL", "qwen2.5:7b")
EMBED = os.getenv("FORGE_EMBED", "nomic-embed-text")
TIMEOUT = int(os.getenv("OLLAMA_TIMEOUT", "120"))

def _post(path, body):
    r = requests.post(HOST + path, json=body, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()

def ask(prompt, schema, system="You are a careful assistant. Reply with JSON only.",
        retries=3, num_predict=700):
    """Return a validated `schema` object, or None if its configured retries fail."""
    for attempt in range(retries):
        body = {"model": MODEL, "stream": False, "format": schema.model_json_schema(),
                "options": {"temperature": 0.2 * attempt, "num_ctx": 4096, "num_predict": num_predict},
                "messages": [{"role": "system", "content": system},
                             {"role": "user", "content": prompt}]}
        raw_reply = None
        try:
            raw_reply = _post("/api/chat", body)["message"]["content"]
            return schema.model_validate_json(raw_reply)
        except ValidationError as e:
            print(f"  (model call failed, attempt {attempt + 1}: {type(e).__name__}) "
                  f"raw reply: {str(raw_reply)[:200]}")
        except (ValueError, KeyError, requests.RequestException) as e:   # retry
            print(f"  (model call failed, attempt {attempt + 1}: {type(e).__name__})")
    return None

def embed(texts):
    return _post("/api/embed", {"model": EMBED, "input": texts})["embeddings"]
