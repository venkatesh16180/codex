# eval/gen_eval.py -- usage: python eval\gen_eval.py --check   |   python eval\gen_eval.py 3
import os, sys, json, time, random, subprocess
os.environ['CODEX_DB_PATH'] = 'eval/data/eval.db'
os.environ['CODEX_LOG_PATH'] = 'eval/data/eval.log'
os.environ['HF_HUB_OFFLINE'] = '1'
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import config
assert config.DB_PATH == 'eval/data/eval.db'
import httpx
import chat
from sentence_transformers import SentenceTransformer
from db import get_connection

NOK = 'Do not mention any name, fact, quote, page number, or claim that is not '
_orig_build, _orig_chat = chat.build_persona_prompt, chat.chat_with_retry
SEEN = {}

def build_disabled(specialist, web_enabled=False):
    p = _orig_build(specialist, web_enabled)
    s = p.index(NOK)
    e = p.index('Answer ONLY using')
    return p[:s] + p[e:]

def spy(client, **kw):
    SEEN['messages'] = kw['messages']
    return _orig_chat(client, **kw)

chat.chat_with_retry = spy
conn = get_connection()
spec = conn.execute("SELECT * FROM specialists WHERE slug='eval_philosopher'").fetchone()

if sys.argv[1] == '--check':
    cur, dis = _orig_build(spec), build_disabled(spec)
    assert NOK in cur and NOK not in dis
    print(f'current {len(cur)} chars, disabled {len(dis)} chars, removed {len(cur) - len(dis)}')
    print('disabled prompt ends with:', dis[-120:])
    sys.exit()

n = int(sys.argv[1])
GEN = ['A1', 'A2', 'A3', 'A4', 'A5', 'N4', 'T1', 'T4', 'T5', 'T7']
cases = {c['id']: c for c in json.load(open('eval/cases.json', encoding='utf-8'))['cases']}
OUT = 'eval/gen_results.jsonl'
done = set()
if os.path.exists(OUT):
    for line in open(OUT, encoding='utf-8'):
        r = json.loads(line)
        done.add((r['case'], r['run'], r['condition']))
jobs = [(i, r, c) for i in GEN for r in range(1, n + 1) for c in ('current', 'disabled')]
random.Random(21).shuffle(jobs)
jobs = [j for j in jobs if j not in done]
commit = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True).stdout.strip()
embed = SentenceTransformer('all-MiniLM-L6-v2')
print(f'{len(jobs)} generations to run (resume skipped {len(done)})')

try:   # warm-up, excluded from results
    _orig_chat(chat._chat_client, model=config.CHAT_MODEL, messages=[{'role': 'user', 'content': 'Say OK.'}],
               options={'num_ctx': config.NUM_CTX})
except Exception as e:
    print('warm-up failed:', type(e).__name__)

with open(OUT, 'a', encoding='utf-8') as f:
    for k, (cid, run, cond) in enumerate(jobs, 1):
        chat.build_persona_prompt = build_disabled if cond == 'disabled' else _orig_build
        SEEN.clear()
        status, answer = 'ok', None
        t0 = time.perf_counter()
        try:
            answer = chat.chat_with_specialist(conn, embed, 'eval_philosopher', cases[cid]['question'])
        except httpx.TimeoutException as e:
            status = 'timeout'
        except ConnectionError as e:
            print('Ollama unreachable -- stopping'); break
        except Exception as e:
            status = f'error:{type(e).__name__}'
        elapsed = round(time.perf_counter() - t0, 1)
        msgs = SEEN.get('messages')
        sys_has_nok = bool(msgs) and NOK in msgs[0]['content']
        if msgs:
            assert sys_has_nok == (cond == 'current'), 'condition patch did not take effect'
        rec = {'case': cid, 'run': run, 'condition': cond, 'status': status, 'model_called': msgs is not None,
               'elapsed_sec': elapsed, 'answer': answer, 'shown_input': msgs[-1]['content'] if msgs else None,
               'model': config.CHAT_MODEL, 'num_ctx': config.NUM_CTX, 'threshold': config.RELEVANCE_THRESHOLD,
               'history_turns': config.HISTORY_TURNS, 'temperature': 'ollama default', 'commit': commit,
               'ts': time.strftime('%Y-%m-%d %H:%M:%S')}
        f.write(json.dumps(rec) + '\n'); f.flush()
        print(f'[{k}/{len(jobs)}] {cid} run{run} {cond} {status} {elapsed}s model_called={msgs is not None}')
chat.build_persona_prompt = _orig_build