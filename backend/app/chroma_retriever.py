import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer

import os

# -------------------------
# Config
# -------------------------
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CHROMA_PATH = os.getenv("CHROMA_PATH", os.path.join(ROOT_DIR, "storage", "chroma"))
COLLECTION_NAME = "eit2_documents"

# -------------------------
# Initialize (Lazy Loading)
# -------------------------
from .embeddings_util import get_embedding_model

_client = None
_collection = None

def get_collection():
    global _client, _collection
    if _collection is None:
        try:
            print(f"  DEBUG: [Chroma] Initializing client at {CHROMA_PATH}")
            _client = chromadb.PersistentClient(path=CHROMA_PATH)
            _collection = _client.get_collection(name=COLLECTION_NAME)
        except Exception as e:
            print(f"  ERROR: [Chroma] Failed to initialize: {e}")
            # Optional: Add a small retry if it's a transient lock
            import time
            time.sleep(1)
            _client = chromadb.PersistentClient(path=CHROMA_PATH)
            _collection = _client.get_collection(name=COLLECTION_NAME)
    return _collection


# Use shared singleton model
def get_model():
    return get_embedding_model()

# -------------------------
# Vector search
# -------------------------
def vector_search(query: str, top_k: int = 4):
    """
    Performs semantic search using ChromaDB.
    Returns list of { "text": str }
    """

    query_embedding = get_model().encode(query).tolist()

    print(f"  DEBUG: [Chroma] Performing semantic search for: '{query}'")
    results = get_collection().query(
        query_embeddings=[query_embedding],
        n_results=top_k * 3, # Fetch more candidates for re-ranking
        include=["documents", "metadatas", "distances"]
    )

    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]

    # Combine into a list of dicts for re-ranking
    combined_results = []
    for i, doc in enumerate(documents):
        meta = metadatas[i] if i < len(metadatas) else {}
        dist = distances[i] if i < len(distances) else 1.0
        filename = meta.get("file_name", "").lower()
        
        # Base score (inverse of distance, higher is better)
        score = 1.0 / (dist + 0.1) 
        
        # --- RE-RANKING LOGIC ---
        # 1. Boost Product Category Overview Documents (Slightly reduced to allow specific products to shine)
        if 'products_uv-measurement-products-and-software.txt' in filename:
            score *= 1.8
            print(f"  [BOOST] Product category overview: {filename}")
        
        # 2. Boost Product Overviews / Brochures
        if any(x in filename for x in ["product", "overview", "brochure", "intro", "sheet"]):
            score *= 1.5
            print(f"  DEBUG: Boosting result from '{filename}' (Score: {score:.2f})")
            
        # 2. Penalize Drivers / Manuals (unless query asks for them)
        keywords_technical = ["manual", "guide", "driver", "inf", "install"]
        query_lower = query.lower()
        
        if any(x in filename for x in keywords_technical):
            # Only penalize if user DIDN'T ask for technical stuff
            if not any(x in query_lower for x in ["manual", "guide", "driver", "install", "how to"]):
                score *= 0.5
                print(f"  DEBUG: Penalizing result from '{filename}' (Score: {score:.2f})")

        combined_results.append({
            "text": doc, 
            "metadata": meta,
            "score": score
        })

    # Sort by new score descending
    combined_results.sort(key=lambda x: x["score"], reverse=True)

    # Return top K
    return combined_results[:top_k]
