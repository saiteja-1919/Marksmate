import os, re
from google import genai
from google.genai import types
from .config import GEMINI_MODEL, REFUSAL, RERANK_MIN_SCORE
TEMPLATES = {2: "40-60 words. Give a direct definition or direct answer. No heading and no introduction.", 4: "120-180 words. Start with a one-line definition, then give 2-3 key points, each concise.", 8: "350-500 words. Give a short two-line introduction, 3-4 small headed sections, one example from the notes, and a one-line conclusion. Do not pad if the notes are thin."}
def generate_answer(question, marks, chunks, best_score):
    if not chunks or best_score is None or best_score < RERANK_MIN_SCORE: return REFUSAL
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key: raise RuntimeError("GEMINI_API_KEY is missing. Add it to a .env file in the project folder, then restart Streamlit.")
    context = "\n\n".join(f"CHUNK {i+1} | Source: {x['source_filename']}, p. {x['page_number']}\n{x['text']}" for i, x in enumerate(chunks))
    prompt = f'''Answer the student's question using only the retrieved notes below.\n\nQuestion: {question}\nMarks: {marks}\nRequired format and word budget: {TEMPLATES[marks]}\n\nRules:\n- Answer ONLY from the chunks below.\n- Every factual claim must end with a citation like [Source: filename, p. 12].\n- If the chunks do not contain the answer, reply exactly: "{REFUSAL}"\n- Do not use knowledge from outside the chunks.\n- Never invent an example, formula, name, page, or detail.\n\nRetrieved chunks:\n{context}'''
    response = genai.Client(api_key=key).models.generate_content(model=GEMINI_MODEL, contents=prompt, config=types.GenerateContentConfig(temperature=0.15, max_output_tokens=1000))
    text = (response.text or "").strip()
    if REFUSAL.lower() in text.lower(): return REFUSAL
    return validate_citations(text, chunks) or REFUSAL
def validate_citations(text, chunks):
    allowed = {(x["source_filename"], str(x["page_number"])) for x in chunks}
    good = []
    for line in [x.strip() for x in text.splitlines() if x.strip()]:
        citations = re.findall(r"\[Source:\s*([^,\]]+),\s*p\.\s*(\d+)\]", line)
        if citations and all((name.strip(), page) in allowed for name, page in citations): good.append(line)
    return "\n\n".join(good).strip()
