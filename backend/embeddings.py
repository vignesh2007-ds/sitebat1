import os, json, urllib.request
import numpy as np

URL = "https://api.jina.ai/v1/embeddings"
MODEL = "jina-embeddings-v3"


def _call(batch, task):
    body = json.dumps({"model": MODEL, "task": task, "input": batch}).encode()
    req = urllib.request.Request(URL, data=body, headers={
        "Content-Type": "application/json",
        "Authorization": "Bearer " + os.environ["JINA_API_KEY"],
    })
    with urllib.request.urlopen(req, timeout=50) as r:
        data = json.loads(r.read())["data"]
    return [d["embedding"] for d in sorted(data, key=lambda d: d["index"])]


def embed(texts, task="text-matching"):
    texts = list(texts)
    out = []
    for i in range(0, len(texts), 64):
        out += _call(texts[i:i + 64], task)
    vecs = np.array(out, dtype="float32")
    return vecs / np.maximum(np.linalg.norm(vecs, axis=1, keepdims=True), 1e-9)
