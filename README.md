# MarksMate

MarksMate is a ready-to-run local study assistant. A student uploads text-based PDF notes, selects a subject and mark value, asks a question, and receives a grounded answer with page citations. Notes stay on the machine running the app; only the question and retrieved chunks are sent to Gemini.

## Project structure

```text
marksmate/
├── app.py                      # production entrypoint: streamlit run app.py
├── frontend/
│   ├── __init__.py
│   └── app.py                  # Streamlit UI only
├── backend/
│   └── marksmate/
│       ├── answer.py           # Gemini prompt, mark templates, citation checks
│       ├── config.py           # paths, model names, retrieval constants
│       ├── models.py           # lazy local embedding/reranker loading
│       ├── retrieval.py         # FAISS + BM25 + RRF + reranking
│       ├── storage.py           # file-backed subjects, indexes, history
│       └── text.py              # PDF parsing, preprocessing, chunking
├── data/
│   └── subjects/               # generated local note data; do not commit
├── requirements.txt
├── .env.example
├── Dockerfile
└── docker-compose.yml
```

The frontend and backend are separated into different subfolders. `app.py` is only a small root launcher so the normal start command remains simple.

## Requirements

Choose one of these runtime options:

- Local Python: Python 3.10 or newer, pip, and internet access for first-time dependency/model downloads.
- Docker: Docker Engine and Docker Compose.
- A Gemini API key with access to `gemini-2.5-flash`.

The local BGE embedding model and cross-encoder are downloaded from Hugging Face on first use and then cached by the runtime. Gemini is the only online inference service used by the application.

## Option A: Run locally with Python

From the project root:

```bash
python -m venv .venv
```

Activate the environment:

```bash
# macOS / Linux
source .venv/bin/activate

# Windows PowerShell
.venv\\Scripts\\Activate.ps1
```

Install dependencies:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Create the environment file:

```bash
# macOS / Linux
cp .env.example .env

# Windows PowerShell
Copy-Item .env.example .env
```

Open `.env` and replace the placeholder value:

```env
GEMINI_API_KEY=your_real_gemini_api_key
```

Never commit `.env` or paste the key into source code.

Start the application:

```bash
streamlit run app.py
```

Open the URL printed by Streamlit, normally `http://localhost:8501`.

## Option B: Run with Docker Compose

Create `.env` in the project root and set `GEMINI_API_KEY` as above. Then run:

```bash
docker compose up --build -d
```

Open `http://localhost:8501`. The local `./data` directory is mounted into the container, so uploaded PDFs, indexes, metadata, and history persist across restarts.

View logs:

```bash
docker compose logs -f marksmate
```

Stop the app:

```bash
docker compose down
```

To rebuild after code changes:

```bash
docker compose down
docker compose build --no-cache
docker compose up -d
```

For a different port, change the left side of the port mapping in `docker-compose.yml`, for example `9000:8501`, then open `http://localhost:9000`.

## First-use workflow

1. Start MarksMate.
2. In the sidebar, select an existing subject or create one such as `operating systems`.
3. Upload one or more text-based PDFs.
4. Click **Index notes**. The first index can take time because the local embedding model is downloaded and loaded.
5. Type a question, choose 2, 4, or 8 marks, and click **Ask MarksMate**.
6. Expand **Sources used** to inspect the retrieved chunks and page numbers.
7. Use the sidebar history buttons to reopen previous questions.

Scanned image-only PDFs are intentionally rejected in v1. Upload a PDF with a selectable text layer.

## Test and verification guide

### 1. Static code check

```bash
python -m compileall -q .
```

### 2. Streamlit health check

Start the app in one terminal:

```bash
streamlit run app.py --server.headless true --server.port 8501
```

In another terminal:

```bash
curl http://127.0.0.1:8501/_stcore/health
```

Expected response:

```text
ok
```

### 3. Missing-key test

Temporarily rename `.env` or remove `GEMINI_API_KEY`, restart Streamlit, and confirm the page shows:

`GEMINI_API_KEY is missing. Add it to a .env file in the project folder, then restart Streamlit.`

The app must not crash. Indexing remains available, but answer generation is paused.

### 4. Namespace-isolation test

1. Create subject `subject-a` and upload notes containing a unique phrase.
2. Create subject `subject-b` and upload different notes.
3. Ask the first question under `subject-a`.
4. Confirm **Sources used** contains only files stored under subject A.
5. Repeat under subject B.

### 5. Grounding/refusal test

Ask a question whose answer clearly does not appear in the uploaded notes. Expected answer:

`This is not covered in your notes.`

No invented answer should be displayed.

### 6. Marks-size test

Ask the same notes-supported question at 2, 4, and 8 marks. Confirm the answer follows the respective structure and approximate word budget:

- 2 marks: 40–60 words, direct answer, no heading.
- 4 marks: 120–180 words, definition plus 2–3 key points.
- 8 marks: 350–500 words, introduction, sections, example, conclusion.

If the notes are too thin for 8 marks, the model must not invent content.

### 7. Document deletion and persistence test

1. Upload a PDF and index it.
2. Confirm the file appears in the sidebar.
3. Delete it with the `×` button.
4. Confirm its chunks disappear and the remaining subject data still works.
5. Restart the app and confirm other subjects/history remain available.

## Generated storage layout

```text
data/subjects/<subject>/
├── index.faiss
├── metadata.json
├── manifest.json
├── history.json
└── docs/
    └── uploaded.pdf
```

Do not commit `data/subjects/` because it contains the student's private notes. Back it up locally if desired.

## Production/private deployment guidance

The product specification is local-first and single-user. The safest deployment is on the student's laptop or a private machine using Docker Compose. Do not expose this instance publicly unless you understand that uploaded notes and local history will reside on that server.

If deploying behind a reverse proxy, forward WebSocket connections and proxy port 8501. Keep `.env` outside source control, restrict access to the host, and mount a persistent private volume for `/app/data`. Set `PORT` if your hosting provider supplies one; the Docker image already honors it.

This application intentionally has no login system because the product brief defines a local, single-user tool. A public multi-user deployment would require an authentication and data-isolation redesign before being considered safe.

## Troubleshooting

- **Missing API key:** create `.env` beside `app.py`, set `GEMINI_API_KEY`, and restart Streamlit.
- **Model download is slow:** the first indexing request downloads local models; wait for it to finish. Later runs use the cache.
- **PDF has no readable text:** use a text-based PDF; OCR is not included in v1.
- **Port already in use:** run `streamlit run app.py --server.port 8502` or change Docker's host-side port mapping.
- **Docker data disappeared:** confirm `./data:/app/data` is present in `docker-compose.yml` and that you are starting Compose from the project root.
- **Gemini errors:** verify the key, model access, internet connection, and that the key has not been revoked. The key is never printed by the app.
