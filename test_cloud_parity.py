# test_cloud_parity.py -- Phase 23
# Pins cloud/service.py to chat.chat_with_specialist for one question (no web, no history).
# Uses the real schema.sql through the fresh_db fixture, so it never touches the real library.
from types import SimpleNamespace

import numpy as np

import chat
from cloud.retrieval import Retriever
from cloud.service import NO_MATCH, answer, build_messages
from config import RELEVANCE_THRESHOLD
from embeddings import serialize_embedding

SPECIALIST = {'display_name': 'Parity Mentor', 'persona_style': 'Plain.'}
DIM = 16


class FixedEmbed:
    def __init__(self, vec):
        self._vec = np.asarray(vec, dtype=np.float32)

    def encode(self, query):
        return self._vec


class _NoBackend:
    def generate(self, system, messages):
        raise AssertionError('the model must not be called')


def _seed(conn, vectors):
    conn.execute("INSERT INTO specialists (slug, display_name, scope_description, persona_style) "
                 "VALUES ('parity', 'Parity Mentor', 'test', 'Plain.')")
    conn.execute("INSERT INTO source_documents (file_path, file_hash, title, file_type) "
                 "VALUES ('p', 'h', 'Test Book', 'txt')")
    for i, vec in enumerate(vectors):
        conn.execute('INSERT INTO document_chunks (document_id, chunk_index, chunk_text, embedding) '
                     'VALUES (1, ?, ?, ?)', (i, f'chunk {i}', serialize_embedding(vec)))
        conn.execute('INSERT INTO specialist_chunks (specialist_id, chunk_id) VALUES (1, ?)', (i + 1,))
    conn.commit()
    return [{'text': f'chunk {i}', 'source_title': 'Test Book'} for i in range(len(vectors))]


def _capture_chat(monkeypatch):
    seen = []

    def fake_chat(client, **kwargs):
        seen.append(kwargs['messages'])
        return SimpleNamespace(message=SimpleNamespace(content='ok'))

    monkeypatch.setattr(chat, 'chat_with_retry', fake_chat)
    return seen


def _unit_query():
    q = np.zeros(DIM, dtype=np.float32)
    q[0] = 1.0
    return q


def test_prompt_and_messages_match_chat_py(fresh_db, monkeypatch):
    query = _unit_query()
    vectors = np.random.default_rng(0).standard_normal((30, DIM)).astype(np.float32)
    vectors[0] = query
    chunks = _seed(fresh_db, vectors)
    embed = FixedEmbed(query)
    seen = _capture_chat(monkeypatch)
    chat.chat_with_specialist(fresh_db, embed, 'parity', 'What is virtue?')
    results = Retriever(vectors, chunks, embed).search('What is virtue?', 5)
    system, messages = build_messages(SPECIALIST, results, 'What is virtue?')
    assert seen == [[{'role': 'system', 'content': system}] + messages]


def test_below_the_floor_matches_chat_py_and_skips_the_model(fresh_db, monkeypatch):
    query = _unit_query()
    vectors = np.random.default_rng(1).standard_normal((20, DIM)).astype(np.float32)
    vectors[:, 0] = 0.0
    chunks = _seed(fresh_db, vectors)
    embed = FixedEmbed(query)
    seen = _capture_chat(monkeypatch)
    expected = chat.chat_with_specialist(fresh_db, embed, 'parity', 'remember this number: 12')
    out = answer('remember this number: 12', SPECIALIST, Retriever(vectors, chunks, embed),
                 _NoBackend(), RELEVANCE_THRESHOLD)
    assert seen == [] and out['model_called'] is False
    assert expected == out['answer'] == NO_MATCH
