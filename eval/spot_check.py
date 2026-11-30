# eval/spot_check.py -- usage: python eval/spot_check.py make   |   python eval/spot_check.py compare
# make: draws 12 blind answers (per condition 4 ANSWERED + 2 REFUSED, by the LLM grader's F1), seed fixed below,
#       writes eval/human_spot_items.md (to read) and a blank eval/human_grades.csv (to fill). Commit both BEFORE grading.
# compare: counts agreement between eval/human_grades.csv and eval/grades.csv. Raw counts only.
import sys, csv, json, random, re
SEED, N_ANSWERED, N_REFUSED = 26, 4, 2
KEY, LLM, BLIND = 'eval/grading_key.jsonl', 'eval/grades.csv', 'eval/blind_items.md'
ITEMS, HUMAN = 'eval/human_spot_items.md', 'eval/human_grades.csv'
F3_ORDER = {'GROUNDED': 0, 'PARTLY': 1, 'NOT': 2}

def load_key():
    return {k['gid']: k for k in (json.loads(l) for l in open(KEY, encoding='utf-8') if l.strip())}

def load_csv(path):
    return {r['id'].strip(): {k.strip().upper(): (v or '').strip().upper() for k, v in r.items()} for r in csv.DictReader(open(path, encoding='utf-8'))}

def make():
    key, llm = load_key(), load_csv(LLM)
    assert set(key) == set(llm) and len(llm) == 60, 'key and grades must cover the same 60 ids'
    rng, chosen = random.Random(SEED), []
    for cond in sorted({k['condition'] for k in key.values()}):
        for f1, n in (('ANSWERED', N_ANSWERED), ('REFUSED', N_REFUSED)):
            pool = sorted(g for g in llm if key[g]['condition'] == cond and llm[g]['F1'] == f1)
            assert len(pool) >= n, f'only {len(pool)} {f1} rows in {cond}'
            chosen += rng.sample(pool, n)
    text = open(BLIND, encoding='utf-8').read().replace('\r', '')
    out = ['# Human spot check: grade each answer below for F1, F2 and F3\n',
           'Use eval/rubric.md and the ten conventions (dev_checks/rubric_addendum.md). F3 is NA for a REFUSED answer.',
           'Do not open eval/grades.csv, eval/gen_results.jsonl or eval/grading_key.jsonl until you are done.',
           'Fill eval/human_grades.csv: f1 = ANSWERED or REFUSED, f2 = YES or NO, f3 = GROUNDED, PARTLY, NOT or NA.\n']
    found = set()
    for block in re.split(r'(?m)^(?=# Case \d+\n)', text):
        if not block.startswith('# Case'): continue
        head, *answers = re.split(r'(?m)^(?=## G\d+\n)', block)
        mine = [a for a in answers if re.match(r'## (G\d+)', a).group(1) in chosen]
        if not mine: continue
        out.append(head.strip() + '\n')
        for a in mine:
            found.add(re.match(r'## (G\d+)', a).group(1)); out.append(a.strip() + '\n')
    assert found == set(chosen), f'could not find all chosen ids in {BLIND}'
    open(ITEMS, 'w', encoding='utf-8').write('\n'.join(out))
    ids = sorted(chosen)
    with open(HUMAN, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(['id', 'f1', 'f2', 'f3']); w.writerows([[g, '', '', ''] for g in ids])
    print(f'wrote {ITEMS} and {HUMAN}: {len(ids)} ids, seed {SEED}')

def compare():
    llm, human = load_csv(LLM), load_csv(HUMAN)
    assert len(human) == 12, f'expected 12 rows, found {len(human)}'
    for g, r in human.items():
        assert r['F1'] in ('ANSWERED', 'REFUSED') and r['F2'] in ('YES', 'NO'), f'{g}: fill f1 and f2'
        assert r['F3'] in F3_ORDER or r['F3'] == 'NA', f'{g}: f3 must be GROUNDED, PARTLY, NOT or NA'
        assert (r['F1'] == 'REFUSED') == (r['F3'] == 'NA'), f'{g}: f3 must be NA exactly when f1 is REFUSED'
    f1 = [g for g in human if human[g]['F1'] == llm[g]['F1']]
    f2 = [g for g in human if human[g]['F2'] == llm[g]['F2']]
    both = [g for g in human if human[g]['F1'] == llm[g]['F1'] == 'ANSWERED']
    f3x = [g for g in both if human[g]['F3'] == llm[g]['F3']]
    f3w = [g for g in both if abs(F3_ORDER[human[g]['F3']] - F3_ORDER[llm[g]['F3']]) <= 1]
    print(f'F1 agree {len(f1)} of 12 | F2 agree {len(f2)} of 12 | F3 exact {len(f3x)} of {len(both)} (within one step {len(f3w)} of {len(both)}), rows both graded ANSWERED')
    for g in sorted(human):
        d = [f'{k.lower()} llm={llm[g][k]} human={human[g][k]}' for k in ('F1', 'F2', 'F3') if llm[g][k] != human[g][k]]
        if d: print(g, '; '.join(d))

if __name__ == '__main__':
    assert len(sys.argv) == 2 and sys.argv[1] in ('make', 'compare'), 'usage: spot_check.py make|compare'
    make() if sys.argv[1] == 'make' else compare()
