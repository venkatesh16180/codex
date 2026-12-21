# test_cloud_backends.py -- Phase 23
# Hermetic: a fake Bedrock client, a patched Ollama call, and a subprocess to prove
# that selecting one backend never imports the other's library.
import pathlib
import subprocess
import sys
from types import SimpleNamespace

import pytest

import cloud.ollama_backend as ollama_backend
from cloud.backends import get_backend
from cloud.bedrock_backend import BedrockBackend

ROOT = pathlib.Path(__file__).parent


class FakeBedrock:
    def __init__(self, response):
        self.calls = []
        self._response = response

    def converse(self, **kwargs):
        self.calls.append(kwargs)
        return self._response


def _reply(text):
    return {'output': {'message': {'role': 'assistant', 'content': [{'text': text}]}}}


def test_bedrock_translates_system_and_messages_and_returns_text():
    fake = FakeBedrock(_reply('hello'))
    backend = BedrockBackend(client=fake, model_id='test-model', max_tokens=77)
    out = backend.generate('SYS', [{'role': 'user', 'content': 'Q'}])
    assert out == 'hello'
    call = fake.calls[0]
    assert call['modelId'] == 'test-model'
    assert call['system'] == [{'text': 'SYS'}]
    assert call['messages'] == [{'role': 'user', 'content': [{'text': 'Q'}]}]
    assert call['inferenceConfig'] == {'maxTokens': 77}


def test_bedrock_requires_a_model_id(monkeypatch):
    monkeypatch.delenv('CODEX_BEDROCK_MODEL_ID', raising=False)
    with pytest.raises(ValueError):
        BedrockBackend(client=FakeBedrock(_reply('x')))


def test_bedrock_rejects_a_response_without_text():
    backend = BedrockBackend(client=FakeBedrock({'output': {'message': {'content': []}}}), model_id='m')
    with pytest.raises(RuntimeError):
        backend.generate('S', [{'role': 'user', 'content': 'Q'}])


def test_ollama_puts_system_first_and_returns_content(monkeypatch):
    seen = {}

    def fake_chat(client, **kwargs):
        seen.update(kwargs)
        return SimpleNamespace(message=SimpleNamespace(content='local answer'))

    monkeypatch.setattr(ollama_backend, 'chat_with_retry', fake_chat)
    backend = ollama_backend.OllamaBackend(client=object(), model='m')
    assert backend.generate('SYS', [{'role': 'user', 'content': 'Q'}]) == 'local answer'
    assert seen['model'] == 'm'
    assert seen['messages'][0] == {'role': 'system', 'content': 'SYS'}
    assert seen['messages'][1] == {'role': 'user', 'content': 'Q'}


def test_unknown_backend_is_rejected():
    with pytest.raises(ValueError):
        get_backend('nope')


def test_selecting_bedrock_never_imports_ollama():
    code = ("import sys; from cloud.backends import get_backend; "
            "get_backend('bedrock', client=object(), model_id='m'); "
            "assert 'ollama' not in sys.modules and 'boto3' not in sys.modules")
    subprocess.run([sys.executable, '-c', code], cwd=ROOT, check=True)
