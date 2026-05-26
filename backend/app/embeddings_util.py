from sentence_transformers import SentenceTransformer
import logging

_model = None

def get_embedding_model():
    """
    Singleton to load the embedding model once and share it.
    """
    global _model
    if _model is None:
        logging.info("Loading SentenceTransformer model (shared)...")
        _model = SentenceTransformer("sentence-transformers/all-mpnet-base-v2")
    return _model
