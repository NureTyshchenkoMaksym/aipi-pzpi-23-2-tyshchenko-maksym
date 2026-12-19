"""Chroma collection with an explicit embedding model/dimension contract."""

import json

import chromadb


class EmbedderMismatch(ValueError):
    pass


class KnowledgeStore:
    def __init__(self, path, collection, embedder, *, chunk_chars=1000, client=None):
        self.embedder = embedder
        self.client = client if client is not None else chromadb.PersistentClient(path=str(path))
        expected = {
            "embedding_model": embedder.model,
            "embedding_dim": embedder.dim,
            "chunk_chars": chunk_chars,
            "distance_metric": "cosine",
            "index_schema": "chunk-v1",
        }
        self.collection = self.client.get_or_create_collection(
            name=collection,
            metadata=expected,
            configuration={"hnsw": {"space": "cosine"}},
            embedding_function=None,
        )
        actual = self.collection.metadata or {}
        if any(actual.get(k) != v for k, v in expected.items()):
            raise EmbedderMismatch(
                f"collection metadata mismatch: expected {expected}, got {actual}"
            )

    def inventory(self):
        raw = self.collection.get(include=["metadatas"])
        rows = {}
        for id_, meta in zip(raw["ids"], raw["metadatas"] or [], strict=True):
            rows.setdefault(meta["path"], []).append((id_, meta["note_hash"]))
        return rows

    def replace(self, chunks):
        if not chunks:
            return 0
        vectors = self.embedder.documents([c.embedding_text for c in chunks])
        if len(vectors) != len(chunks):
            raise ValueError("vector count mismatch")
        self.collection.upsert(
            ids=[c.id for c in chunks],
            documents=[c.text for c in chunks],
            embeddings=vectors,
            metadatas=[
                {
                    "path": c.path,
                    "heading": c.heading,
                    "tags": json.dumps(c.tags),
                    "note_hash": c.note_hash,
                    "chunk_index": c.index,
                    **{f"tag:{t}": True for t in c.tags},
                }
                for c in chunks
            ],
        )
        return len(chunks)

    def raw_search(self, query, top_k=4, tag=None):
        if not query.strip() or top_k < 1 or self.collection.count() == 0:
            return []
        where = {f"tag:{tag.lstrip('#')}": True} if tag else None
        result = self.collection.query(
            query_embeddings=[self.embedder.query(query)],
            n_results=min(top_k, self.collection.count()),
            where=where,
            include=["documents", "metadatas", "distances"],
        )
        return [
            {
                "id": id_,
                "text": doc,
                "path": meta["path"],
                "heading": meta["heading"],
                "distance": float(distance),
            }
            for id_, doc, meta, distance in zip(
                result["ids"][0],
                result["documents"][0],
                result["metadatas"][0],
                result["distances"][0],
                strict=True,
            )
        ]
