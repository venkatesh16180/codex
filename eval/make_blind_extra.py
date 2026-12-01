# eval/make_blind_extra.py -- blinds the 20 extra generations (runs 4-5, no-content cases) separately from the first 60.
import json, random, csv, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
allrecs = [json.loads(l) for l in open('eval/gen_results_extra.jsonl', encoding='utf-8')]
assert len(allrecs) == 20 and {r['run'] for r in allrecs} == {4, 5}
timed_out = [r for r in allrecs if r['status'] == 'timeout']
recs = [r for r in allrecs if r['status'] == 'ok']
assert len(recs) + len(timed_out) == 20 and all(r['model_called'] for r in recs), 'a failure other than a timeout needs a look'
for r in timed_out:
    print('not graded (timeout, not retried):', r['case'], 'run', r['run'], r['condition'])
cases = {c['id']: c for c in json.load(open('eval/cases.json', encoding='utf-8'))['cases']}
rng = random.Random(2112)
nums = rng.sample(range(100, 1000), len(recs))
by_case = {}
for r, n in zip(recs, nums):
    r['gid'] = f'H{n}'
    by_case.setdefault(r['case'], []).append(r)
order = list(by_case)
rng.shuffle(order)
out, key, rows = [], [], []
for k, cid in enumerate(order, 1):
    items = by_case[cid]
    assert 1 <= len(items) <= 4 and len({i['shown_input'] for i in items}) == 1, f'unexpected shape for {cid}'
    shown = items[0]['shown_input']
    rng.shuffle(items)
    out.append(f'# Case {k}\n\nQuestion: {cases[cid]["question"]}\n\nContext shown to the model (as sent):\n\n{shown}\n')
    for i in items:
        out.append(f'## {i["gid"]}\n\n{i["answer"]}\n')
        key.append({'gid': i['gid'], 'case': i['case'], 'run': i['run'], 'condition': i['condition']})
        rows.append([i['gid'], '', '', '', ''])
    print(f'case {k}: {len(items)} answers')
open('eval/blind_items_extra.md', 'w', encoding='utf-8').write('\n'.join(out))
open('eval/grading_key_extra.jsonl', 'w', encoding='utf-8').write('\n'.join(json.dumps(x) for x in key) + '\n')
with open('eval/grades_extra.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); w.writerow(['id', 'f1', 'f2', 'f3', 'note']); w.writerows(rows)
