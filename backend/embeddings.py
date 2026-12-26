import numpy as np

_model = None
MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"  # supports Tamil + English


def _get():
    global _model
    if _model is None:
        from fastembed import TextEmbedding
        _model = TextEmbedding(model_name=MODEL)
    return _model


def embed(texts):
    vecs = np.array(list(_get().embed(texts)), dtype="float32")
    return vecs / np.maximum(np.linalg.norm(vecs, axis=1, keepdims=True), 1e-9)
