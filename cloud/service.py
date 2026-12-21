# cloud/service.py
"""Single-turn answer path for the cloud API. Mirrors chat.chat_with_specialist for one
question with web search off and no history (Phase 23 v1); parity is pinned by tests."""
from persona import build_persona_prompt

MAX_QUESTION_CHARS = 1000

NO_MATCH = ("Nothing in this specialist's approved material matches that question "
            "closely enough to answer from it. Web search is off. Try rephrasing it.")


class BadQuestion(ValueError):
    pass


def build_messages(specialist: dict, chunks: list, question: str) -> tuple:
    context = '\n\n---\n\n'.join(f"[Source: {c['source_title']}]\n{c['text']}" for c in chunks)
    system = build_persona_prompt(specialist, web_enabled=False)
    user = f'LOCAL LIBRARY CONTEXT:\n{context}\n\nQuestion: {question}'
    return system, [{'role': 'user', 'content': user}]


def answer(question: str, specialist: dict, retriever, backend, threshold: float, top_k: int = 5) -> dict:
    question = (question or '').strip()
    if not question:
        raise BadQuestion('question is empty')
    if len(question) > MAX_QUESTION_CHARS:
        raise BadQuestion(f'question is longer than {MAX_QUESTION_CHARS} characters')
    chunks = retriever.search(question, top_k)
    best = chunks[0]['score'] if chunks else None
    if not chunks or best < threshold:
        return {'answer': NO_MATCH, 'sources': [], 'top_score': best, 'model_called': False}
    system, messages = build_messages(specialist, chunks, question)
    text = backend.generate(system, messages)
    return {'answer': text, 'sources': sorted({c['source_title'] for c in chunks}),
            'top_score': best, 'model_called': True}
