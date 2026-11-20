# eval/setup_eval_db.py -- builds a separate eval DB; never touches data/librarian.db
import os, sys
os.makedirs('eval/data', exist_ok=True)
os.environ['CODEX_DB_PATH'] = 'eval/data/eval.db'   # forced, not setdefault
os.environ['CODEX_LOG_PATH'] = 'eval/data/eval.log'  # logging_setup needs the dir to exist
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import DB_PATH
assert DB_PATH == 'eval/data/eval.db', f'refusing to run against {DB_PATH}'
from db import get_connection
from ingest import ingest_file

CORPUS = 'eval/corpus/meditations_casaubon.txt'
SLUG = 'eval_philosopher'

if not os.path.exists(CORPUS):
    sys.exit(f'Missing {CORPUS}')
if os.path.exists(DB_PATH):
    sys.exit(f'{DB_PATH} exists -- delete it first for a clean rebuild')

conn = get_connection()
conn.executescript(open('schema.sql', encoding='utf-8').read())
conn.execute(
    'INSERT INTO specialists (slug, display_name, scope_description, persona_style) VALUES (?, ?, ?, ?)',
    (SLUG, 'Philosopher Mentor',
     'Stoicism, Jungian psychology, Vivekananda and Vedantic philosophy, and other primary philosophical texts. NOT self-help or productivity books -- those belong elsewhere if you add a specialist for them.',
     'Speaks plainly, favors Socratic questions over pronouncements, cites the source text it is drawing from.'))
doc_id = ingest_file(CORPUS, conn)
sid = conn.execute('SELECT specialist_id FROM specialists WHERE slug=?', (SLUG,)).fetchone()['specialist_id']
conn.execute('INSERT INTO specialist_chunks (specialist_id, chunk_id) '
             'SELECT ?, chunk_id FROM document_chunks WHERE document_id=?', (sid, doc_id))
conn.execute("UPDATE source_documents SET triage_status='committed' WHERE document_id=?", (doc_id,))
conn.commit()
n = conn.execute('SELECT COUNT(*) c FROM specialist_chunks WHERE specialist_id=?', (sid,)).fetchone()['c']
print(f'document_id={doc_id} specialist_id={sid} chunks={n}')