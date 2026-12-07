import re
from rank_bm25 import BM25Okapi
import faiss
import numpy as np
from .config import DENSE_TOP_K, BM25_TOP_K, RRF_K, RERANK_TOP_K
from .models import get_embedder, get_reranker
from .storage import metadata, subject_dir

def retrieve(subject, question):
    items = metadata(subject)
    if not items or not (subject_dir(subject) / "index.faiss").exists(): return [], None
    index = faiss.read_index(str(subject_dir(subject) / "index.faiss"))
    qv = get_embedder().encode([question], normalize_embeddings=True)
    _, dense_ids = index.search(np.asarray(qv, dtype="float32"), min(DENSE_TOP_K, len(items)))
    dense = [int(i) for i in dense_ids[0] if i >= 0]
    tokenized = [re.findall(r"\w+", x["text"].lower()) for x in items]
    scores = BM25Okapi(tokenized).get_scores(re.findall(r"\w+", question.lower()))
    keyword = list(np.argsort(scores)[::-1][:min(BM25_TOP_K, len(items))])
    fused = {}
    for rank, idx in enumerate(dense): fused[idx] = fused.get(idx, 0) + 1 / (RRF_K + rank + 1)
    for rank, idx in enumerate(keyword): fused[idx] = fused.get(idx, 0) + 1 / (RRF_K + rank + 1)
    candidates = [items[i] for i, _ in sorted(fused.items(), key=lambda x: x[1], reverse=True)[:20]]
    if not candidates: return [], None
    scores = get_reranker().predict([(question, x["text"]) for x in candidates], show_progress_bar=False)
    ranked = sorted(zip(candidates, [float(x) for x in scores]), key=lambda x: x[1], reverse=True)
    return [dict(item, rerank_score=score) for item, score in ranked[:RERANK_TOP_K]], ranked[0][1]
