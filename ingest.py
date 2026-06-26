
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

from llama_index.core import (
    VectorStoreIndex,
    StorageContext,
    Settings,
    Document,
    load_index_from_storage,
)
from llama_index.core.node_parser import SentenceSplitter
from llama_index.embeddings.huggingface import HuggingFaceEmbedding

Settings.embed_model = HuggingFaceEmbedding(model_name="sentence-transformers/all-MiniLM-L6-v2")
Settings.llm = None

STORAGE_PATH = "./faiss_store"


def _extract_pdf_text(file_path: Path) -> str:
    """
    Try multiple PDF extraction methods so scanned or complex PDFs don't return empty text.
    """
    # Method 1: pypdf (fast, works for most text-based PDFs)
    try:
        from pypdf import PdfReader
        reader = PdfReader(str(file_path))
        pages = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                pages.append(text)
        full_text = "\n\n".join(pages).strip()
        if len(full_text) > 100:          # got meaningful content
            return full_text
    except Exception:
        pass

    # Method 2: LlamaIndex PDFReader fallback
    try:
        from llama_index.readers.file import PDFReader
        docs = PDFReader().load_data(file=file_path)
        return "\n\n".join(d.text for d in docs).strip()
    except Exception:
        pass

    return ""


def ingest_document(file_path: str, source_name: str = None) -> int:
    file_path = Path(file_path)
    source_name = source_name or file_path.name
    suffix = file_path.suffix.lower()

    # ── 1. Extract text ───────────────────────────────────────────────────────
    if suffix == ".pdf":
        text = _extract_pdf_text(file_path)
        if not text:
            raise ValueError(
                f"Could not extract text from {source_name}. "
                "The PDF may be scanned/image-only. Try a text-based PDF."
            )
        documents = [Document(text=text, metadata={"file_name": source_name})]

    elif suffix == ".docx":
        # python-docx is the most reliable way to read Word files
        # It extracts paragraphs, headings, and table cell text
        from docx import Document as DocxDocument
        word_doc = DocxDocument(str(file_path))

        extracted = []
        # Extract all paragraphs (includes headings, body text)
        for para in word_doc.paragraphs:
            if para.text.strip():
                extracted.append(para.text.strip())

        # Also extract text from tables (many project docs have tables)
        for table in word_doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        extracted.append(cell.text.strip())

        text = "\n\n".join(extracted)
        if not text:
            raise ValueError(
                f"Could not extract text from {source_name}. "
                "The Word document may be empty or corrupted."
            )
        documents = [Document(text=text, metadata={"file_name": source_name})]

    else:  # .txt
        text = open(file_path, "r", encoding="utf-8", errors="ignore").read()
        documents = [Document(text=text, metadata={"file_name": source_name})]

    # ── 2. Chunk — smaller chunks = better retrieval for specific questions ───
    nodes = SentenceSplitter(
        chunk_size=300,    # reduced from 512 — retrieves more precise sections
        chunk_overlap=50,
    ).get_nodes_from_documents(documents)

    if not nodes:
        raise ValueError(f"No content could be extracted from {source_name}.")

    # ── 3. Build or update FAISS index ───────────────────────────────────────
    if os.path.exists(STORAGE_PATH) and os.listdir(STORAGE_PATH):
        storage_context = StorageContext.from_defaults(persist_dir=STORAGE_PATH)
        index = load_index_from_storage(storage_context)
        index.insert_nodes(nodes)
    else:
        os.makedirs(STORAGE_PATH, exist_ok=True)
        index = VectorStoreIndex(nodes)

    index.storage_context.persist(persist_dir=STORAGE_PATH)
    return len(nodes)


def get_collection_stats() -> dict:
    try:
        if not os.path.exists(STORAGE_PATH) or not os.listdir(STORAGE_PATH):
            return {"total_chunks": 0, "unique_sources": 0}
        storage_context = StorageContext.from_defaults(persist_dir=STORAGE_PATH)
        index = load_index_from_storage(storage_context)
        nodes = list(index.storage_context.docstore.docs.values())
        sources = set(
            n.metadata.get("file_name", "")
            for n in nodes if hasattr(n, "metadata")
        )
        return {"total_chunks": len(nodes), "unique_sources": len([s for s in sources if s])}
    except Exception:
        return {"total_chunks": 0, "unique_sources": 0}


def clear_collection():
    import shutil
    if os.path.exists(STORAGE_PATH):
        shutil.rmtree(STORAGE_PATH)