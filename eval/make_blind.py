# eval/make_blind.py
import json, random, csv, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
recs = [json.loads(l) for l in open('eval/gen_results.jsonl', encoding='utf-8')]
assert len(recs) == 60 and all(r['status'] == 'ok' and r['model_called'] for r in recs)
cases = {c['id']: c for c in json.load(open('eval/cases.json', encoding='utf-8'))['cases']}
rng = random.Random(2111)
nums = rng.sample(range(100, 1000), len(recs))
by_case = {}
for r, n in zip(recs, nums):
    r['gid'] = f'G{n}'
    by_case.setdefault(r['case'], []).append(r)
order = list(by_case)
rng.shuffle(order)
out, key, rows = [], [], []
for k, cid in enumerate(order, 1):
    items = by_case[cid]
    assert len({i['shown_input'] for i in items}) == 1, f'context differs within {cid}'
    shown = items[0]['shown_input']
    rng.shuffle(items)
    out.append(f'# Case {k}\n\nQuestion: {cases[cid]["question"]}\n\nContext shown to the model (as sent):\n\n{shown}\n')
    for i in items:
        out.append(f'## {i["gid"]}\n\n{i["answer"]}\n')
        key.append({'gid': i['gid'], 'case': i['case'], 'run': i['run'], 'condition': i['condition']})
        rows.append([i['gid'], '', '', ''])
    print(f'case {k}: {len(items)} answers')
open('eval/blind_items.md', 'w', encoding='utf-8').write('\n'.join(out))
open('eval/grading_key.jsonl', 'w', encoding='utf-8').write('\n'.join(json.dumps(x) for x in key) + '\n')
with open('eval/grades.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); w.writerow(['id', 'f1', 'f2', 'f3']); w.writerows(rows)