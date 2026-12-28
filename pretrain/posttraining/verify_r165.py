"""Check R165 aggregates with Python 3.10+. --archive adds local measurement verification."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

# Student, fixed rule, matched projection child, student-vs-prior change count if available.
expected = {
    16: ((2675,3100,2675,None), (80,75,87,83), (1,0), -.016, (16,534,3944)),
    17: ((2200,2600,2200,0), (87,84,84,81), (0,0), .142, (18,497,4216)),
}
signature = {
    16:'b45ad8467c70defd8aa6bd00438bc7e06509234cdf35fdfa7d15ea9b144f1c42',
    17:'419d47d007699f9ac7b8df74ca2ab25937aad7d9e240a2f91c67bf1dba7c9a38',
}
files = ('frozen','replayed','room/index','room/results','room/contribution-results',
         'early-stop','confirm-carry','room/voice','independent','preflight','checked')

def weak(case, key):
    levels = case[key]['rms']
    count = 0
    for i,triple in enumerate(zip(*(levels[k] for k in ('root','third','fifth')), strict=True)):
        if (i+.5)*25 >= case['durationMs']:
            break
        r,t,f = [max(10**(-55/20),x) for x in triple]
        count += t*10**.6 <= min(r,f)
    return count*25

def verify(directory, n):
    d = directory / f'gesture-rsi-{n}'
    blobs = [(d/(name+'.json')).read_bytes() for name in files]
    assert sha256(b''.join(sha256(b).digest() for b in blobs)).hexdigest() == signature[n]
    data = dict(zip(files,map(json.loads,blobs),strict=True))
    assert data['frozen']['reader'] == '87834deebbb4c594e68d986945915528cfd8982c3e327090bcd638accd15e560'
    rows = data['room/index']['rows']
    assert len(rows) == len(data['replayed']) == 48
    assert {r['job'] for r in rows} == set(data['replayed']) == set(data['early-stop']['logs'])
    assert set(Counter(r['family'] for r in rows).values()) == {2}
    role = {v['id']:weak(v,'parent')-weak(v,'student') for v in data['room/results']['cases']}
    mix = {v['id']:v['student']['q25Db']-v['parent']['q25Db'] for v in data['room/contribution-results']['cases']}
    assert set(role) == set(mix) and len(role) == 29
    student, rule = 'two-second-student','two-estimate'
    def key(r, arm):
        return (r['arms'][arm] or {}).get('key')
    def total(arm):
        return sum(role.get(key(r,arm),0) for r in rows)
    prior = None
    if n == 17:
        prior = sum(key(r,student)!=key(r,'two-second-prior') for r in rows)
        assert data['room/voice']['arms'][student]['surroundings']['ms']==1175
        for arm in ('two-second-prior','two-second-greedy','two-second-parent','two-second-projection'):
            assert all(role.get(key(r,arm),0)==role.get(key(r,student),0) for r in rows)
    readings = total(student),total(rule),total('two-second-projection'),prior
    db = round(sum(mix.get(key(r,student),0) for r in rows)/48,3)
    calls = []
    differences = []
    logs = list(data['early-stop']['logs'].values())
    for arm in (student,rule):
        plain = arm.replace('two-','two-original-')
        for k in (plain,arm):
            count = sum(1+len(l[k]['queries']) for l in logs)
            assert count==data['early-stop']['calls'][k]==48+data['confirm-carry']['stats'][k]['examined']
            calls.append(count)
        differences.append(sum(l[plain]['midi']!=l[arm]['midi'] for l in logs))
    checks = data['independent']['refits'],data['preflight']['labels'],data['checked']['verified']['tested']
    assert (readings,tuple(calls),tuple(differences),db,checks)==expected[n]

if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    parser = argparse.ArgumentParser()
    parser.add_argument('--archive',type=Path)
    args = parser.parse_args()
    for n,(values,calls,changes,db,checks) in expected.items():
        if args.archive:
            verify(args.archive,n)
        assert values[0]==values[2]<values[1]
        print(n,'student minus rule (ms)',values[0]-values[1],
              'rule calls saved',calls[2]-calls[3],'rule delivery changes',changes[1])
    print('Local records verified' if args.archive else 'Aggregate arithmetic only')
