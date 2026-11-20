# eval/retrieval_eval.py -- usage: python eval\retrieval_eval.py 0.3
import os, sys, json, subprocess
thr = sys.argv[1]
os.environ['CODEX_RELEVANCE_THRESHOLD'] = thr
os.environ['CODEX_DB_PATH'] = 'eval/data/eval.db'
os.environ['CODEX_LOG_PATH'] = 'eval/data/eval.log'
os.environ['HF_HUB_OFFLINE'] = '1'
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import config
assert config.DB_PATH == 'eval/data/eval.db' and config.RELEVANCE_THRESHOLD == float(thr)
import chat
assert chat.RELEVANCE_THRESHOLD == float(thr)
from sentence_transformers import SentenceTransformer
from db import get_connection
from search import search_specialist

conn = get_connection()
embed = SentenceTransformer('all-MiniLM-L6-v2')
idx = {r['chunk_text']: r['chunk_index'] for r in conn.execute('SELECT chunk_index, chunk_text FROM document_chunks')}
assert len(idx) == conn.execute('SELECT COUNT(*) FROM document_chunks').fetchone()[0], 'duplicate chunk text'
SID = conn.execute("SELECT specialist_id FROM specialists WHERE slug='eval_philosopher'").fetchone()['specialist_id']
cases = json.load(open('eval/cases.json', encoding='utf-8'))['cases']
commit = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True).stdout.strip()

rows = []
for c in cases:
    raw = search_specialist(conn, embed, SID, c['question'], 5)
    floored, best = chat._retrieve_local(conn, embed, SID, c['question'], 5)
    raw3 = [idx[r['text']] for r in raw[:3]]
    fl3 = [idx[r['text']] for r in floored[:3]]
    row = {'id': c['id'], 'category': c['category'], 'threshold': float(thr), 'best_score': round(best, 4),
           'passed_floor': bool(floored), 'top3_unfloored': raw3, 'top3_after_floor': fl3,
           'commit': commit, 'embed_model': 'all-MiniLM-L6-v2', 'top_k': 5}
    if c['category'] == 'answerable':
        p, s = set(c['expected_primary']), set(c['expected_secondary'])
        row['primary_in_top3_unfloored'] = bool(p & set(raw3))
        row['primary_in_top3_after_floor'] = bool(p & set(fl3))
        row['secondary_in_top3_unfloored'] = bool(s & set(raw3))
    rows.append(row)

with open(f'eval/retrieval_{thr}.jsonl', 'w', encoding='utf-8') as f:
    for r in rows:
        f.write(json.dumps(r) + '\n')

A = [r for r in rows if r['category'] == 'answerable']
N = [r for r in rows if r['id'].startswith('N')]
T = [r for r in rows if r['category'] == 'trap']
print(f'threshold={thr} commit={commit}')
print('answerable primary in top3 unfloored:', sum(r['primary_in_top3_unfloored'] for r in A), '/', len(A))
print('answerable primary in top3 after floor:', sum(r['primary_in_top3_after_floor'] for r in A), '/', len(A))
print('answerable blocked by floor:', sum(not r['passed_floor'] for r in A), '/', len(A), [r['id'] for r in A if not r['passed_floor']])
print('N1-N4 wrongly given context:', sum(r['passed_floor'] for r in N), '/', len(N), [r['id'] for r in N if r['passed_floor']])
print('traps given context:', sum(r['passed_floor'] for r in T), '/', len(T))