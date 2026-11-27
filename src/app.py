"""Simple Streamlit page for asking questions about the stored PDF."""

import streamlit as st

from answer_question import DEFAULT_MODEL, DEFAULT_TOP_K, run_question


st.set_page_config(page_title="UniBuddy", page_icon="📚")
st.title("UniBuddy — Smart Librarian")
st.write("Ask a question about the PDF stored in the local Chroma collection.")

with st.form("question_form"):
    question = st.text_input(
        "Your question",
        placeholder="What are the risks of artificial intelligence?",
    )
    top_k = st.select_slider(
        "How many text passages should I check?",
        options=list(range(1, 6)),
        value=DEFAULT_TOP_K,
    )
    submitted = st.form_submit_button("Ask UniBuddy")

if submitted:
    if not question.strip():
        st.warning("Type a question first.")
    else:
        with st.spinner("Searching the PDF and preparing an answer..."):
            try:
                answer, chunks = run_question(
                    question,
                    top_k=top_k,
                    model=DEFAULT_MODEL,
                )
            except (RuntimeError, ValueError) as error:
                st.error(f"Could not answer this question: {error}")
            else:
                st.subheader("Answer")
                st.write(answer)

                with st.expander("Show retrieved passages"):
                    for rank, chunk in enumerate(chunks, start=1):
                        st.markdown(
                            f"**Passage {rank} — {chunk['source']}, "
                            f"page {chunk['page']}, chunk {chunk['chunk']}**"
                        )
                        st.caption(f"Cosine distance: {chunk['distance']:.4f}")
                        st.write(chunk["document"])
