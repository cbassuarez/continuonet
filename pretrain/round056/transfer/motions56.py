"""Exposed support and postdominant follow-up. No selection of new exercises."""
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import compare56 as z
m=z.m
D=m.D
def entered(row):
    post={x['slot']+1 for x in m.joins(row)}
    return [v for v in m.marked(row) if v[0] in post]
def screen(ref):
    archive=z.read(ref)
    data=m.load(archive['source'])
    old=m.load(m.OLD)
    assert data['archive']==archive['after_sha256']
    follow=[]
    missing=[]
    for a,b in zip(old['rows'],data['rows'],strict=True):
        assert m.labelcase(a)==m.labelcase(b)
        if a['state']!='ok' or b['state']!='ok':
            missing.append(m.labelcase(a))
            continue
        old_moves=entered(a)
        new_moves=entered(b)
        if old_moves or new_moves:
            follow.append(dict(case=m.labelcase(a),old=old_moves,current=new_moves))
    witness=next(r for r in data['rows'] if m.labelcase(r)=='9-whole')
    details={}
    if witness['state']=='ok':
        support=next(x for x in m.joins(witness) if x['slot']==6)
        details=dict(crossing=support,overlap=z.overlap(witness,6),
                     source=[v for v in witness['hands'] if v['track']==2 and v['tick']<12960 and v['end']>12756],
                     follow=entered(witness))
    boundaries=[]
    for lead in data['rows']:
        if lead['mode']!='lead' or not lead.get('hand'):continue
        after=next(r for r in data['rows'] if r['mode']=='return_' and r['index']==lead['index'])
        if not after.get('hand'):continue
        src=lead['slots'][-1]['voicing']
        dest=after['slots'][0]['voicing']
        for k,midi in lead['hand']['owed']:
            ends=any(t['track']==2 and t['pitch']==src[k] and t['end']==lead['cut'] for t in lead['hands'])
            starts=(0,midi) in m.strikes(after) and dest[k]==midi
            boundaries.append(dict(index=lead['index'],rank=k,source=src[k],target=midi,
                                   at_cut=ends,at_return=starts,pause=after['hand']['pause']))
    return dict(archive=data['archive'],missing=missing,postdominant=follow,case9=details,boundaries=boundaries,
                old=sum(len(r['old']) for r in follow),current=sum(len(r['current']) for r in follow),
                preserved=sum(v in r['current'] for r in follow for v in r['old']))
out={}
for role in ('grid','candidate'):
    for folder in ('initial',''):
        tag=folder+role
        rec=screen(D.parent/folder/(role+'.json'))
        out[tag]=rec
        print(tag,rec['old'],rec['preserved'],rec['current'],rec['case9'])
    a,b=[m.load(z.read(D.parent/folder/(role+'.json'))['source']) for folder in ('initial','')]
    diff=z.effects(a,b)
    out[role]['revision']={k:v for k,v in diff['rows'].items() if v.get('hands') or v.get('clock') or v.get('states')}
(D/'motions.json').write_text(json.dumps(out,indent=1)+'\n')
