import json, re
from datetime import datetime, timezone
from pathlib import Path
import faiss
import numpy as np
from .config import SUBJECTS_DIR
from .models import get_embedder

def normalize_subject(value: str) -> str:
    value = (value or "general").strip().lower().replace(" ", "-")
    value = re.sub(r"[^a-z0-9-]+", "", value)
    value = re.sub(r"-+", "-", value).strip("-")
    return value or "general"

def subject_dir(subject): return SUBJECTS_DIR / normalize_subject(subject)
def _read(path, default):
    try: return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError): return default
def _write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True); path.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding="utf-8")
def subjects():
    SUBJECTS_DIR.mkdir(parents=True, exist_ok=True)
    return sorted(p.name for p in SUBJECTS_DIR.iterdir() if p.is_dir())
def metadata(subject): return _read(subject_dir(subject) / "metadata.json", [])
def manifest(subject): return _read(subject_dir(subject) / "manifest.json", {"subject": normalize_subject(subject), "documents": [], "total_chunks": 0})
def history(subject): return _read(subject_dir(subject) / "history.json", [])
def save_history(subject, item):
    items = history(subject); items.insert(0, item); _write(subject_dir(subject) / "history.json", items[:100])
def clear_history(subject): _write(subject_dir(subject) / "history.json", [])
def add_document(subject, filename, pdf_bytes, chunks):
    s, d = normalize_subject(subject), subject_dir(subject); (d / "docs").mkdir(parents=True, exist_ok=True)
    (d / "docs" / Path(filename).name).write_bytes(pdf_bytes)
    old = metadata(s); old.extend(chunks); _write(d / "metadata.json", old)
    docs = manifest(s).get("documents", [])
    if filename not in docs: docs.append(filename)
    _write(d / "manifest.json", {"subject": s, "documents": docs, "total_chunks": len(old), "last_updated": datetime.now(timezone.utc).isoformat()})
    rebuild_index(s)
def rebuild_index(subject):
    s, d, items = normalize_subject(subject), subject_dir(subject), metadata(subject)
    if not items:
        try: (d / "index.faiss").unlink()
        except FileNotFoundError: pass
        return
    vectors = get_embedder().encode([x["text"] for x in items], normalize_embeddings=True, show_progress_bar=False)
    index = faiss.IndexFlatIP(vectors.shape[1]); index.add(np.asarray(vectors, dtype="float32")); faiss.write_index(index, str(d / "index.faiss"))
def delete_document(subject, filename):
    s, d = normalize_subject(subject), subject_dir(subject); items = [x for x in metadata(s) if x["source_filename"] != filename]
    _write(d / "metadata.json", items)
    docs = [x for x in manifest(s).get("documents", []) if x != filename]
    _write(d / "manifest.json", {"subject": s, "documents": docs, "total_chunks": len(items), "last_updated": datetime.now(timezone.utc).isoformat()})
    try: (d / "docs" / filename).unlink()
    except FileNotFoundError: pass
    rebuild_index(s)
