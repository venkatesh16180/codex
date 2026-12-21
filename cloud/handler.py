# cloud/handler.py
import base64
import json
import logging
import os
import pathlib
from dataclasses import dataclass

from cloud.service import BadQuestion, answer
from config import RELEVANCE_THRESHOLD

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

ARTIFACT_DIR = pathlib.Path(os.environ.get('CODEX_ARTIFACT_DIR', pathlib.Path(__file__).parent / 'artifact'))
TOP_K = 5
_state = None


@dataclass
class State:
    specialist: dict
    retriever: object
    backend: object
    threshold: float = RELEVANCE_THRESHOLD
    top_k: int = TOP_K


def _reply(status: int, payload: dict) -> dict:
    return {'statusCode': status, 'headers': {'content-type': 'application/json'},
            'body': json.dumps(payload, ensure_ascii=False)}


def _question_from(event: dict) -> str | None:
    body = event.get('body') or ''
    if event.get('isBase64Encoded'):
        body = base64.b64decode(body).decode('utf-8')
    data = json.loads(body)
    value = data.get('question') if isinstance(data, dict) else None
    return value if isinstance(value, str) else None


def handle(event: dict, state: State) -> dict:
    method = event.get('requestContext', {}).get('http', {}).get('method')
    if method != 'POST':
        return _reply(405, {'error': 'use POST'})
    try:
        question = _question_from(event)
    except ValueError:
        return _reply(400, {'error': 'body must be JSON like {"question": "..."}'})
    try:
        result = answer(question, state.specialist, state.retriever, state.backend,
                        state.threshold, state.top_k)
    except BadQuestion as exc:
        return _reply(400, {'error': str(exc)})
    except Exception:
        logger.exception('generation failed')
        return _reply(502, {'error': 'generation failed'})
    logger.info('answered top_score=%s model_called=%s question_chars=%d',
                result['top_score'], result['model_called'], len(question))
    return _reply(200, result)


def _get_state() -> State:
    global _state
    if _state is None:
        from sentence_transformers import SentenceTransformer
        from cloud.backends import get_backend
        from cloud.retrieval import Retriever
        specialist = json.loads((ARTIFACT_DIR / 'specialist.json').read_text(encoding='utf-8'))
        retriever = Retriever.from_artifact(ARTIFACT_DIR, SentenceTransformer('all-MiniLM-L6-v2'))
        _state = State(specialist, retriever, get_backend())
    return _state


def lambda_handler(event, context):
    return handle(event, _get_state())
