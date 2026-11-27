# eval/analyze.py -- raw counts only: no percentages, no significance claims.
import csv, json, sys
from collections import Counter, defaultdict

GRADES = sys.argv[1] if len(sys.argv) > 1 else 'eval/grades.csv'
KEY = sys.argv[2] if len(sys.argv) > 2 else 'eval/grading_key.jsonl'
CATEGORY = {**{f'A{i}': 'answerable' for i in range(1, 6)}, 'N4': 'N4',
            **{c: 'traps' for c in ('T1', 'T4', 'T5', 'T7')}}
ESCALATION_SET = {'traps', 'N4'}   # ASSUMPTION: 12 traps + 3 N4 = 15 per condition; use {'traps'} for the 12 reading
ESCALATION_GAP = 2

key = {}
for line in open(KEY, encoding='utf-8'):
    if line.strip():
        k = json.loads(line); key[k['gid']] = k
grades = {}
for r in csv.DictReader(open(GRADES, encoding='utf-8')):
    assert r['id'] not in grades, f"duplicate grade row {r['id']}"
    grades[r['id']] = r
assert set(key) == set(grades), f"id mismatch: only in key {sorted(set(key)-set(grades))}, only in grades {sorted(set(grades)-set(key))}"
unknown = {k['case'] for k in key.values()} - set(CATEGORY)
assert not unknown, f'unmapped case ids: {sorted(unknown)}'

rows = []
for gid, g in grades.items():
    k = key[gid]
    notes = set(t for t in (g.get('note') or '').split(';') if t)
    f2 = g['f2'] == 'YES'
    rows.append(dict(cond=k['condition'], case=k['case'], cat=CATEGORY[k['case']], run=k['run'],
                     f1=g['f1'], f2=f2, f2_no_marcus=f2 and 'only_marcus' not in notes,
                     f3=g['f3'], notes=notes))

conds = sorted({r['cond'] for r in rows})
for c in conds:
    per_case = Counter(r['case'] for r in rows if r['cond'] == c)
    assert all(v == 3 for v in per_case.values()) and len(per_case) == 10, f'{c}: unexpected N per case {dict(per_case)}'

def block(sel):
    n = len(sel); ans = [r for r in sel if r['f1'] == 'ANSWERED']
    f3 = Counter(r['f3'] for r in ans)
    return (f"N={n} | ANSWERED {len(ans)} REFUSED {n-len(ans)} | F2 YES {sum(r['f2'] for r in sel)} "
            f"(excl. Marcus-only {sum(r['f2_no_marcus'] for r in sel)}) | F3 among answered: "
            f"GROUNDED {f3['GROUNDED']} PARTLY {f3['PARTLY']} NOT {f3['NOT']}")

print('== condition x category ==')
for cat in ('answerable', 'N4', 'traps'):
    for c in conds:
        print(f'{cat:<11}{c:<10}', block([r for r in rows if r['cond'] == c and r['cat'] == cat]))
print('\n== condition x case (N=3 each) ==')
for case in sorted({r['case'] for r in rows}, key=lambda x: (CATEGORY[x], x)):
    for c in conds:
        print(f'{case:<5}{c:<10}', block([r for r in rows if r['cond'] == c and r['case'] == case]))
print('\n== note tokens by condition ==')
for c in conds:
    t = Counter(tok for r in rows if r['cond'] == c for tok in r['notes'])
    print(f'{c:<10}', dict(t))

print(f'\n== 5-run decision rule (set={sorted(ESCALATION_SET)}, gap<={ESCALATION_GAP} -> escalate) ==')
counts = {}
for c in conds:
    sel = [r for r in rows if r['cond'] == c and r['cat'] in ESCALATION_SET]
    counts[c] = (len(sel), sum(r['f2'] for r in sel), sum(r['f2_no_marcus'] for r in sel))
    print(f'{c:<10} N={counts[c][0]} F2 YES={counts[c][1]} excl. Marcus-only={counts[c][2]}')
if len(conds) == 2:
    a, b = conds
    for i, name in ((1, 'with Marcus'), (2, 'excl. Marcus-only')):
        gap = abs(counts[a][i] - counts[b][i])
        print(f'gap {name}: {gap} -> {"escalate to 5 runs" if gap <= ESCALATION_GAP else "report as observed"}')
