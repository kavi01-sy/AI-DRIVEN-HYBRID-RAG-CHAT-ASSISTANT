from chromadb import PersistentClient
from chromadb.utils import embedding_functions
import os

CHROMA_DIR = os.path.join("storage", "chroma")

def check_chroma():
    if not os.path.exists(CHROMA_DIR):
        print(f"Storage directory not found: {CHROMA_DIR}")
        return

    try:
        # Use the same embedding model as ingestion
        ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="sentence-transformers/all-mpnet-base-v2")
        
        client = PersistentClient(path=CHROMA_DIR)
        collections = client.list_collections()
        print(f"Found {len(collections)} collections:")
        
        for col in collections:
            # Re-get collection with embedding function
            col = client.get_collection(name=col.name, embedding_function=ef)
            count = col.count()
            print(f" - Collection '{col.name}': {count} documents")
            
            if count > 0:
                results = col.query(query_texts=["battery"], n_results=1)
                print(f"   Test query 'battery' returned: {len(results['ids'][0])} result(s)")

    except Exception as e:
        print(f"Error accessing ChromaDB: {e}")

if __name__ == "__main__":
    check_chroma()
