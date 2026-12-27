import os
from pathlib import Path
import numpy as np

_model = None
MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"  # supports Tamil + English
CACHE = Path(__file__).resolve().parent.parent / "models_cache"
LOCAL = Path(__file__).resolve().parent.parent / "model"   # manual download folder


def _get():
    global _model
    if _model is None:
        from fastembed import TextEmbedding
        if LOCAL.exists():
            _model = TextEmbedding(
                model_name=MODEL,
                specific_model_path=str(LOCAL),
                local_files_only=True,
            )
        else:
            _model = TextEmbedding(model_name=MODEL, cache_dir=str(CACHE))
    return _model


def embed(texts):
    vecs = np.array(list(_get().embed(texts)), dtype="float32")
    return vecs / np.maximum(np.linalg.norm(vecs, axis=1, keepdims=True), 1e-9)
