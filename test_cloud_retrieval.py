# test_cloud_retrieval.py -- Phase 23
# CI-safe: no real database, no embedding model. The ranking is checked against
# search.search_specialist on identical synthetic data, and the committed artifact
# is checked for shape and pinned bytes. Update the pinned values when
# cloud/build_corpus.py is deliberately rerun on a changed corpus.
import hashlib
import json
import pathlib
import sqlite3

import numpy as np
import pytest

from cloud.retrieval import Retriever
from embeddings import serialize_embedding
from search import search_specialist

ART = pathlib.Path(__file__).parent / 'cloud' / 'artifact'


class FakeEmbed:
    def __init__(self, dim):
        self._v = np.random.default_rng(1).standard_normal(dim).astype(np.float32)

    def encode(self, query):
        return self._v


def _sha16(name):
    return hashlib.sha256((ART / name).read_bytes()).hexdigest()[:16]


def _db_with_chunks(vectors, texts):
    c = sqlite3.connect(':memory:')
    c.row_factory = sqlite3.Row
    c.execute('CREATE TABLE source_documents (document_id INTEGER PRIMARY KEY, title TEXT)')
    c.execute('CREATE TABLE document_chunks (chunk_id INTEGER PRIMARY KEY, document_id INTEGER, '
              'chunk_text TEXT, embedding BLOB)')
    c.execute('CREATE TABLE specialist_chunks (specialist_id INTEGER, chunk_id INTEGER)')
    c.execute("INSERT INTO source_documents VALUES (1, 'Test Book')")
    for i, (vec, text) in enumerate(zip(vectors, texts), start=1):
        c.execute('INSERT INTO document_chunks VALUES (?, 1, ?, ?)', (i, text, serialize_embedding(vec)))
        c.execute('INSERT INTO specialist_chunks VALUES (1, ?)', (i,))
    return c


def test_matches_search_specialist_on_the_same_data():
    vectors = np.random.default_rng(0).standard_normal((40, 16)).astype(np.float32)
    texts = [f'chunk {i}' for i in range(40)]
    embed = FakeEmbed(16)
    expected = search_specialist(_db_with_chunks(vectors, texts), embed, 1, 'q', 5)
    chunks = [{'text': t, 'source_title': 'Test Book'} for t in texts]
    actual = Retriever(vectors, chunks, embed).search('q', 5)
    assert [r['text'] for r in actual] == [r['text'] for r in expected]
    assert [r['score'] for r in actual] == pytest.approx([r['score'] for r in expected])
    assert all(r['source_title'] == 'Test Book' for r in actual)


def test_committed_artifact_shape_and_search():
    vectors = np.load(ART / 'vectors.npy')
    chunks = json.loads((ART / 'chunks.json').read_text(encoding='utf-8'))
    assert vectors.dtype == np.float32 and vectors.shape == (481, 384)
    assert len(chunks) == 481
    assert all(c['text'].strip() and c['source_title'] for c in chunks)
    results = Retriever(vectors, chunks, FakeEmbed(384)).search('q', 3)
    scores = [r['score'] for r in results]
    assert len(results) == 3 and scores == sorted(scores, reverse=True)


def test_committed_artifact_bytes_are_pinned():
    assert (ART / 'vectors.npy').stat().st_size == 738944
    assert _sha16('vectors.npy') == 'b9d1217f57010511'
    assert _sha16('chunks.json') == 'c4600fbf7c374caa'
    assert _sha16('specialist.json') == '3ff12c9de76e5f4d'


def test_empty_retriever_returns_empty_list():
    assert Retriever(np.zeros((0, 384), dtype=np.float32), [], FakeEmbed(384)).search('q') == []


def test_row_count_mismatch_is_rejected():
    chunks = [{'text': 'a', 'source_title': 't'}]
    with pytest.raises(ValueError):
        Retriever(np.zeros((2, 4), dtype=np.float32), chunks, FakeEmbed(4))
