import os, time
from pathlib import Path
import streamlit as st
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parents[1] / ".env")
from marksmate.text import extract_pdf, preprocess_pages, chunk_pages
from marksmate.storage import subjects, normalize_subject, manifest, history, add_document, delete_document, clear_history, save_history
from marksmate.retrieval import retrieve
from marksmate.answer import generate_answer
from marksmate.config import REFUSAL

st.set_page_config(page_title="MarksMate", page_icon="M", layout="wide")
st.markdown("""<style>
:root{--ink:#172033;--muted:#687386;--accent:#276749;--paper:#fbfaf7}.stApp{background:var(--paper);color:var(--ink)}
.block-container{max-width:980px;padding-top:2.2rem}.brand{font-size:2.4rem;font-weight:800;letter-spacing:-.06em;color:var(--ink)}
.kicker{color:var(--accent);font-size:.75rem;font-weight:800;letter-spacing:.14em;text-transform:uppercase}.subtitle{color:var(--muted);margin:.25rem 0 1.6rem}
.answer{border-left:4px solid var(--accent);background:white;padding:1.2rem 1.4rem;border-radius:0 12px 12px 0;line-height:1.72;box-shadow:0 1px 4px #17203310}.refusal{border-left-color:#b45309;background:#fffaf0}
</style>""", unsafe_allow_html=True)

def main():
    st.markdown('<div class="kicker">Local study assistant</div><div class="brand">MarksMate</div><div class="subtitle">Your notes in. The right answer for the marks out.</div>', unsafe_allow_html=True)
    if not os.getenv("GEMINI_API_KEY", "").strip():
        st.warning("GEMINI_API_KEY is missing. Add it to a .env file in the project folder, then restart Streamlit. Indexing still works, but answer generation is paused.")
    subs = subjects()
    with st.sidebar:
        st.header("Subjects")
        selected = st.selectbox("Choose a subject", subs or ["general"], label_visibility="collapsed")
        new_name = st.text_input("New subject", placeholder="e.g. operating systems")
        if st.button("Use new subject", use_container_width=True):
            st.session_state["subject"] = normalize_subject(new_name or "general"); st.rerun()
        subject = st.session_state.get("subject", selected); st.session_state["subject"] = subject
        st.divider(); st.subheader("Your documents")
        docs = manifest(subject).get("documents", [])
        if not docs: st.caption("No notes uploaded yet.")
        for doc in docs:
            c1, c2 = st.columns([4,1]); c1.write(doc)
            if c2.button("×", key=f"del_{doc}"): delete_document(subject, doc); st.rerun()
        st.divider(); st.subheader("History")
        hist = history(subject)
        if st.button("Clear history", use_container_width=True, disabled=not hist): clear_history(subject); st.rerun()
        for idx, item in enumerate(hist):
            label = item["question"][:42] + ("…" if len(item["question"]) > 42 else "")
            if st.button(f"{item['marks']} marks · {label}", key=f"hist_{idx}", use_container_width=True): st.session_state["loaded_history"] = item
    st.subheader("Add your notes")
    files = st.file_uploader("Upload one or more text-based PDFs", type=["pdf"], accept_multiple_files=True, label_visibility="collapsed")
    if files and st.button("Index notes", type="secondary"):
        for f in files:
            try:
                with st.status(f"Reading {f.name}…", expanded=False):
                    chunks = chunk_pages(preprocess_pages(extract_pdf(f)), subject, f.name)
                    if not chunks: raise ValueError("No readable text was found in this PDF.")
                    add_document(subject, f.name, f.getvalue(), chunks)
                    st.write(f"Indexed {len(chunks)} chunks from {f.name}.")
                st.success(f"Added {f.name} to {subject}.")
            except Exception as exc: st.error(str(exc))
        st.rerun()
    st.divider(); st.subheader("Ask your notes")
    loaded = st.session_state.pop("loaded_history", None)
    question = st.text_area("Question", value=loaded["question"] if loaded else "", height=100, placeholder="What is a deadlock?", label_visibility="collapsed")
    marks = st.radio("How many marks?", [2,4,8], index=[2,4,8].index(loaded["marks"]) if loaded else 1, horizontal=True)
    if st.button("Ask MarksMate", type="primary", use_container_width=True):
        if not question.strip(): st.error("Type a question first.")
        elif not manifest(subject).get("total_chunks", 0): st.error("Upload notes for this subject before asking a question.")
        else:
            status = st.status("Searching…", expanded=False)
            try:
                status.update(label="Searching…")
                chunks, score = retrieve(subject, question.strip())
                status.update(label="Reranking…"); time.sleep(.05)
                status.update(label="Writing your answer…")
                answer = generate_answer(question.strip(), marks, chunks, score)
                status.update(label="Done", state="complete")
                st.session_state["last_result"] = {"answer":answer,"chunks":chunks,"question":question.strip(),"marks":marks}
                save_history(subject, {"question":question.strip(),"marks":marks,"answer":answer,"sources":[{"filename":x["source_filename"],"page":x["page_number"]} for x in chunks]})
            except Exception as exc:
                status.update(label="Could not complete the request", state="error"); st.error(str(exc))
    result = st.session_state.get("last_result")
    if result:
        st.divider(); st.subheader(f"{result['marks']}-mark answer")
        css = "answer refusal" if result["answer"] == REFUSAL else "answer"
        st.markdown(f'<div class="{css}">{result["answer"].replace(chr(10), "<br><br>")}</div>', unsafe_allow_html=True)
        with st.expander("Sources used"):
            for x in result["chunks"]:
                st.markdown(f"**{x['source_filename']} — page {x['page_number']}**")
                st.caption(x["text"])

if __name__ == "__main__": main()
