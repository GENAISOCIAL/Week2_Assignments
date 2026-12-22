from dotenv import load_dotenv
load_dotenv()
import os

from langchain_openai import ChatOpenAI
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS

api_key = os.getenv("GROQ_API_KEY")
llm = ChatOpenAI(
    model="openai/gpt-oss-120b",
    api_key=api_key,
    base_url="https://api.groq.com/openai/v1",
)

# PDF illa. Direct-a namma data vechutom
docs = [
    Document(page_content="LangChain is a framework to build AI apps with LLM. It connects LLM with data and tools."),
    Document(page_content="LangChain can be used with Python and JavaScript. Python is most popular."),
    Document(page_content="Document Loader loads file. Ingestion is full process - Load, Split, Embed, Store."),
]

splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
chunks = splitter.split_documents(docs)

embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
vectorstore = FAISS.from_documents(chunks, embeddings)

prompts = ["Explain in 2 sentences about langchain", "Can langchain be used with other programming languages other than python", "what is the difference between a document loader and ingestion"]

for p in prompts:
    print("QUESTION:", p)
    results = vectorstore.similarity_search_with_score(p, k=2)
    for doc, score in results:
        print(f"Score: {score:.2f} | Chunk: {doc.page_content[:80]}")
    print("ANSWER:", llm.invoke(p).content)
    print("-----")