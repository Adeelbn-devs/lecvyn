"""Step 4: Store on-topic chunks + vectors in FAISS and search them (used by the doubt solver)."""
from collections.abc import Callable

import numpy as np


class ChunkStore:
    def __init__(self, chunks: list[dict]):
        import faiss

        self.chunks = chunks
        self.index = None
        if chunks:
            vecs = np.stack([c["vec"] for c in chunks]).astype("float32")
            self.index = faiss.IndexFlatIP(vecs.shape[1])  # inner product == cosine (vectors normalised)
            self.index.add(vecs)

    @classmethod
    def from_documents(
        cls,
        documents: list[dict],
        embed_fn: Callable[[list[str]], np.ndarray],
        words_per_chunk: int = 120,
    ) -> "ChunkStore":
        if words_per_chunk < 1:
            raise ValueError("words_per_chunk must be positive")

        chunks = []
        for document in documents:
            words = document["content"].split()
            for chunk_index, start in enumerate(range(0, len(words), words_per_chunk)):
                text = " ".join(words[start:start + words_per_chunk])
                chunks.append(
                    {
                        "text": text,
                        "document_id": document["id"],
                        "subject": document["subject"],
                        "category": document["category"],
                        "filename": document.get("filename") or document["title"],
                        "title": document["title"],
                        "chunk_index": chunk_index,
                    }
                )

        if not chunks:
            return cls([])

        vectors = embed_fn([chunk["text"] for chunk in chunks])
        return cls(
            [{**chunk, "vec": vector} for chunk, vector in zip(chunks, vectors)]
        )

    def search(self, query_vec: np.ndarray, k: int = 3):
        if self.index is None:
            return []
        k = min(k, len(self.chunks))
        scores, ids = self.index.search(query_vec.reshape(1, -1).astype("float32"), k)
        return [(self.chunks[i], float(s)) for i, s in zip(ids[0], scores[0]) if i >= 0]
