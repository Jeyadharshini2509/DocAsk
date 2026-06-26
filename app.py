import streamlit as st
import os
import tempfile
from pathlib import Path
from ingest import ingest_document, get_collection_stats, clear_collection
from query import answer_question

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="DocAsk – Document Q&A",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="collapsed",   # hides the sidebar by default
)

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    /* Hide the sidebar toggle and deploy button */
    [data-testid="collapsedControl"] { display: none; }
    #MainMenu { visibility: hidden; }
    header { visibility: hidden; }
    footer { visibility: hidden; }

    /* Chat input — pinned to bottom, prominent styling */
    .stChatInput {
        position: fixed;
        bottom: 1.5rem;
        width: 60%;
        z-index: 999;
    }
    .stChatInput > div {
        border: 2px solid #6366f1 !important;
        border-radius: 12px !important;
        box-shadow: 0 0 0 4px rgba(99, 102, 241, 0.15) !important;
        background: #ffffff !important;
    }
    .stChatInput > div:focus-within {
        border-color: #4f46e5 !important;
        box-shadow: 0 0 0 4px rgba(99, 102, 241, 0.25) !important;
    }
    .stChatInput textarea {
        color: #111827 !important;
        font-size: 0.95rem !important;
    }

    /* Pad bottom of chat history so last message isn't hidden behind input */
    .chat-history {
        padding-bottom: 120px;
    }

    .source-card {
        background: #f9fafb;
        border-left: 4px solid #6366f1;
        border-radius: 6px;
        padding: 0.75rem 1rem;
        margin-bottom: 0.5rem;
        font-size: 0.875rem;
    }
    .answer-box {
        background: #f0fdf4;
        border-left: 4px solid #22c55e;
        border-radius: 6px;
        padding: 1rem 1.25rem;
        margin: 0.5rem 0;
    }
    .stat-box {
        background: #eff6ff;
        border-radius: 8px;
        padding: 0.75rem;
        text-align: center;
        margin-bottom: 0.5rem;
    }
    .main-header {
        font-size: 1.8rem;
        font-weight: 700;
    }
    .sub-header {
        color: #6b7280;
        font-size: 0.95rem;
        margin-bottom: 1.5rem;
    }
</style>
""", unsafe_allow_html=True)

# ── Session state ─────────────────────────────────────────────────────────────
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "ingested_files" not in st.session_state:
    st.session_state.ingested_files = []

# ── Layout: two columns ───────────────────────────────────────────────────────
left_col, right_col = st.columns([1, 2], gap="large")

# ── LEFT: Upload panel ────────────────────────────────────────────────────────
with left_col:
    st.markdown('<div class="main-header">📄 DocAsk</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Upload documents, ask questions</div>', unsafe_allow_html=True)

    st.subheader("Upload Documents")
    uploaded_files = st.file_uploader(
        "Choose files",
        type=["pdf", "docx", "txt"],
        accept_multiple_files=True,
        help="Supported: PDF, Word (.docx), Plain text (.txt)",
    )

    if uploaded_files:
        if st.button("Ingest Documents", type="primary", use_container_width=True):
            progress = st.progress(0)
            status = st.empty()
            new_files = []
            for i, f in enumerate(uploaded_files):
                status.text(f"Processing {f.name}...")
                suffix = Path(f.name).suffix
                with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                    tmp.write(f.read())
                    tmp_path = tmp.name
                try:
                    chunks = ingest_document(tmp_path, source_name=f.name)
                    new_files.append(f"{f.name} ({chunks} chunks)")
                except Exception as e:
                    st.error(f"Error: {e}")
                finally:
                    os.unlink(tmp_path)
                progress.progress((i + 1) / len(uploaded_files))
            st.session_state.ingested_files.extend(new_files)
            status.empty()
            progress.empty()
            st.success(f"✅ Ingested {len(new_files)} file(s)!")

    # Stats
    st.divider()
    st.subheader("Knowledge Base")
    stats = get_collection_stats()
    col1, col2 = st.columns(2)
    with col1:
        st.markdown(f'<div class="stat-box"><b>{stats["total_chunks"]}</b><br><small>chunks</small></div>', unsafe_allow_html=True)
    with col2:
        st.markdown(f'<div class="stat-box"><b>{stats["unique_sources"]}</b><br><small>documents</small></div>', unsafe_allow_html=True)

    if st.session_state.ingested_files:
        st.markdown("**Ingested files:**")
        for f in st.session_state.ingested_files:
            st.markdown(f"- {f}")

    if stats["total_chunks"] > 0:
        if st.button("🗑️ Clear all documents", use_container_width=True):
            clear_collection()
            st.session_state.ingested_files = []
            st.session_state.chat_history = []
            st.rerun()

# ── RIGHT: Chat panel ─────────────────────────────────────────────────────────
with right_col:
    st.subheader("Ask a Question")

    api_key = os.getenv("GROQ_API_KEY", "")
    if not api_key:
        st.warning("⚠️ GROQ_API_KEY not set. Add it to your .env file.")

    # Chat history — wrapped in a div with bottom padding so input never covers last message
    st.markdown('<div class="chat-history">', unsafe_allow_html=True)
    for item in st.session_state.chat_history:
        with st.chat_message("user"):
            st.write(item["question"])
        with st.chat_message("assistant"):
            st.markdown(f'<div class="answer-box">{item["answer"]}</div>', unsafe_allow_html=True)
            if item.get("sources"):
                with st.expander(f"📚 {len(item['sources'])} source chunk(s) used"):
                    for src in item["sources"]:
                        st.markdown(
                            f'<div class="source-card">'
                            f'<b>📄 {src["file"]}</b> &nbsp;|&nbsp; score: {src["score"]}<br>'
                            f'<span style="color:#374151">{src["text"]}</span>'
                            f'</div>',
                            unsafe_allow_html=True,
                        )
    st.markdown('</div>', unsafe_allow_html=True)

    # ── Chat input — always at the bottom ────────────────────────────────────
    stats = get_collection_stats()
    placeholder = (
        "Ask anything about your documents..."
        if stats["total_chunks"] > 0
        else "Upload and ingest a document first..."
    )
    question = st.chat_input(placeholder, disabled=stats["total_chunks"] == 0)

    if question:
        with st.chat_message("user"):
            st.write(question)
        with st.chat_message("assistant"):
            with st.spinner("Searching your documents..."):
                try:
                    result = answer_question(question)
                    answer = result["answer"]
                    sources = result["sources"]

                    st.markdown(f'<div class="answer-box">{answer}</div>', unsafe_allow_html=True)

                    if sources:
                        with st.expander(f"📚 {len(sources)} source chunk(s) used"):
                            for src in sources:
                                st.markdown(
                                    f'<div class="source-card">'
                                    f'<b>📄 {src["file"]}</b> &nbsp;|&nbsp; score: {src["score"]}<br>'
                                    f'<span style="color:#374151">{src["text"]}</span>'
                                    f'</div>',
                                    unsafe_allow_html=True,
                                )

                    st.session_state.chat_history.append({
                        "question": question,
                        "answer": answer,
                        "sources": sources,
                    })

                except Exception as e:
                    st.error(f"Error: {e}")