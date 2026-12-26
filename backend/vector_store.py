import json, os, threading, time, uuid
from pathlib import Path
import faiss, numpy as np

DATA = Path("/tmp/data") if os.environ.get("VERCEL") else Path(__file__).resolve().parent.parent / "data"


class Store:
    def __init__(self):
        DATA.mkdir(parents=True, exist_ok=True)
        self.file = DATA / "websites.json"
        self.lock = threading.Lock()
        self.sites = json.loads(self.file.read_text("utf-8")) if self.file.exists() else {}

    def _save(self):
        self.file.write_text(json.dumps(self.sites, ensure_ascii=False), "utf-8")

    def find_url(self, url):
        return next((w for w in self.sites.values() if w["url"] == url), None)

    def add(self, url, title, text, chunks, vecs):
        with self.lock:
            wid = uuid.uuid4().hex[:8]
            np.save(DATA / f"{wid}.npy", vecs)
            self.sites[wid] = {"id": wid, "url": url, "title": title, "text": text,
                               "chunks": chunks, "added": time.time()}
            self._save()
            return self.info(wid)

    def remove(self, wid):
        with self.lock:
            if wid not in self.sites:
                return False
            del self.sites[wid]
            (DATA / f"{wid}.npy").unlink(missing_ok=True)
            self._save()
            return True

    def info(self, wid):
        w = self.sites[wid]
        return {"id": wid, "url": w["url"], "title": w["title"], "chunks": len(w["chunks"]),
                "words": len(w["text"].split()), "added": w["added"]}

    def list(self):
        return sorted((self.info(i) for i in self.sites), key=lambda w: -w["added"])

    def search(self, qvec, ids=None, k=6):
        ids = [i for i in (ids or list(self.sites)) if i in self.sites]
        vecs, meta = [], []
        for i in ids:
            v = np.load(DATA / f"{i}.npy")
            vecs.append(v)
            meta += [(i, j) for j in range(len(v))]
        if not vecs:
            return []
        index = faiss.IndexFlatIP(vecs[0].shape[1])
        index.add(np.vstack(vecs).astype("float32"))
        _, hits = index.search(qvec.reshape(1, -1).astype("float32"), min(k, len(meta)))
        out = []
        for n in hits[0]:
            if n >= 0:
                wid, j = meta[n]
                w = self.sites[wid]
                out.append({"website_id": wid, "title": w["title"], "url": w["url"], "text": w["chunks"][j]})
        return out


store = Store()
