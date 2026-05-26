import os
from llama_index.core import (
    SimpleDirectoryReader,
    VectorStoreIndex,
    StorageContext,
)
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.vector_stores.chroma import ChromaVectorStore

# ---------------- PATHS ----------------

PDF_DIR = os.path.join("data", "pdfs")
HTML_TEXT_DIR = os.path.join("data", "website_text")
CHROMA_DIR = os.path.join("storage", "chroma")

os.makedirs(CHROMA_DIR, exist_ok=True)

# ---------------- EMBEDDING MODEL ----------------

embed_model = HuggingFaceEmbedding(
    model_name="sentence-transformers/all-mpnet-base-v2"
)

# ---------------- LOAD DOCUMENTS ----------------

def load_documents():
    documents = []

    print("📄 Loading PDF documents...")
    pdf_docs = SimpleDirectoryReader(PDF_DIR).load_data()
    for doc in pdf_docs:
        doc.metadata["source_type"] = "pdf"
        documents.append(doc)

    print("🌐 Loading HTML text documents...")
    html_docs = SimpleDirectoryReader(HTML_TEXT_DIR).load_data()
    for doc in html_docs:
        doc.metadata["source_type"] = "html"
        documents.append(doc)

    print(f"✅ Total documents loaded: {len(documents)}")
    return documents


# ---------------- VECTOR INGEST ----------------

def ingest_to_chroma(documents):

    vector_store = ChromaVectorStore.from_params(
        collection_name="eit2_documents",
        persist_dir=CHROMA_DIR
    )

    storage_context = StorageContext.from_defaults(
        vector_store=vector_store
    )

    print("🧠 Creating vector index (this may take time)...")

    VectorStoreIndex.from_documents(
        documents,
        storage_context=storage_context,
        embed_model=embed_model,
        show_progress=True
    )

    print("🏁 Vector ingestion complete!")


# ---------------- MAIN ----------------

if __name__ == "__main__":

    docs = load_documents()

    if not docs:
        raise ValueError("No documents found for ingestion")

    ingest_to_chroma(docs)
