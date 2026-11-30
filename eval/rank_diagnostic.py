# eval/rank_diagnostic.py -- usage: python eval\rank_diagnostic.py
# Where does the expected primary chunk rank among ALL chunks, for the question and for its own phrase?
import os, sys, json
os.environ['CODEX_DB_PATH'] = 'eval/data/eval.db'
os.environ['CODEX_LOG_PATH'] = 'eval/data/eval.log'
os.environ['HF_HUB_OFFLINE'] = '1'
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import config
assert config.DB_PATH == 'eval/data/eval.db'
from sentence_transformers import SentenceTransformer
from db import get_connection
from search import search_specialist

# Approximate regions from the 21.1 notes: body starts ~chunk 35, intro/appendix ~420-460, notes from 461.
def region(i):
    return 'F' if i < 35 else 'B' if i < 420 else 'I' if i < 461 else 'N'

conn = get_connection()
embed = SentenceTransformer('all-MiniLM-L6-v2')
idx = {r['chunk_text']: r['chunk_index'] for r in conn.execute('SELECT chunk_index, chunk_text FROM document_chunks')}
total = conn.execute('SELECT COUNT(*) FROM document_chunks').fetchone()[0]
assert len(idx) == total, 'duplicate chunk text'
SID = conn.execute("SELECT specialist_id FROM specialists WHERE slug='eval_philosopher'").fetchone()['specialist_id']
cases = [c for c in json.load(open('eval/cases.json', encoding='utf-8'))['cases'] if c['category'] == 'answerable']

def rank_of(query, targets):
    res = search_specialist(conn, embed, SID, query, total)
    assert len(res) == total, f'expected {total} ranked chunks, got {len(res)}'
    order = [idx[r['text']] for r in res]
    best = min(order.index(t) + 1 for t in targets)
    pos = order.index(min(targets, key=lambda t: order.index(t)))
    return best, res[pos]['score'], res[0]['score'], order[:5]

out, non_body = [], 0
for c in cases:
    t = c['expected_primary']
    qr, qs, top1, top5 = rank_of(c['question'], t)
    pr, ps, _, _ = rank_of(c['phrase'], t)
    non_body += sum(1 for i in top5 if region(i) != 'B')
    out.append({'id': c['id'], 'q_rank': qr, 'q_score': round(qs, 4), 'top1_score': round(top1, 4),
                'phrase_rank': pr, 'phrase_score': round(ps, 4), 'top5': top5, 'top5_regions': ''.join(region(i) for i in top5)})
    print(f"{c['id']} q_rank={qr:<4} q_score={qs:.3f} top1={top1:.3f} | phrase_rank={pr:<3} phrase_score={ps:.3f} | top5={' '.join(f'{i}{region(i)}' for i in top5)}")
print(f'top-5 slots outside the body across {len(cases)} questions: {non_body} of {5*len(cases)}  (F front, B body, I intro/appendix, N notes; regions approximate)')
open('eval/rank_diagnostic.jsonl', 'w', encoding='utf-8').write('\n'.join(json.dumps(o) for o in out) + '\n')
