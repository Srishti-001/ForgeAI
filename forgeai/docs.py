"""Load documents, cut them into chunks, and search them (BM25 + embeddings)."""
import csv, re
from pathlib import Path
import numpy as np
from pypdf import PdfReader
from rank_bm25 import BM25Okapi
from . import llm

def load(folder):
    docs = {}
    for p in sorted(Path(folder).iterdir()):
        ext = p.suffix.lower()
        if ext == ".pdf":
            docs[p.name] = "\n".join(page.extract_text() or "" for page in PdfReader(p).pages)
        elif ext in (".txt", ".md"):
            docs[p.name] = p.read_text(encoding="utf-8", errors="ignore")
        elif ext == ".csv":
            with open(p, encoding="utf-8-sig", errors="ignore") as f:
                docs[p.name] = "\n".join("; ".join(f"{k}: {v}" for k, v in row.items())
                                         for row in csv.DictReader(f))
    if not any(t.strip() for t in docs.values()):
        raise SystemExit(f"No readable text found in {folder} (scanned PDFs are not supported).")
    return docs

def chunk(docs, size, overlap):
    out = []
    for name, text in docs.items():
        if name.lower().endswith(".csv"):        # one row = one chunk
            out += [{"source": name, "text": line} for line in text.splitlines()]
            continue
        words = text.split()
        step = max(size - overlap, 20)
        for i in range(0, len(words), step):
            out.append({"source": name, "text": " ".join(words[i:i + size])})
            if i + size >= len(words):
                break
    return out

def tokens(s):
    return re.findall(r"[a-z0-9]+", s.lower())

class Index:
    def __init__(self, docs, size=120, overlap=30):
        self.chunks = chunk(docs, size, overlap)
        self.bm25 = BM25Okapi([tokens(c["text"]) for c in self.chunks])
        v = np.array(llm.embed([c["text"] for c in self.chunks]), dtype=float)
        self.vecs = v / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-9)

    def search(self, query, k=4):
        q = np.array(llm.embed([query])[0], dtype=float)
        q /= np.linalg.norm(q) + 1e-9
        score = {}
        for ranking in (np.argsort(-self.bm25.get_scores(tokens(query))), np.argsort(-(self.vecs @ q))):
            for rank, i in enumerate(ranking):       # reciprocal rank fusion
                score[int(i)] = score.get(int(i), 0) + 1 / (60 + rank)
        ranked = [i for i in sorted(score, key=score.get, reverse=True)]
        chosen = ranked[:k]
        if k >= 2:
            seen_sources = {self.chunks[i]["source"] for i in chosen}
            for i in ranked[k:]:
                src = self.chunks[i]["source"]
                if src not in seen_sources and score[i] > 0:
                    chosen[-1] = i
                    break
        return [self.chunks[i] for i in chosen]
