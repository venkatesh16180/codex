# dev_checks/token_check.py -- usage: python dev_checks\token_check.py
# Do the eval chunks fit MiniLM's word-piece limit, and does each phrase fall inside what actually gets embedded?
import os, sys, json, statistics
os.environ['CODEX_DB_PATH'] = 'eval/data/eval.db'
os.environ['CODEX_LOG_PATH'] = 'eval/data/eval.log'
os.environ['HF_HUB_OFFLINE'] = '1'
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import config
assert config.DB_PATH == 'eval/data/eval.db'
from sentence_transformers import SentenceTransformer
from db import get_connection

m = SentenceTransformer('all-MiniLM-L6-v2')
tok, limit = m.tokenizer, m.max_seq_length
conn = get_connection()
chunks = {r['chunk_index']: ' '.join(r['chunk_text'].split()) for r in conn.execute('SELECT chunk_index, chunk_text FROM document_chunks')}
n_tok = {i: len(tok(t, add_special_tokens=True)['input_ids']) for i, t in chunks.items()}
vals = sorted(n_tok.values())
over = sum(1 for v in vals if v > limit)
print(f'max_seq_length={limit} chunks={len(vals)} over_limit={over} median={statistics.median(vals)} p90={vals[int(0.9*len(vals))]} max={vals[-1]}')
cases = [c for c in json.load(open('eval/cases.json', encoding='utf-8'))['cases'] if c['category'] == 'answerable']
for c in cases:
    ph = ' '.join(c['phrase'].lower().split())
    parts = []
    for i in c['expected_primary']:
        t = chunks[i]; pos = t.lower().find(ph)
        if pos < 0: parts.append(f'{i}: phrase not found'); continue
        start = 1 + len(tok(t[:pos], add_special_tokens=False)['input_ids'])
        end = start + len(tok(c['phrase'], add_special_tokens=False)['input_ids'])
        parts.append(f"{i}: tokens={n_tok[i]} phrase_tokens={start}-{end} {'CUT' if end > limit else 'in'}")
    print(f"{c['id']} " + ' | '.join(parts))
