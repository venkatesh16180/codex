# test_cloud_service.py -- Phase 23
import pytest

from cloud.service import BadQuestion, NO_MATCH, answer
from persona import build_persona_prompt

SPECIALIST = {'display_name': 'Test Mentor', 'persona_style': 'Plain.'}


class FakeRetriever:
    def __init__(self, results):
        self._results = results

    def search(self, query, top_k=5):
        return self._results[:top_k]


class FakeBackend:
    def __init__(self):
        self.calls = []

    def generate(self, system, messages):
        self.calls.append((system, messages))
        return 'the answer'


def _chunk(text, score, title='Book'):
    return {'text': text, 'score': score, 'source_title': title}


def test_answers_through_the_backend_when_context_is_relevant():
    backend = FakeBackend()
    out = answer('What is virtue?', SPECIALIST, FakeRetriever([_chunk('a', 0.6), _chunk('b', 0.5)]), backend, 0.3)
    assert out == {'answer': 'the answer', 'sources': ['Book'], 'top_score': 0.6, 'model_called': True}
    system, messages = backend.calls[0]
    assert system == build_persona_prompt(SPECIALIST, web_enabled=False)
    assert messages == [{'role': 'user', 'content': 'LOCAL LIBRARY CONTEXT:\n[Source: Book]\na\n\n---\n\n[Source: Book]\nb\n\nQuestion: What is virtue?'}]


def test_below_the_floor_never_calls_the_model():
    backend = FakeBackend()
    out = answer('remember 12', SPECIALIST, FakeRetriever([_chunk('a', 0.29)]), backend, 0.3)
    assert out['answer'] == NO_MATCH and out['model_called'] is False and out['sources'] == []
    assert backend.calls == []


def test_no_chunks_never_calls_the_model():
    backend = FakeBackend()
    out = answer('anything', SPECIALIST, FakeRetriever([]), backend, 0.3)
    assert out['answer'] == NO_MATCH and out['top_score'] is None
    assert backend.calls == []


@pytest.mark.parametrize('bad', ['', '   ', None, 'x' * 1001])
def test_bad_questions_are_rejected_before_any_work(bad):
    backend = FakeBackend()
    with pytest.raises(BadQuestion):
        answer(bad, SPECIALIST, FakeRetriever([_chunk('a', 0.9)]), backend, 0.3)
    assert backend.calls == []
