import chromadb

from .config import Config
from .embedder import GeminiEmbedder
from .store import KnowledgeStore


def build_store(config: Config):
    model = GeminiEmbedder(config.embed_model, config.embed_dim)
    client = chromadb.HttpClient(host=config.host, port=config.port) if config.host else None
    return KnowledgeStore(
        config.chroma_path, config.collection, model, chunk_chars=config.chunk_chars, client=client
    )
