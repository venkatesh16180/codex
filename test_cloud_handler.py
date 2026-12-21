# test_cloud_handler.py -- Phase 23
import base64
import json

from cloud.handler import State, handle

SPECIALIST = {'display_name': 'Test Mentor', 'persona_style': 'Plain.'}


class FakeRetriever:
    def __init__(self, score):
        self._score = score

    def search(self, query, top_k=5):
        return [{'text': 'a', 'score': self._score, 'source_title': 'Book'}]


class FakeBackend:
    def __init__(self, fail=False):
        self.calls = 0
        self._fail = fail

    def generate(self, system, messages):
        self.calls += 1
        if self._fail:
            raise RuntimeError('boom')
        return 'the answer'


def _event(body, method='POST', b64=False):
    if b64:
        body = base64.b64encode(body.encode('utf-8')).decode('ascii')
    return {'requestContext': {'http': {'method': method}}, 'body': body, 'isBase64Encoded': b64}


def _state(score=0.9, fail=False):
    return State(SPECIALIST, FakeRetriever(score), FakeBackend(fail), threshold=0.3)


def test_post_question_returns_200_json_with_answer_and_sources():
    resp = handle(_event(json.dumps({'question': 'What is virtue?'})), _state())
    assert resp['statusCode'] == 200
    assert resp['headers']['content-type'] == 'application/json'
    assert json.loads(resp['body']) == {'answer': 'the answer', 'sources': ['Book'], 'top_score': 0.9, 'model_called': True}


def test_base64_body_is_decoded():
    resp = handle(_event(json.dumps({'question': 'Hi?'}), b64=True), _state())
    assert resp['statusCode'] == 200


def test_non_post_is_405_and_never_calls_the_model():
    state = _state()
    assert handle(_event('{}', method='GET'), state)['statusCode'] == 405
    assert state.backend.calls == 0


def test_bad_bodies_are_400_and_never_call_the_model():
    for body in ['', 'not json', '[]', '{}', '{"question": 5}', json.dumps({'question': '  '})]:
        state = _state()
        assert handle(_event(body), state)['statusCode'] == 400, body
        assert state.backend.calls == 0


def test_backend_failure_is_a_generic_502():
    resp = handle(_event(json.dumps({'question': 'Q?'})), _state(fail=True))
    assert resp['statusCode'] == 502
    assert json.loads(resp['body']) == {'error': 'generation failed'}
    assert 'boom' not in resp['body']


def test_below_the_floor_is_200_without_the_model():
    state = _state(score=0.1)
    resp = handle(_event(json.dumps({'question': 'Q?'})), state)
    assert resp['statusCode'] == 200 and json.loads(resp['body'])['model_called'] is False
    assert state.backend.calls == 0
