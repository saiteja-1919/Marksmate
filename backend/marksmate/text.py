import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
import fitz

@dataclass
class PageText:
    page_number: int
    text: str

def normalize_line(line: str) -> str:
    line = unicodedata.normalize("NFKC", line)
    line = line.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")
    line = line.replace("–", "-").replace("—", "-").replace("−", "-")
    return re.sub(r"[ \\t]+", " ", line).strip()

def extract_pdf(path: str | Path) -> list[PageText]:
    pages = []
    with fitz.open(path) as doc:
        for idx, page in enumerate(doc, start=1):
            pages.append(PageText(idx, page.get_text("text", sort=True) or ""))
    if not any(p.text.strip() for p in pages):
        raise ValueError("This PDF has no readable text. Please upload a text-based PDF.")
    return pages

def preprocess_pages(pages: list[PageText]) -> list[PageText]:
    per_page = [[normalize_line(x) for x in p.text.splitlines() if normalize_line(x)] for p in pages]
    counts = Counter(line for lines in per_page for line in lines)
    boilerplate = {line for line, count in counts.items() if count >= max(3, int(len(pages) * .7)) and len(line) < 160}
    result = []
    for page, lines in zip(pages, per_page):
        kept, i = [], 0
        while i < len(lines):
            line = lines[i]
            if line in boilerplate or re.fullmatch(r"(?:page\s*)?\d+(?:\s*(?:of|/)\s*\d+)?", line, re.I):
                i += 1; continue
            if line.endswith("-") and i + 1 < len(lines) and re.match(r"^[a-z]", lines[i + 1]):
                kept.append(line[:-1] + lines[i + 1]); i += 2; continue
            kept.append(line); i += 1
        text = re.sub(r" {2,}", " ", re.sub(r"\n{3,}", "\n\n", "\n".join(kept))).strip()
        if text and not re.fullmatch(r"\d+", text): result.append(PageText(page.page_number, text))
    return result

def sentence_split(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])", text) if s.strip()]

def approx_tokens(text: str) -> int:
    return max(1, len(re.findall(r"\S+", text)))

def chunk_pages(pages: list[PageText], subject: str, filename: str) -> list[dict]:
    chunks, seq = [], 0
    for page in pages:
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", page.text) if p.strip()]
        current, current_tokens, char_pos = [], 0, 0
        for para in paragraphs:
            sentences = sentence_split(para) if approx_tokens(para) > 500 else [para]
            for sentence in sentences:
                st = approx_tokens(sentence)
                if current and current_tokens + st > 500:
                    text = " ".join(current).strip()
                    chunks.append(_make_chunk(subject, filename, page.page_number, seq, text, char_pos)); seq += 1
                    current = current[-2:] + [sentence]; current_tokens = sum(approx_tokens(x) for x in current); char_pos += len(text)
                else:
                    current.append(sentence); current_tokens += st
        if current:
            text = " ".join(current).strip()
            chunks.append(_make_chunk(subject, filename, page.page_number, seq, text, char_pos)); seq += 1
    return chunks

def _make_chunk(subject, filename, page, seq, text, char_pos):
    safe = filename.replace(" ", "-")
    return {"chunk_id": f"{subject}:{safe}:{page}:{seq:02d}", "text": text, "source_filename": filename, "page_number": page, "subject": subject, "char_start": char_pos}
