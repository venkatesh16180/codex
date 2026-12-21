import hashlib, json, pathlib, sqlite3, sys
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from embeddings import deserialize_embedding

DB = ROOT / 'eval' / 'data' / 'eval.db'
SLUG = 'eval_philosopher'
OUT = ROOT / 'cloud' / 'artifact'

conn = sqlite3.connect(f'file:{DB.as_posix()}?mode=ro', uri=True)
conn.row_factory = sqlite3.Row
sp = conn.execute('SELECT * FROM specialists WHERE slug=?', (SLUG,)).fetchone()
if sp is None:
    sys.exit('no such specialist: ' + SLUG)
rows = conn.execute(
    """SELECT dc.chunk_text, dc.embedding, sd.title AS source_title
       FROM specialist_chunks sc
       JOIN document_chunks dc ON dc.chunk_id = sc.chunk_id
       JOIN source_documents sd ON sd.document_id = dc.document_id
       WHERE sc.specialist_id = ?
       ORDER BY dc.chunk_id""",
    (sp['specialist_id'],)
).fetchall()
vectors = np.stack([deserialize_embedding(r['embedding']) for r in rows])
assert vectors.dtype == np.float32 and vectors.ndim == 2 and len(rows) == vectors.shape[0]
OUT.mkdir(parents=True, exist_ok=True)
np.save(OUT / 'vectors.npy', vectors)
chunks = [{'text': r['chunk_text'], 'source_title': r['source_title']} for r in rows]
(OUT / 'chunks.json').write_bytes(json.dumps(chunks, ensure_ascii=False).encode('utf-8'))
meta = {'slug': SLUG, 'display_name': sp['display_name'], 'persona_style': sp['persona_style']}
(OUT / 'specialist.json').write_bytes(json.dumps(meta, ensure_ascii=False, indent=2).encode('utf-8'))
print('chunks', len(rows), 'dim', vectors.shape[1], 'vector bytes', vectors.nbytes)
for f in ('vectors.npy', 'chunks.json', 'specialist.json'):
    b = (OUT / f).read_bytes()
    print(f, len(b), hashlib.sha256(b).hexdigest()[:16])
