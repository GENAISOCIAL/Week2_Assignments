import os
import tempfile

import streamlit as st
from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader
from langchain_community.vectorstores import FAISS
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

load_dotenv()

st.set_page_config(page_title="Multi-PDF RAG", page_icon="📚")
st.title("📚 Multi-PDF RAG App with Sources")
st.write("Upload several PDFs, ask a question, and check the source file and page.")

# API key from environment variable
if not os.getenv("GROQ_API_KEY"):
    st.error("GROQ_API_KEY is not set. Please add it to your .env file.")
    st.stop()

# 1. Upload multiple PDFs at once
files = st.file_uploader(
    "Upload PDFs",
    type="pdf",
    accept_multiple_files=True,
)

# 2. Index every upload into ONE vector database
if files and st.button("Build Index"):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
    )

    all_chunks = []

    with st.spinner("Reading and indexing your PDFs..."):
        for uploaded_file in files:
            # PyPDFLoader needs a real file path, so save it temporarily
            with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                tmp.write(uploaded_file.getbuffer())
                tmp_path = tmp.name

            loader = PyPDFLoader(tmp_path)
            pages = loader.load()

            # Replace temp path with the real file name in metadata
            for page in pages:
                page.metadata["source"] = uploaded_file.name

            chunks = splitter.split_documents(pages)
            all_chunks.extend(chunks)

            os.remove(tmp_path)

        # Groq has no embedding model, so use HuggingFace locally
        embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2"
        )
        st.session_state.store = FAISS.from_documents(all_chunks, embeddings)
        st.session_state.chunk_count = len(all_chunks)
        st.session_state.file_names = [f.name for f in files]

if "store" in st.session_state:
    st.success(
        f"Indexed {st.session_state.chunk_count} chunks "
        f"from {len(st.session_state.file_names)} files: "
        f"{', '.join(st.session_state.file_names)}"
    )

    # 3. Ask a question across every uploaded document
    question = st.text_input("Ask a question about your PDFs")

    if question:
        retriever = st.session_state.store.as_retriever(
            search_type="similarity",
            search_kwargs={"k": 4},
        )
        docs = retriever.invoke(question)

        context = "\n\n".join(
            f"[Source: {d.metadata['source']}, page {d.metadata['page'] + 1}]\n"
            f"{d.page_content}"
            for d in docs
        )

        prompt = ChatPromptTemplate.from_template(
            """Answer the question using only the context below.
If the answer is not in the context, say: I don't know based on the PDFs.
If two documents disagree, do not pick one silently.
Mention both answers and say which file each answer came from.

Context:
{context}

Question: {question}

Answer:"""
        )

        model = ChatGroq(model="openai/gpt-oss-20b", temperature=0)
        chain = prompt | model | StrOutputParser()

        with st.spinner("Thinking..."):
            answer = chain.invoke({"context": context, "question": question})

        st.subheader("Answer")
        st.write(answer)

        # 4. Show sources: file name + page number from metadata
        st.subheader("Sources")
        seen = set()
        for d in docs:
            source = d.metadata["source"]
            page = d.metadata["page"] + 1  # PyPDFLoader starts counting from 0
            if (source, page) not in seen:
                seen.add((source, page))
                st.caption(f"📄 {source} - page {page}")
else:
    st.info("Upload your PDFs and click Build Index to start.")