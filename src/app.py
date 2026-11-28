"""Streamlit dashboard for the local UniBuddy PDF assistant."""

from datetime import datetime
from pathlib import Path
from uuid import uuid4

import streamlit as st

from answer_question import DEFAULT_MODEL, DEFAULT_TOP_K, run_question
from document_library import (
    LibraryDocument,
    get_library_documents,
    remove_library_document,
)
from document_pipeline import ProcessedDocument, process_uploaded_pdf


PROJECT_FOLDER = Path(__file__).resolve().parent.parent
LOGO_PATH = PROJECT_FOLDER / "assets" / "unibuddy-logo.png"
ASSISTANT_IMAGE_PATH = PROJECT_FOLDER / "assets" / "unibuddy-assistant.png"
SUGGESTED_QUESTIONS = (
    "What is the main topic?",
    "What are the key ideas?",
    "Explain a difficult concept simply.",
)


st.set_page_config(
    page_title="UniBuddy — Smart Librarian",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="auto",
)

st.markdown(
    """
    <style>
    :root {
        --ub-ink: #17213f;
        --ub-muted: #68728c;
        --ub-purple: #6846d7;
        --ub-blue: #7aaeff;
        --ub-line: #e7eaf2;
        --ub-surface: #ffffff;
        --ub-page: #f7f8fc;
    }

    .stApp {
        background:
            radial-gradient(ellipse at 82% 0%, #eeeaff 0, transparent 34rem),
            var(--ub-page);
        color: var(--ub-ink);
    }
    [data-testid="stHeader"] { background: transparent; }
    [data-testid="stMainBlockContainer"] {
        max-width: 1480px;
        padding: 1.8rem 2rem 4rem;
    }
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #121b38 0%, #202b50 100%);
    }
    [data-testid="stSidebar"] * { color: #f5f6ff; }
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
        color: #b7c0db;
    }
    [data-testid="stSidebar"] [data-testid="stImage"] img {
        border-radius: 12px;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.18);
    }
    [data-testid="stSidebar"] [data-testid="stButton"] button {
        min-height: 2.55rem;
        border: 1px solid #536080;
        border-radius: 11px;
        background: #303b61;
        color: #ffffff;
    }
    [data-testid="stSidebar"] [data-testid="stButton"] button:hover {
        border-color: #b7a4ff;
        background: #3a4770;
    }
    [data-testid="stSidebar"] [data-testid="stRadio"] label {
        border-radius: 10px;
    }
    h1, h2, h3 { color: var(--ub-ink); letter-spacing: -0.035em; }
    p, label { color: #38435d; }
    [data-testid="stMetric"] {
        padding: 0.95rem 1.1rem;
        border: 1px solid var(--ub-line);
        border-radius: 16px;
        background: rgba(255, 255, 255, 0.9);
        box-shadow: 0 8px 24px rgba(34, 43, 80, 0.04);
    }
    [data-testid="stMetricLabel"] { color: var(--ub-muted); }
    [data-testid="stMetricValue"] { color: var(--ub-ink) !important; }
    [data-testid="stTextInput"] input {
        min-height: 3rem;
        border-radius: 12px;
        border-color: #dfe3ef;
        background: #fbfcff;
        color: var(--ub-ink) !important;
    }
    [data-testid="stTextInput"] input::placeholder {
        color: #8992a8 !important;
        opacity: 1;
    }
    [data-testid="stTextInput"] input:focus {
        border-color: var(--ub-purple) !important;
        box-shadow: 0 0 0 3px rgba(104, 70, 215, 0.17) !important;
    }
    [data-testid="stMain"] [data-testid="stButton"] button[kind="secondary"] {
        border: 1px solid var(--ub-line);
        border-radius: 12px;
        background: #ffffff !important;
        color: var(--ub-ink) !important;
    }
    [data-testid="stMain"] [data-testid="stButton"] button[kind="secondary"]:hover {
        background: #f5f2ff !important;
    }
    [data-testid="stMain"] [data-testid="stButton"] button[kind="primary"] {
        border-color: var(--ub-purple) !important;
        background: var(--ub-purple) !important;
        color: #ffffff !important;
    }
    [data-testid="stMain"] [data-testid="stButton"] button[kind="primary"]:hover {
        background: #5435bd !important;
    }
    [data-testid="stMain"] [data-testid="stFormSubmitButton"]
    button[kind="primaryFormSubmit"] {
        min-height: 3rem;
        border-color: var(--ub-purple) !important;
        border-radius: 12px;
        background: var(--ub-purple) !important;
        color: #ffffff !important;
    }
    [data-testid="stMain"] [data-testid="stFormSubmitButton"]
    button[kind="primaryFormSubmit"] * {
        color: #ffffff !important;
    }
    [data-testid="stMain"] [data-testid="stFormSubmitButton"]
    button[kind="primaryFormSubmit"]:hover {
        background: #5435bd !important;
    }
    [data-testid="stButton"] button,
    [data-testid="stFormSubmitButton"] button {
        transition: border-color 140ms ease, background 140ms ease,
                    transform 140ms ease;
    }
    [data-testid="stButton"] button:hover,
    [data-testid="stFormSubmitButton"] button:hover {
        transform: translateY(-1px);
    }
    [data-testid="stForm"] {
        padding: 0.8rem 0.9rem 0.5rem;
        border: 1px solid var(--ub-line);
        border-radius: 18px;
        background: var(--ub-surface);
        box-shadow: 0 12px 32px rgba(34, 43, 80, 0.06);
    }
    [data-testid="stFileUploader"] section {
        border: 1.5px dashed #aab4ca;
        border-radius: 16px;
        background: #fbfcff;
        transition: border-color 140ms ease, background 140ms ease;
    }
    [data-testid="stFileUploader"] section:hover {
        border-color: var(--ub-purple);
        background: #f8f6ff;
    }
    [data-testid="stMain"] [data-testid="stAlert"] {
        border-radius: 14px;
        color: var(--ub-ink) !important;
    }
    [data-testid="stMain"] [data-testid="stAlert"] > div {
        border: 1px solid var(--ub-line);
        border-radius: 14px;
        background: #ffffff !important;
        color: var(--ub-ink) !important;
    }
    [data-testid="stMain"] [data-testid="stAlert"] p {
        color: var(--ub-ink) !important;
    }
    [data-testid="stMain"] [class*="st-key-ub-user-message"] {
        max-width: 78%;
        margin-left: auto;
        padding: 0.8rem 1rem;
        border: 1px solid #e1dafa;
        border-radius: 18px 18px 4px 18px;
        background: #f0edff;
    }
    [data-testid="stMain"] [class*="st-key-ub-assistant-message"] {
        max-width: 92%;
        margin-right: auto;
        padding: 0.8rem 1rem;
        border: 1px solid var(--ub-line);
        border-radius: 18px 18px 18px 4px;
        background: #ffffff;
        box-shadow: 0 5px 18px rgba(34, 43, 80, 0.035);
    }
    [data-testid="stExpander"] {
        border-color: var(--ub-line);
        border-radius: 12px;
        background: #ffffff;
    }
    [data-testid="stImage"] img {
        border-radius: 18px;
        box-shadow: 0 16px 38px rgba(33, 39, 78, 0.13);
    }
    a { color: var(--ub-purple) !important; }
    :focus-visible { outline: 3px solid #91baff !important; outline-offset: 2px; }

    @media (max-width: 900px) {
        [data-testid="stMainBlockContainer"] {
            padding: 1.4rem 1.35rem 3rem;
        }
    }
    @media (max-width: 600px) {
        [data-testid="stMainBlockContainer"] {
            padding: 1rem 0.9rem 2.5rem;
        }
        [data-testid="stMain"] [class*="st-key-ub-user-message"],
        [data-testid="stMain"] [class*="st-key-ub-assistant-message"] {
            max-width: 100%;
        }
    }
    @media (prefers-reduced-motion: reduce) {
        *, *::before, *::after {
            scroll-behavior: auto !important;
            animation-duration: 0.01ms !important;
            transition-duration: 0.01ms !important;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(ttl=30)
def load_library_documents() -> list[LibraryDocument]:
    return get_library_documents()


def _new_conversation_record() -> dict[str, object]:
    return {
        "id": uuid4().hex,
        "title": "New conversation",
        "updated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "messages": [],
    }


def start_new_conversation() -> None:
    conversation = _new_conversation_record()
    st.session_state["conversations"].append(conversation)
    st.session_state["active_conversation_id"] = conversation["id"]
    st.session_state["active_view"] = "Ask UniBuddy"
    st.session_state["question_draft"] = ""


def select_conversation(conversation_id: str) -> None:
    st.session_state["active_conversation_id"] = conversation_id
    st.session_state["active_view"] = "Ask UniBuddy"
    st.session_state["question_draft"] = ""


def choose_suggested_question(question: str) -> None:
    st.session_state["question_draft"] = question


def request_document_removal(document_id: str) -> None:
    st.session_state["pending_delete_id"] = document_id


def navigate_to_documents() -> None:
    st.session_state["active_view"] = "Documents"


def _active_conversation() -> dict[str, object] | None:
    active_id = st.session_state["active_conversation_id"]
    return next(
        (
            conversation
            for conversation in st.session_state["conversations"]
            if conversation["id"] == active_id
        ),
        None,
    )


def _format_file_size(size: int) -> str:
    if size < 1024 * 1024:
        return f"{size / 1024:.0f} KB"
    return f"{size / (1024 * 1024):.1f} MB"


def _format_conversation_title(title: str) -> str:
    return title if len(title) <= 27 else f"{title[:26]}…"


def _append_question_and_answer(question: str, answer: str, chunks: list) -> None:
    conversation = _active_conversation()
    if conversation is None:
        conversation = _new_conversation_record()
        st.session_state["conversations"].append(conversation)
        st.session_state["active_conversation_id"] = conversation["id"]

    messages = conversation["messages"]
    if not messages:
        conversation["title"] = " ".join(question.split())[:48]
    messages.extend(
        [
            {"role": "user", "content": question, "chunks": []},
            {"role": "assistant", "content": answer, "chunks": chunks},
        ]
    )
    conversation["updated_at"] = datetime.now().astimezone().isoformat(
        timespec="seconds"
    )


def _render_sources(chunks: list[dict]) -> None:
    passage_label = "passage" if len(chunks) == 1 else "passages"
    with st.expander(f"Sources used ({len(chunks)} {passage_label})"):
        for rank, chunk in enumerate(chunks, start=1):
            st.markdown(f"**Passage {rank}**")
            st.text(
                f"{chunk['source']} · page {chunk['page']} · "
                f"chunk {chunk['chunk']} · cosine distance {chunk['distance']:.4f}"
            )
            st.text(chunk["document"])


def _render_conversation(conversation: dict[str, object] | None) -> None:
    messages = conversation["messages"] if conversation else []
    if not messages:
        st.info(
            "Ask a question about your indexed PDFs. UniBuddy will show the "
            "retrieved passages beneath its answer."
        )
        return

    for index, message in enumerate(messages):
        role = message["role"]
        key = f"ub-{role}-message-{index}"
        with st.container(key=key):
            if role == "user":
                st.caption("You")
                st.text(message["content"])
                continue

            st.caption("UniBuddy")
            st.markdown(message["content"])
            with st.expander("Copy answer"):
                st.code(message["content"], language=None, wrap_lines=True)
            if message["chunks"]:
                _render_sources(message["chunks"])


def _render_sidebar(
    documents: list[LibraryDocument],
) -> int:
    with st.sidebar:
        if LOGO_PATH.is_file():
            st.image(str(LOGO_PATH), width=190)
        else:
            st.markdown("## UniBuddy")

        st.radio(
            "Workspace",
            ("Ask UniBuddy", "Documents"),
            key="active_view",
            label_visibility="collapsed",
        )
        st.button(
            "New conversation",
            key="new_conversation",
            icon=":material/add_comment:",
            width="stretch",
            on_click=start_new_conversation,
        )

        st.markdown("#### Your library")
        document_label = "document" if len(documents) == 1 else "documents"
        st.caption(f"{len(documents)} indexed {document_label}")
        if documents:
            for document in documents[:4]:
                st.text(document.name)
            if len(documents) > 4:
                st.caption(f"and {len(documents) - 4} more")
        else:
            st.caption("No indexed PDFs yet.")
        st.button(
            "Manage documents",
            key="manage_documents",
            icon=":material/folder_open:",
            width="stretch",
            on_click=navigate_to_documents,
        )

        st.markdown("#### Recent conversations")
        st.caption("Available for this browser session only.")
        recent = sorted(
            st.session_state["conversations"],
            key=lambda conversation: conversation["updated_at"],
            reverse=True,
        )
        if not recent:
            st.caption("Your questions will appear here.")
        for conversation in recent[:8]:
            title = _format_conversation_title(str(conversation["title"]))
            st.button(
                title,
                key=f"open_conversation_{conversation['id']}",
                icon=":material/chat_bubble_outline:",
                width="stretch",
                on_click=select_conversation,
                args=(str(conversation["id"]),),
            )

        top_k = DEFAULT_TOP_K
        if st.session_state["active_view"] == "Ask UniBuddy":
            st.divider()
            top_k = st.select_slider(
                "Passages to check",
                options=list(range(1, 6)),
                value=DEFAULT_TOP_K,
                help="More passages can add context, but may also include less relevant text.",
            )
            st.caption(f"Answer model: {DEFAULT_MODEL}")
        return top_k


def _render_assistant_page(
    documents: list[LibraryDocument],
    top_k: int,
) -> None:
    conversation = _active_conversation()
    messages = conversation["messages"] if conversation else []

    if not messages:
        hero_text, hero_art = st.columns([1.3, 0.9], gap="large")
        with hero_text:
            st.markdown(
                """
                <div style="display:inline-block;margin:0.4rem 0 0.5rem;
                            padding:0.35rem 0.75rem;border:1px solid #e4defb;
                            border-radius:999px;background:#f2efff;
                            color:#5a3bc4;font-size:0.82rem;font-weight:650;">
                  YOUR SMART LIBRARIAN FOR COLLEGE LIFE
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.title("Your course PDFs, ready to answer.")
            st.write(
                "Ask in everyday language. UniBuddy searches your local PDF "
                "library and answers with passages you can verify."
            )
            st.markdown("[↓ Ask your first question](#ask-your-pdf)")
        with hero_art:
            if ASSISTANT_IMAGE_PATH.is_file():
                st.image(str(ASSISTANT_IMAGE_PATH), width="stretch")
    else:
        title = str(conversation["title"])
        st.title(title if title != "New conversation" else "Ask your PDF")
        st.caption(
            "Answers are grounded in retrieved passages. Open Sources to inspect them."
        )

    total_chunks = sum(document.chunk_count for document in documents)
    metrics = st.columns(3)
    metrics[0].metric("Documents", len(documents))
    metrics[1].metric("Indexed passages", total_chunks)
    metrics[2].metric("Answer model", DEFAULT_MODEL)

    if not messages:
        st.markdown("### Start with a question")
        suggestion_columns = st.columns(len(SUGGESTED_QUESTIONS))
        for column, suggested_question in zip(
            suggestion_columns, SUGGESTED_QUESTIONS
        ):
            with column:
                st.button(
                    suggested_question,
                    key=f"suggestion_{suggested_question}",
                    width="stretch",
                    on_click=choose_suggested_question,
                    args=(suggested_question,),
                )
    else:
        st.markdown("### Conversation")
        _render_conversation(conversation)

    st.markdown('<div id="ask-your-pdf"></div>', unsafe_allow_html=True)
    with st.form("question_form", clear_on_submit=True):
        input_column, send_column = st.columns([0.78, 0.22], gap="small")
        with input_column:
            question = st.text_input(
                "Your question",
                placeholder="Ask a question about your course materials...",
                key="question_draft",
                label_visibility="collapsed",
            )
        with send_column:
            submitted = st.form_submit_button(
                "Send",
                icon=":material/send:",
                type="primary",
                width="stretch",
            )

    if submitted:
        if not question.strip():
            st.warning("Type a question first.")
        else:
            try:
                with st.spinner(
                    "Searching the library and preparing an answer..."
                ):
                    answer, chunks = run_question(question, top_k=top_k)
            except (RuntimeError, ValueError) as error:
                st.error(f"Could not answer this question: {error}")
            else:
                _append_question_and_answer(question, answer, chunks)
                st.rerun()

    st.caption(
        "UniBuddy may make mistakes. Verify answers against the cited passages."
    )


def _render_document_page(documents: list[LibraryDocument]) -> None:
    st.title("Your documents")
    st.write(
        "Add a text-based PDF to your local library. UniBuddy runs the existing "
        "extract → chunk → embed → store pipeline on this computer."
    )

    notice = st.session_state.pop("library_notice", None)
    if notice:
        st.success(notice)

    st.markdown("### Add a course PDF")
    uploaded_file = st.file_uploader(
        "Drop a PDF here, or browse your files",
        type=["pdf"],
        key=f"pdf_upload_{st.session_state['upload_widget_version']}",
        help="Text-based PDFs are supported. Scanned PDFs need OCR, which is not included.",
    )
    if uploaded_file is not None:
        st.caption(f"Selected: {uploaded_file.name}")
        st.caption(f"File size: {_format_file_size(uploaded_file.size)}")
        if st.button(
            "Process and add to library",
            key="process_uploaded_pdf",
            type="primary",
            icon=":material/upload_file:",
            width="stretch",
        ):
            try:
                with st.status("Preparing your PDF...", expanded=True) as progress:
                    processed = process_uploaded_pdf(
                        uploaded_file.getvalue(),
                        uploaded_file.name,
                        on_step=lambda label: progress.update(
                            label=label,
                            state="running",
                        ),
                    )
                    page_label = (
                        "text-bearing page"
                        if processed.page_count == 1
                        else "text-bearing pages"
                    )
                    progress.update(
                        label=(
                            f"Indexed {processed.chunk_count} passages from "
                            f"{processed.page_count} {page_label}."
                        ),
                        state="complete",
                        expanded=False,
                    )
            except (OSError, RuntimeError, ValueError) as error:
                progress.update(
                    label="PDF processing failed",
                    state="error",
                )
                st.error(f"The PDF was not added: {error}")
            else:
                load_library_documents.clear()
                st.session_state["upload_widget_version"] += 1
                page_label = (
                    "page with searchable text"
                    if processed.page_count == 1
                    else "pages with searchable text"
                )
                st.session_state["library_notice"] = (
                    f"Added {processed.name}: {processed.page_count} {page_label} "
                    f"and "
                    f"{processed.chunk_count} searchable passages."
                )
                st.rerun()
    else:
        st.caption("Your file is only processed after you press the button.")

    st.divider()
    st.markdown("### Indexed documents")
    if not documents:
        st.info("Your indexed PDFs will appear here after processing.")
        return

    for document in documents:
        with st.container(border=True):
            details, actions = st.columns([0.78, 0.22], vertical_alignment="center")
            with details:
                st.text(document.name)
                page_label = (
                    "text-bearing page"
                    if document.page_count == 1
                    else "text-bearing pages"
                )
                st.caption(
                    f"{document.page_count} {page_label} · "
                    f"{document.chunk_count} searchable passages"
                )
            with actions:
                if st.button(
                    "Remove",
                    key=f"remove_document_{document.document_id}",
                    icon=":material/delete:",
                    width="stretch",
                ):
                    request_document_removal(document.document_id)
                    st.rerun()


@st.dialog("Remove this document?", width="small", dismissible=False)
def _confirm_document_removal() -> None:
    document_id = st.session_state["pending_delete_id"]
    document = next(
        (
            item
            for item in load_library_documents()
            if item.document_id == document_id
        ),
        None,
    )
    if document is None:
        st.warning("This document is no longer in the library.")
        if st.button("Close", key="close_remove_dialog"):
            st.session_state["pending_delete_id"] = None
            st.rerun()
        return

    st.write(f"Remove **{document.name}** from the searchable library?")
    if document.is_browser_upload:
        st.caption(
            "This also deletes the PDF and generated files saved by this app."
        )
    else:
        st.caption(
            "This removes its indexed passages. Source files outside browser "
            "uploads are left untouched."
        )

    cancel_column, remove_column = st.columns(2)
    with cancel_column:
        if st.button("Cancel", key="cancel_remove_document", width="stretch"):
            st.session_state["pending_delete_id"] = None
            st.rerun()
    with remove_column:
        if st.button(
            "Remove",
            key="confirm_remove_document",
            type="primary",
            icon=":material/delete:",
            width="stretch",
        ):
            try:
                removed_chunks = remove_library_document(
                    document_id,
                    document.name,
                )
            except (OSError, RuntimeError, ValueError) as error:
                st.error(f"Could not remove the document: {error}")
            else:
                load_library_documents.clear()
                st.session_state["pending_delete_id"] = None
                st.session_state["library_notice"] = (
                    f"Removed {document.name} and {removed_chunks} indexed passages."
                )
                st.rerun()


for state_key, initial_value in (
    ("conversations", []),
    ("active_conversation_id", None),
    ("active_view", "Ask UniBuddy"),
    ("question_draft", ""),
    ("pending_delete_id", None),
    ("upload_widget_version", 0),
    ("library_notice", None),
):
    if state_key not in st.session_state:
        st.session_state[state_key] = initial_value

library_documents = load_library_documents()
top_k = _render_sidebar(library_documents)

if st.session_state["active_view"] == "Documents":
    _render_document_page(library_documents)
else:
    _render_assistant_page(library_documents, top_k)

if st.session_state["pending_delete_id"] is not None:
    _confirm_document_removal()
