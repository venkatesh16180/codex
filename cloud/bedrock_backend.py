# cloud/bedrock_backend.py
import os


class BedrockBackend:
    """Amazon Bedrock Converse API. The model ID has no default on purpose: it is chosen
    in the console after the account exists, and set as CODEX_BEDROCK_MODEL_ID."""

    def __init__(self, client=None, model_id: str | None = None, max_tokens: int = 512):
        self._model_id = model_id or os.environ.get('CODEX_BEDROCK_MODEL_ID')
        if not self._model_id:
            raise ValueError('set CODEX_BEDROCK_MODEL_ID (or pass model_id)')
        if client is None:
            import boto3  # imported here so laptops and CI never need it
            client = boto3.client('bedrock-runtime')
        self._client = client
        self._max_tokens = max_tokens

    def generate(self, system: str, messages: list) -> str:
        response = self._client.converse(
            modelId=self._model_id,
            system=[{'text': system}],
            messages=[{'role': m['role'], 'content': [{'text': m['content']}]} for m in messages],
            inferenceConfig={'maxTokens': self._max_tokens},
        )
        blocks = response['output']['message']['content']
        if not blocks or 'text' not in blocks[0]:
            raise RuntimeError('Bedrock returned no text block')
        return blocks[0]['text']
