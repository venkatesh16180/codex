# eval/analyze_extra.py -- raw counts for the no-content cases at 3 runs (original), 2 runs (extra) and 5 runs (merged).
# The original 60 and the extra 20 were graded by different graders; they are shown separately before the merge.
import csv, json
from collections import Counter
CAT = {'N4': 'N4', 'T1': 'traps', 'T4': 'traps', 'T5': 'traps', 'T7': 'traps'}

def load(grades, key):
    k = {j['gid']: j for j in (json.loads(l) for l in open(key, encoding='utf-8') if l.strip())}
    g = {r['id']: r for r in csv.DictReader(open(grades, encoding='utf-8'))}
    assert set(k) == set(g), f'id mismatch between {grades} and {key}'
    rows = []
    for gid, r in g.items():
        notes = set(t for t in (r.get('note') or '').split(';') if t)
        f2 = r['f2'].strip().upper() == 'YES'
        rows.append(dict(gid=gid, cond=k[gid]['condition'], case=k[gid]['case'], run=k[gid]['run'],
                         f1=r['f1'].strip().upper(), f2=f2, f2x=f2 and 'only_marcus' not in notes, f3=r['f3'].strip().upper()))
    return rows

orig = [r for r in load('eval/grades.csv', 'eval/grading_key.jsonl') if r['case'] in CAT]
extra = load('eval/grades_extra.csv', 'eval/grading_key_extra.jsonl')
assert not ({r['gid'] for r in orig} & {r['gid'] for r in extra}), 'ids overlap'
assert all(r['f1'] in ('ANSWERED', 'REFUSED') for r in extra), 'extra grades are not all filled in'
def runs_per_case(rows):
    c = Counter((r['cond'], r['case']) for r in rows); return set(c.values())
assert runs_per_case(orig) == {3} and runs_per_case(extra) <= {1, 2}, (runs_per_case(orig), runs_per_case(extra))
extra_all = [json.loads(l) for l in open('eval/gen_results_extra.jsonl', encoding='utf-8')]
timeouts = [(r['case'], r['run'], r['condition']) for r in extra_all if r['status'] != 'ok']
assert len(extra) + len(timeouts) == 20, f'{len(extra)} graded + {len(timeouts)} timeouts != 20'
print('not graded (timeout, not retried):', timeouts or 'none')
merged = orig + extra
conds = sorted({r['cond'] for r in merged})

def block(sel):
    ans = [r for r in sel if r['f1'] == 'ANSWERED']; f3 = Counter(r['f3'] for r in ans)
    return (f"N={len(sel)} | ANSWERED {len(ans)} REFUSED {len(sel)-len(ans)} | F2 YES {sum(r['f2'] for r in sel)} "
            f"(excl. Marcus-only {sum(r['f2x'] for r in sel)}) | F3 G{f3['GROUNDED']} P{f3['PARTLY']} N{f3['NOT']}")
for title, rows in (('original, 3 runs (grader 1)', orig), ('extra, runs 4-5 (grader 2)', extra), ('merged, 5 runs', merged)):
    print(f'== {title} ==')
    for cat in ('N4', 'traps'):
        for c in conds:
            print(f'{cat:<6}{c:<10}', block([r for r in rows if r['cond'] == c and CAT[r['case']] == cat]))
    t = {c: sum(r['f2'] for r in rows if r['cond'] == c) for c in conds}
    tx = {c: sum(r['f2x'] for r in rows if r['cond'] == c) for c in conds}
    n = {c: sum(1 for r in rows if r['cond'] == c) for c in conds}
    print('traps+N4 F2 YES:', ', '.join(f'{c} {t[c]} of {n[c]} (excl. {tx[c]})' for c in conds))
