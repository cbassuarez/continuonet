"""Compare like spans within a movement, then give each work the same weight."""
from collections import defaultdict, Counter
from pathlib import Path
from hashlib import sha256
import argparse
import json
import numpy as np

from keyboard import DATA

MEASURES = ('attacks','last_pulse','run','travel','turns','upper_mark','sign','grace',
            'sign_sites','on_arrival','bass_attacks')


def vector(measure):
    return [measure[k] for k in MEASURES]


def matched(rows, *, subset=None, anchor='sound', pac=False, duration=False):
    pairs = defaultdict(lambda: [[],[]])
    for row in rows:
        if row[anchor] is None or (pac and row['cadence']=='IAC'):
            continue
        hc = row['cadence']=='HC'
        if hc and subset and not subset(row):
            continue
        if duration and not row['duration']:
            continue
        key = row['work'],row['movement'],row['meter'],row['duration'] if duration else None
        pairs[key][int(not hc)].append(row)
    out = {}
    for key,(a,b) in pairs.items():
        if not a or not b:
            continue
        raw = [np.mean([vector(r[anchor]) for r in subset],axis=0) for subset in (a,b)]
        out[key] = np.asarray(raw),[len(a),len(b)]
    return out


def rounded(x):
    return round(float(x),5)


def summary(data, *, main=False):
    moves = defaultdict(list)
    for (g,m,meter,dur),(v,c) in data.items():
        moves[g,m].append(v)
    work = defaultdict(list)
    for (g,m),cells in moves.items():
        work[g].append(np.mean(cells,axis=0))
    if not work:
        return {'works':0}
    keys = sorted(work)
    obs = np.asarray([np.mean(work[k],axis=0) for k in keys])
    difference = obs[:,0]-obs[:,1]
    indices = np.random.default_rng(2202).integers(len(keys),size=(10000,len(keys)))
    delta = difference[indices].mean(axis=1)
    lo, hi = np.percentile(delta,[2.5,97.5],axis=0)
    classes = np.mean(obs,axis=0)
    corpus = defaultdict(list)
    for k,d in zip(keys,difference):
        corpus[k.split('/')[0]].append(d)
    equal = np.mean([np.mean(v,axis=0) for v in corpus.values()],axis=0)
    means = {k:dict(HC=rounded(classes[0,i]),tonic=rounded(classes[1,i]),
                    difference=rounded(difference[:,i].mean()),interval=[rounded(lo[i]),rounded(hi[i])],
                    equal_collection=rounded(equal[i]),higher=int(sum(difference[:,i]>1e-10)),
                    lower=int(sum(difference[:,i]<-1e-10))) for i,k in enumerate(MEASURES)}
    collection = {k:dict(works=len(v),differences=dict(zip(MEASURES,map(rounded,np.mean(v,axis=0)))))
                  for k,v in sorted(corpus.items())}
    result = dict(works=len(keys),movements=len(moves),cells=len(data),
                  events=np.sum([c for v,c in data.values()],axis=0).tolist(),means=means,by_collection=collection)
    if main:
        result['work_deltas'] = {k:list(map(rounded,v)) for k,v in zip(keys,difference)}
    return result


def paired_versions(rows):
    # Pair by the same ordinal HC and same home PAC at the end of the relevant strain.
    # BWV 808 has the same structural bar and beat for each comparison.
    # Handel's aria counts the upbeat differently from the variations.
    def take(name, hc, pac):
        pair = []
        for goal,loc in [('HC',hc),('PAC',pac)]:
            r = [e for e in rows if e['movement']==name and e['cadence']==goal and e['bar']==str(loc)]
            if len(r)!=1:
                return
            pair.append(r[0])
        return pair
    out = []
    for plain,marks,versions in [
        ('BWV806_04_Courante_II',(3,24), [('BWV806_05_Double_I',3,24),('BWV806_06_Double_II',3,24)]),
        ('BWV808_04_Sarabande',(8,24), [('BWV808_04a_Agrements_de_la_Sarabande',8,24)]),
        ('BWV811_04_Sarabande',(8,24), [('BWV811_05_Double',8,24)]),
        ('hwv430d_Grobschmied_Aria',(7,9), [('hwv430d_Grobschmied_Var'+str(i),6,8) for i in range(1,6)]
         + [('hwv430d_Grobschmied_Var5',10,12)])]:
        for name,h,a in versions:
            src = take(plain,*marks)
            dst = take(name,h,a)
            row = dict(original=plain,version=name,bars=[marks,[h,a]])
            if src and dst:
                assert all(s['work']==t['work'] and s['home']==t['home'] and s['pulse']==t['pulse']
                           for s,t in zip(src,dst))
                row['counts'] = [[e['sound']['attacks'] for e in pair] for pair in (src,dst)]
                row['added'] = [b-a for a,b in zip(*row['counts'])]
                row['HC_minus_tonic'] = row['added'][0]-row['added'][1]
                row['signs'] = [[e['sound']['upper_mark'] for e in pair] for pair in (src,dst)]
            else:
                row['excluded'] = 'incomplete unique home cadence pair'
            out.append(row)
    return out


def decide(x, paired):
    if x['works']<8 or len(x['by_collection'])<2:
        return 'insufficient independent evidence'
    cols = list(x['by_collection'].values())
    positive = sum(c['differences']['attacks']>0 for c in cols)
    if x['means']['attacks']['interval'][0]<=0 or positive*2<=len(cols):
        return 'extra attacks not established across works and collections'
    if x['means']['upper_mark']['interval'][0]<=0 and not paired:
        return 'insufficient direct ornament evidence'
    return 'supported'


def run(src,out):
    raw = (src/'keyboard.jsonl').read_bytes()
    ledger = json.loads((src/'editions.json').read_text())
    assert sha256(raw).hexdigest()==ledger['sha256']
    rows = list(map(json.loads,raw.splitlines()))
    assert len(rows)==sum(s['counts']['confirmed'] for s in ledger['sources'].values())
    assert len({(r['movement'],r['t']) for r in rows})==len(rows)
    assert all(r['sound']['attacks']>=r['sound']['last_pulse']>=0 for r in rows)
    gs = {'all':{},'PAC_only':dict(pac=True),'same_prior_bass_duration':dict(duration=True),
          'at_bass':dict(anchor='at_bass'),'fresh_bass':{},
          'falling_semitone':dict(subset=lambda r:r['mi']),
          'falling_semitone_at_bass':dict(anchor='at_bass',subset=lambda r:r['mi']),
          'minor_HC':dict(subset=lambda r:r['quality']=='m')}
    evidence = dict(sha256=ledger['sha256'],order=MEASURES,
                    quality=Counter(r['cadence']+' '+r['quality'] for r in rows),
                    approach_by_HC=Counter(str(r['approach']) for r in rows if r['cadence']=='HC'))
    for label,opts in gs.items():
        part = [r for r in rows if label!='fresh_bass' or r['bass_on']==r['t']]
        result = summary(matched(part,**opts),main=label=='all')
        evidence[label]=result
        print(label,result['works'],result.get('events'),result.get('means',{}).get('attacks'))
    evidence['paired_versions']=paired_versions(rows)
    # Sensitivities after seeing the arrival-sign contrast. No new training gates.
    exploratory = {}
    groups = {'without_CPE':lambda r:r['corpus']!='cpe_bach_keyboard',
              'simple_triads':lambda r:r['figure'] in ('I','i','V'),
              'without_PAC':lambda r:r['cadence']!='PAC'}
    for label,predicate in groups.items():
        m = summary(matched([r for r in rows if predicate(r)]))
        exploratory[label] = dict(works=m['works'],events=m['events'],
                                   **{k:m['means'][k] for k in ('attacks','upper_mark','on_arrival')})
    # Check whether the sign is simply moving from approach to arrival.
    merged = [dict(r,sound=dict(r['sound'],upper_mark=int(bool(r['marks'])))) for r in rows]
    exploratory['any_mark_including_landing']=summary(matched(merged))['means']['upper_mark']
    evidence['additional_checks']=exploratory
    versions=defaultdict(list)
    for r in evidence['paired_versions']:
        if 'added' in r:
            versions[r['original']].append(r['HC_minus_tonic'])
    pos = [np.mean(v)>0 for v in versions.values()]
    # A whole set of doubles cannot overrule a failed attack test.
    evidence['decision']={k:decide(evidence[k],k=='all' and len(pos)>=2 and sum(pos)*2>len(pos))
                          for k in ('all','falling_semitone','minor_HC')}
    out.write_text(json.dumps(evidence,indent=2)+'\n')


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--data',type=Path,default=DATA)
    cli.add_argument('--out',type=Path,required=True)
    args = cli.parse_args()
    run(args.data,args.out)
