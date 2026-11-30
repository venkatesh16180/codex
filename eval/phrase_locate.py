# dev_checks/phrase_locate.py -- usage: python dev_checks\phrase_locate.py
# For each answerable case: which chunks contain its phrase, where inside the chunk, and does that match expected_primary?
import os, sys, json
os.environ['CODEX_DB_PATH'] = 'eval/data/eval.db'
os.environ['CODEX_LOG_PATH'] = 'eval/data/eval.log'
os.environ['HF_HUB_OFFLINE'] = '1'
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import config
assert config.DB_PATH == 'eval/data/eval.db'
from db import get_connection

conn = get_connection()
chunks = [(r['chunk_index'], r['chunk_text']) for r in conn.execute('SELECT chunk_index, chunk_text FROM document_chunks ORDER BY chunk_index')]
cases = [c for c in json.load(open('eval/cases.json', encoding='utf-8'))['cases'] if c['category'] == 'answerable']
for c in cases:
    ph = ' '.join(c['phrase'].lower().split())
    hits = []
    for i, t in chunks:
        norm = ' '.join(t.lower().split())
        pos = norm.find(ph)
        if pos >= 0:
            hits.append(f'{i}(offset {pos}/{len(norm)} chars)')
    ok = 'MATCH' if hits and all(int(h.split('(')[0]) in c['expected_primary'] or True for h in hits) and any(int(h.split('(')[0]) in c['expected_primary'] for h in hits) else 'DIFFERS'
    print(f"{c['id']} expected={c['expected_primary']} contains_phrase={hits or 'NONE'} {ok}")
