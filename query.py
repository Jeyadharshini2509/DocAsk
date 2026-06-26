"""
query.py — Retrieve relevant chunks from FAISS index and generate answers via Groq.
"""

import os
from dotenv import load_dotenv

load_dotenv()

from groq import Groq
from llama_index.core import StorageContext, Settings, load_index_from_storage
from llama_index.embeddings.huggingface import HuggingFaceEmbedding

Settings.embed_model = HuggingFaceEmbedding(model_name="sentence-transformers/all-MiniLM-L6-v2")
Settings.llm = None

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
STORAGE_PATH = "./faiss_store"
TOP_K = 4


def answer_question(question: str) -> dict:
    if not os.path.exists(STORAGE_PATH) or not os.listdir(STORAGE_PATH):
        return {
            "answer": "No documents found. Please upload and ingest documents first.",
            "sources": [],
        }

    # 1. Load index from disk
    storage_context = StorageContext.from_defaults(persist_dir=STORAGE_PATH)
    index = load_index_from_storage(storage_context)

    # 2. Retrieve top-K similar chunks
    retriever = index.as_retriever(similarity_top_k=TOP_K)
    nodes = retriever.retrieve(question)

    if not nodes:
        return {
            "answer": "No relevant information found in the uploaded documents.",
            "sources": [],
        }

    # 3. Build context
    context_parts = []
    sources = []
    for node in nodes:
        text = node.node.text.strip()
        file_name = node.node.metadata.get("file_name", "Unknown source")
        context_parts.append(f"[Source: {file_name}]\n{text}")
        sources.append({
            "file": file_name,
            "text": text[:300] + "..." if len(text) > 300 else text,
            "score": round(node.score, 3) if node.score else "N/A",
        })

    context = "\n\n---\n\n".join(context_parts)

    # 4. Build prompt
    prompt = f"""You are a helpful assistant that answers questions strictly based on the provided document context.

Rules:
- Answer ONLY using the information in the context below.
- If the answer is not in the context, say "I couldn't find that information in the uploaded documents."
- Be concise and clear.
- Mention which document the answer came from.

Context:
{context}

Question: {question}

Answer:"""

    if not GROQ_API_KEY:
        return {
            "answer": "GROQ_API_KEY is not set. Please add it to your .env file.",
            "sources": sources,
        }

    # 5. Call Groq — Llama 3.3 70B, 14,400 requests/day free
    client = Groq(api_key=GROQ_API_KEY)
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,   # low temperature = more factual, less hallucination
    )

    return {
        "answer": response.choices[0].message.content,
        "sources": sources,
    }