# cloud/retrieval.py
import json
import pathlib

import numpy as np

from embeddings import cosine_similarity


class Retriever:
    """In-memory NumPy retrieval over the committed corpus artifact.

    Same ranking as search.search_specialist: cosine similarity, descending, top_k.
    embed_model is injected (anything with .encode(str) -> vector) so tests need no model."""

    def __init__(self, vectors: np.ndarray, chunks: list, embed_model):
        if len(chunks) != vectors.shape[0]:
            raise ValueError('chunks and vectors disagree on row count')
        self._vectors = vectors
        self._chunks = chunks
        self._embed_model = embed_model

    @classmethod
    def from_artifact(cls, directory, embed_model):
        directory = pathlib.Path(directory)
        vectors = np.load(directory / 'vectors.npy')
        chunks = json.loads((directory / 'chunks.json').read_text(encoding='utf-8'))
        return cls(vectors, chunks, embed_model)

    def search(self, query: str, top_k: int = 5) -> list:
        if not self._chunks:
            return []
        scores = cosine_similarity(self._embed_model.encode(query), self._vectors)
        top = np.argsort(scores)[::-1][:top_k]
        return [{'text': self._chunks[i]['text'], 'score': float(scores[i]),
                 'source_title': self._chunks[i]['source_title']} for i in top]
