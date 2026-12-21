# cloud/backends.py
"""Generation backends: generate(system, messages) -> str.

Each backend module is imported only when selected, so the Lambda image never needs
`ollama` and a laptop never needs `boto3`."""
import os

DEFAULT_BACKEND = 'ollama'


def get_backend(name: str | None = None, **kwargs):
    name = (name or os.environ.get('CODEX_GEN_BACKEND', DEFAULT_BACKEND)).strip().lower()
    if name == 'ollama':
        from cloud.ollama_backend import OllamaBackend
        return OllamaBackend(**kwargs)
    if name == 'bedrock':
        from cloud.bedrock_backend import BedrockBackend
        return BedrockBackend(**kwargs)
    raise ValueError(f'unknown generation backend {name!r}; expected ollama or bedrock')
