from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
SUBJECTS_DIR = DATA_DIR / "subjects"
EMBEDDING_MODEL_NAME = "BAAI/bge-small-en-v1.5"
RERANKER_MODEL_NAME = "BAAI/bge-reranker-base"
GEMINI_MODEL = "gemini-2.5-flash"
RRF_K = 60
DENSE_TOP_K = 20
BM25_TOP_K = 20
RERANK_TOP_K = 5
# Starting point required by the brief; calibrate with 5 in-notes and 5 out-of-notes questions.
RERANK_MIN_SCORE = 0.0
REFUSAL = "This is not covered in your notes."
