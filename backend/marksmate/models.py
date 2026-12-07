from functools import lru_cache
from sentence_transformers import SentenceTransformer, CrossEncoder
from .config import EMBEDDING_MODEL_NAME, RERANKER_MODEL_NAME

@lru_cache(maxsize=1)
def get_embedder():
    return SentenceTransformer(EMBEDDING_MODEL_NAME)

@lru_cache(maxsize=1)
def get_reranker():
    return CrossEncoder(RERANKER_MODEL_NAME)
