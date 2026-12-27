"""Paired ordinary outcomes with contact costs measured from the first missed chord."""
from collections import Counter
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit import BASE,read,totals,contact,time
from capture import DATA,HERE,fp,sha
BASE_PIN='a6ea95c6c400ae78b7a44fd9b8afee07f958a896472d79d02026ee5c8c0ee0fa'


def same_schedule(p,q):
    return all(p[k]==q[k] for k in ('midi','rows','fingers','registration','structure','tempo','cadences'))


def changes(p,q,before,after):
    i=before['index']
    failures=[x for x in before['joins'] if not x['ok']]
    cut=min((x['start'] for x in failures),default=10**9)
    assert p['index']==q['index']==i and p['status']==q['status']=='played'
    def score(piece):
        return [{k:v for k,v in r.items() if k!='voicing'} for r in piece['structure']]
    assert score(p)==score(q)
    def row(piece,fn):
        return [r for r in piece['rows'] if fn(r)]
    def notes(piece,fn):
        return sorted(contact(r) for r in piece['rows'] if fn(r))
    def same(fn):
        return row(p,fn)==row(q,fn)
    def attack(r):return (r['tick'],r['pitch'])
    def key(r):return (r['tick'],r['end'],r['pitch'])
    def cost(fn,pitch):
        a,b=(Counter(pitch(r) for r in x['rows'] if fn(r)) for x in (p,q))
        return dict(old=sum(a.values()),new=sum(b.values()),dropped=sum((a-b).values()),added=sum((b-a).values()))
    earlier=lambda r:r['tick']<cut
    lower=lambda r:r['track']!=2
    upper=lambda r:r['track']==2
    right=cost(upper,attack)
    contacts=cost(upper,key)
    reg=p['registration']==q['registration']
    tempo=p['tempo']==q['tempo']
    clock_prefix=[r for r in p['tempo'] if r[0]<cut]==[r for r in q['tempo'] if r[0]<cut]
    prefix=notes(p,earlier)==notes(q,earlier)
    left=notes(p,lower)==notes(q,lower)
    manifest=q['new'].get('rehearsal43',{})
    observed=dict(mode=manifest.get('mode','none'),pinned=manifest.get('pinned'),lower=same(lower),
                  clock=tempo,registration=reg,prefix_clock=clock_prefix,prefix_keys=prefix,
                  prefix_fingers=same(earlier),prefix_lower=same(lambda r:earlier(r) and lower(r)),
                  lower_keys=left,prefix_attack_cost=cost(lambda r:earlier(r) and upper(r),attack),
                  prefix_contact_cost=cost(lambda r:earlier(r) and upper(r),key))
    discrepancies=[]
    checks=dict(reference=p['midi'],slots=[x['slot'] for x in before['joins']],clock=tempo,lower=same(lower))
    for k,v in checks.items():
        if k in manifest and v!=manifest[k]:discrepancies.append(k)
    if manifest.get('pinned') and not (tempo and same(lower)):discrepancies.append('pinned')
    if bool(manifest)!=bool(failures):discrepancies.append('repair eligibility')
    joins=[]
    for a,b in zip(before['joins'],after['joins'],strict=True):
        for k in ('slot','role','start','join','stop'):assert a[k]==b[k]
        x,y=a['held'],b['held']
        lo,hi=a['start'],a['stop']
        inside=lambda r:lo<=r['tick']<hi and upper(r)
        oldgood,newgood=a['ok'],b['ok']
        if not x:kind='new' if y else 'still missing'
        elif not y:kind='lost'
        elif x['pitch']!=y['pitch']:kind='register'
        elif key(x)!=key(y):kind='boundaries'
        elif x!=y:kind='fingers'
        else:kind='identical'
        joins.append(dict(slot=a['slot'],role=a['role'],before=oldgood,after=newgood,
               faults=a['issues'],remaining=b['issues'],tie=kind,old_root=a['root'],new_root=b['root'],
               old_ms80=a['ms80'],new_ms80=b['ms80'],old_support=round(min(a['overlap']),3),
               new_support=round(min(b['overlap']),3),key_contact=same(lambda r:r['tick']<hi and r['end']>lo),
               right=cost(inside,attack)))
    return dict(index=i,design=before['design'],degree=before['degree'],instrument=before['instrument'],
                passes=before['passes'],first_approach=cut,was_complete=before['ok'],now_complete=after['ok'],
                same=same_schedule(p,q),right=right,contacts=contacts,joins=joins,**observed,
                discrepancies=discrepancies,before=p['midi'],after=q['midi'])


def summary(rows):
    js=[j for r in rows for j in r['joins']]
    correct=[j for j in js if j['before']]
    totals=lambda v:{k:sum(r[v][k] for r in rows) for k in ('old','new','dropped','added')}
    equality=('same','clock','lower','lower_keys','prefix_clock','prefix_lower','prefix_keys',
              'prefix_fingers','registration','pinned')
    return dict(n=len(rows),modes=Counter(r['mode'] for r in rows),
        same={k:sum(bool(r[k]) for r in rows) for k in equality},
        whole_gained=sum(not r['was_complete'] and r['now_complete'] for r in rows),
        whole_lost=sum(r['was_complete'] and not r['now_complete'] for r in rows),
        attacks=totals('right'),contacts=totals('contacts'),
        earlier_attacks=totals('prefix_attack_cost'),earlier_contacts=totals('prefix_contact_cost'),
        joins=len(js),gains=sum(not j['before'] and j['after'] for j in js),
        losses=sum(j['before'] and not j['after'] for j in js),
        ties=Counter(j['tie'] for j in js),previously_correct_ties=Counter(j['tie'] for j in correct),
        correct_unchanged=sum(j['key_contact'] for j in correct),
        gained80=sum(j['new_ms80'] and not j['old_ms80'] for j in js),
        lost80=sum(not j['new_ms80'] and j['old_ms80'] for j in js),
        discrepancies={r['index']:r['discrepancies'] for r in rows if r['discrepancies']})


def main():
    stem=Path(sys.argv[1]).name
    old,left,pin=read(BASE)
    new,right,seal=read(stem)
    assert pin['capture']==BASE_PIN
    allrows=[]
    for a,b,p,q in zip(old,new,left,right,strict=True):
        if p['status']==q['status']=='played':
            allrows.append(changes(p,q,a,b))
    changed=[r for r in allrows if not r['same']]
    initial=[r for r in allrows if not r['was_complete']]
    good=[r for r in allrows if r['was_complete']]
    missing={r['index']:r['reason'] for r in new if r['status']!='played'}
    result=dict(old=pin,new=seal,method=sha(Path(__file__).read_bytes()),declined=missing,
                before=totals(old),after=totals(new),already_complete=summary(good),
                incomplete=summary(initial),differences=summary(changed),
                failed_or_changed=[r for r in allrows if not r['same'] or not r['was_complete']])
    (DATA/(stem+'-paired.json')).write_text(json.dumps(allrows,sort_keys=True)+'\n')
    (HERE/(stem+'-paired.json')).write_text(json.dumps(result,indent=1)+'\n')
    print('Originally correct:',result['already_complete'])
    print('Originally incomplete:',result['incomplete'])
    print('Declined:',result['declined'])
    for r in result['failed_or_changed']:
        print(r['index'],r['mode'],r['pinned'],r['now_complete'],r['right'],r['prefix_fingers'],
                [(j['slot'],j['tie'],j['remaining']) for j in r['joins']])


if __name__=='__main__':main()
