import os
import time
import logging
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from llama_index.core import (
    SimpleDirectoryReader,
    VectorStoreIndex,
    StorageContext,
)
from .embeddings_util import get_embedding_model
from .chroma_retriever import get_collection, CHROMA_PATH as CHROMA_DIR
from llama_index.vector_stores.chroma import ChromaVectorStore
from neo4j import GraphDatabase
import PyPDF2


# ---------------- CONFIG ---------------- #
# Assuming script is in backend/app/
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PDF_DIR = os.path.join(ROOT_DIR, "data", "pdfs")
HTML_DIR = os.path.join(ROOT_DIR, "data", "website_text")
CHROMA_DIR = os.path.join(ROOT_DIR, "storage", "chroma")
COLLECTION_NAME = "eit2_documents"

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "eitchat2.0")

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s', datefmt='%Y-%m-%d %H:%M:%S')

# ---------------- MODELS & DRIVERS ---------------- #
# Wrap singleton for LlamaIndex
from llama_index.core.embeddings import BaseEmbedding
class SharedEmbedding(BaseEmbedding):
    def _get_query_embedding(self, query): return get_embedding_model().encode(query).tolist()
    def _get_text_embedding(self, text): return get_embedding_model().encode(text).tolist()
    def _get_text_embeddings(self, texts): return get_embedding_model().encode(texts).tolist()
    async def _aget_query_embedding(self, query): return self._get_query_embedding(query)

embed_model = SharedEmbedding()
neo4j_driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))

# ---------------- CORE LOGIC ---------------- #

def read_file_text(file_path):
    try:
        if file_path.endswith(".pdf"):
            text = ""
            with open(file_path, "rb") as f:
                reader = PyPDF2.PdfReader(f)
                for page in reader.pages:
                    text += page.extract_text() or ""
            return text
        else:
            with open(file_path, "r", encoding="utf-8") as f:
                return f.read()
    except Exception as e:
        logging.error(f"Error reading file {file_path}: {e}")
        return ""

def process_file(file_path):
    filename = os.path.basename(file_path)
    file_type = "pdf" if file_path.endswith(".pdf") else "html"
    logging.info(f"Processing {filename} ({file_type})...")

    # 1. Update ChromaDB (Vector)
    try:
        # Use existing collection if possible
        coll = get_collection()
        import chromadb
        # LlamaIndex needs the client or the collection
        # We can pass the collection directly to ChromaVectorStore
        vector_store = ChromaVectorStore(chroma_collection=coll)
        storage_context = StorageContext.from_defaults(vector_store=vector_store)

        
        # Load single file
        reader = SimpleDirectoryReader(input_files=[file_path])
        documents = reader.load_data()
        for doc in documents:
            doc.metadata["source_type"] = file_type
            doc.metadata["file_name"] = filename

        # We delete existing entries for this file first to avoid duplicates on update
        get_collection().delete(where={"file_name": filename})


        VectorStoreIndex.from_documents(
            documents,
            storage_context=storage_context,
            embed_model=embed_model
        )
        logging.info(f"Vector Index updated for {filename}")
    except Exception as e:
        logging.error(f"ChromaDB error for {filename}: {e}")

    # 2. Update Neo4j (Graph)
    try:
        text = read_file_text(file_path)
        with neo4j_driver.session() as session:
            session.run(
                """
                MERGE (d:Document {title: $title})
                SET d.content = $content, d.url = $url, d.type = $type, d.last_updated = timestamp()
                """,
                title=filename,
                content=text[:5000],
                url=f"local://{filename}",
                type=file_type
            )
        logging.info(f"Neo4j updated for {filename}")
    except Exception as e:
        logging.error(f"Neo4j error for {filename}: {e}")

def remove_file_data(file_path):
    filename = os.path.basename(file_path)
    logging.info(f"Removing {filename} from storage...")

    # 1. Remove from ChromaDB
    try:
        get_collection().delete(where={"file_name": filename})
        logging.info(f"ChromaDB entries for {filename} deleted.")

    except Exception as e:
        logging.error(f"Error deleting {filename} from ChromaDB: {e}")

    # 2. Remove from Neo4j
    try:
        with neo4j_driver.session() as session:
            session.run("MATCH (d:Document {title: $title}) DETACH DELETE d", title=filename)
        logging.info(f"Neo4j node for {filename} deleted.")
    except Exception as e:
        logging.error(f"Error deleting {filename} from Neo4j: {e}")

# ---------------- WATCHDOG HANDLER ---------------- #

class SyncHandler(FileSystemEventHandler):
    def on_created(self, event):
        if not event.is_directory and (event.src_path.endswith(".pdf") or event.src_path.endswith(".txt")):
            time.sleep(1) # Wait for file write
            process_file(event.src_path)

    def on_modified(self, event):
        if not event.is_directory and (event.src_path.endswith(".pdf") or event.src_path.endswith(".txt")):
            time.sleep(1)
            process_file(event.src_path)

    def on_deleted(self, event):
        if not event.is_directory and (event.src_path.endswith(".pdf") or event.src_path.endswith(".txt")):
            remove_file_data(event.src_path)

    def on_moved(self, event):
        if not event.is_directory:
            if event.src_path.endswith(".pdf") or event.src_path.endswith(".txt"):
                remove_file_data(event.src_path)
            if event.dest_path.endswith(".pdf") or event.dest_path.endswith(".txt"):
                time.sleep(1)
                process_file(event.dest_path)

# ---------------- MAIN ---------------- #

def start_observer():
    for d in [PDF_DIR, HTML_DIR]:
        if not os.path.exists(d):
            os.makedirs(d)
            logging.info(f"Created monitor directory: {d}")

    event_handler = SyncHandler()
    observer = Observer()
    observer.schedule(event_handler, PDF_DIR, recursive=False)
    observer.schedule(event_handler, HTML_DIR, recursive=False)
    
    logging.info(f"Watchdog started monitoring:")
    logging.info(f"  - {PDF_DIR}")
    logging.info(f"  - {HTML_DIR}")
    
    observer.start()
    return observer

if __name__ == "__main__":
    obs = start_observer()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        obs.stop()
    obs.join()
