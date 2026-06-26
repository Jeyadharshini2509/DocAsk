# DocuAsk — RAG Document Q&A System

Upload PDF, Word, or text documents and ask questions about them. Powered by **LlamaIndex**, **ChromaDB**, and **Google Gemini**.

---

## What this project does

1. You upload documents (PDF, DOCX, TXT)
2. The system splits them into chunks and stores them in ChromaDB (a vector database)
3. When you ask a question, it finds the most relevant chunks and sends them to Gemini
4. Gemini generates an answer based only on your documents, with source references shown

---

## Project structure

```
rag-project/
├── app.py              ← Streamlit UI (the whole frontend)
├── ingest.py           ← Document loading, chunking, embedding, storage
├── query.py            ← Retrieval + Gemini answer generation
├── requirements.txt    ← All Python dependencies
├── .env.example        ← Template for your API key
├── .gitignore
├── .streamlit/
│   └── config.toml     ← Streamlit theme settings
└── sample_docs/
    └── ai_introduction.txt   ← Test document to get started
```

---

## How to run locally (step by step)

### Step 1 — Get a free Gemini API key

1. Go to https://aistudio.google.com
2. Click "Get API key" → "Create API key"
3. Copy the key (starts with `AIza...`)

### Step 2 — Set up the project

Open your terminal in the project folder and run:

```bash
# Create a virtual environment
python -m venv venv

# Activate it
# On Mac/Linux:
source venv/bin/activate
# On Windows:
venv\Scripts\activate

# Install all dependencies
pip install -r requirements.txt
```

> First install takes 3–5 minutes (downloads the embedding model ~90MB)

### Step 3 — Add your API key

```bash
# Copy the example file
cp .env.example .env

# Open .env and replace the placeholder with your actual key:
# GEMINI_API_KEY=AIzaSy...your-actual-key-here
```

On Windows: just open `.env` in Notepad and edit it.

### Step 4 — Run the app

```bash
streamlit run app.py
```

Your browser will open at **http://localhost:8501** automatically.

### Step 5 — Test it

1. Click "Browse files" and upload `sample_docs/ai_introduction.txt`
2. Click "Ingest Documents"
3. Ask: *"What is RAG and how does it work?"*
4. You should see an answer with the source chunk shown below it

---

## How to deploy (free, public URL)

### Option A — Hugging Face Spaces (Recommended, completely free)

1. Create a free account at https://huggingface.co
2. Go to https://huggingface.co/new-space
3. Set:
   - Space name: `docuask` (or any name)
   - SDK: **Streamlit**
   - Visibility: Public
4. Click "Create Space"
5. Upload all your project files (app.py, ingest.py, query.py, requirements.txt, .streamlit/)
6. Go to **Settings → Variables and secrets**
7. Add a secret: `GEMINI_API_KEY` = your actual key
8. The app will build automatically — takes ~3 minutes
9. Your public URL: `https://huggingface.co/spaces/YOUR_USERNAME/docuask`

### Option B — Render.com (Also free)

1. Push your code to GitHub (exclude `.env` and `chroma_db/` via `.gitignore`)
2. Go to https://render.com and sign up
3. New → Web Service → connect your GitHub repo
4. Settings:
   - Build command: `pip install -r requirements.txt`
   - Start command: `streamlit run app.py`
5. Add environment variable: `GEMINI_API_KEY` = your key
6. Deploy!

---

## Key concepts (for your interview)

| Term | What it means |
|------|---------------|
| **Embedding** | Converting text to a list of numbers that capture its meaning |
| **Vector store** | A database that finds similar vectors (ChromaDB) |
| **Chunking** | Splitting documents into smaller pieces for better retrieval |
| **Retrieval** | Finding the chunks most similar to the user's question |
| **Augmented generation** | Giving those chunks to the LLM as context for its answer |
| **LlamaIndex** | The framework that manages ingestion and retrieval |
| **Gemini** | Google's LLM that generates the final answer |

---

## Common questions you might get in the interview

**Q: Why chunk documents instead of sending the whole thing to the LLM?**
A: LLMs have a context window limit (they can only process so much text at once). Chunking lets you send only the relevant parts, which is faster and cheaper.

**Q: Why use a vector database instead of a regular database?**
A: Regular databases search by exact keyword match. Vector databases search by semantic meaning — so "car" would match "automobile" even if the word "car" isn't in the document.

**Q: What embedding model are you using and why?**
A: `all-MiniLM-L6-v2` from Sentence Transformers — it's fast, lightweight, runs locally (no API cost), and performs very well for document retrieval tasks.

**Q: How does ChromaDB store vectors?**
A: ChromaDB persists vectors to disk in a local folder (`chroma_db/`). It uses approximate nearest neighbor search (ANN) to find similar vectors quickly even with thousands of chunks.
