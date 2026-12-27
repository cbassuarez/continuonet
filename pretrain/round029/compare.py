"""Three actual consecutive worker jobs per design. Verify their entire global clock."""
from collections import Counter
from hashlib import sha256
import json,sys,os,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
player=Path(sys.argv[1]).resolve()
os.chdir(player)
sys.path.insert(0,str(player))
import reader, keyaudit, substitution15
from r029 import join29 as j
from r029.contact import contact29 as c
from r024.ledger24 import fingerprint
sys.path.insert(0,str(HERE))
from timeline29 import append,test
def sha(file):
    return sha256(file.read_bytes()).hexdigest()
tag=sys.argv[2] if len(sys.argv)>2 else 'chains'
assert tag in ('chains','confirm','verify')
source=HERE/(('frozen' if tag=='chains' else tag)+'.json')
frozen=json.loads(source.read_bytes())
assert all(sha(HERE/k)==v for k,v in frozen['inputs'].items())
meta=json.loads((player/'r029/manifest.json').read_bytes())
assert all(sha(player/k)==v for k,v in meta['files'].items())


def exposed(p,cut):
    return dict(sha=sha256(reader.verified29(p)).hexdigest(),
         first=list(p['structure'][0]['voicing']),seed=p['seed'],
         faults=[n['faults'] for n in p['round024']['details'].get('approaches',[]) if not cut or n['event']<cut],
         left=fingerprint([n for n in p['actions'] if n['hand']=='L']),
         tempo=fingerprint([r['mpb'] for r in p['trajectory']]))


def parts(p,keep):
    seg,ending,due=j.portion(p,reader.verified29(p),keep)
    return seg,dict(last=ending,owed=due)


def link(prior,p,seg):
    grip=j.score(p['structure'][0])
    valid=j.exact(prior,j.previous(grip),grip['grip'])
    targets=[(r,m) for r,m in prior['owed'] if not any(z['track']==2 and z['tick']==0 and z['pitch']==m for z in seg['rows'])]
    return valid and not targets


def sequence(spec):
    result={k:[] for k in ('direct','fingers','planned')}
    events=spec['width']
    baseline=[]
    past=original=hand=None
    for n,job in enumerate(spec['jobs']):
        keep=events if n<2 else None
        try:
            p=reader.chains(**job)
        except reader.NoReading as ex:
            baseline.append(dict(failed=str(ex)[:150]))
            continue
        baseline.append(exposed(p,keep))
        end=None
        for k in ('direct','fingers'):
            if n and past is None:continue
            try:
                part,end=parts(p,keep)
            except ValueError as err:
                result[k].append(dict(rejected=str(err)))
                continue
            if n and len(result[k])!=n:continue
            if not n:
                original=None
                if k=='fingers':hand=None
                ok=True
            else:
                ok=link(past,p,part)
            if k=='direct':
                original=append(original,part,0)
                # Report partial prefixes too. An invalid prefix cannot be retracted.
                result[k].append(dict(keys_and_hands=test(original),music=ok))
            else:
                if n and hand is None:continue
                hand=c.solve(hand,part)
                if hand:
                    assert test(hand)
                    result[k].append(dict(keys_and_hands=True,music=ok,ms=hand['pause_ms'],edits=hand['edits']))
                else:
                    result[k].append(dict(rejected='No physical witness'))
        past=end
    result['baseline']=baseline
    token=whole=None
    for n,job in enumerate(spec['jobs']):
        keep=events if n<2 else None
        start=time.monotonic()
        try:
            p=reader.chains(**job,continuation=dict(after=token,keep=keep))
        except reader.NoReading as err:
            result['planned'].append(dict(rejected=str(err)[:480]))
            break
        duration=time.monotonic()-start
        part,end=parts(p,keep)
        log=p['round024']['join29']
        assert log['original']==baseline[n]['sha']
        assert n==0 or link(token['body'],p,part)
        assert (token['digest'] if token else None)==log['before']
        token=log['after']
        assert token['digest']==fingerprint(token['body'])
        assert token['body']['owed']==end['owed']
        assert token['body']['closed']==(n==2)
        physical=token['body']['physical']
        assert physical['cut']==part['cut'] # every held chunk is long enough to prune
        assert physical['tempo']==[list(t) for t in part['tempo']]
        signature=lambda rows:sorted((w['tick'],w['end'],w['pitch'],w['track']) for w in rows)
        assert signature(physical['rows'])==signature(part['rows'])
        fixed=list(whole['rows']) if whole else []
        whole=append(whole,physical,log['pause_ms'])
        assert fixed==whole['rows'][:len(fixed)] and test(whole)
        sample=exposed(p,keep)
        result['planned'].append(dict(sample,keys_and_hands=True,music=True,ms=log['pause_ms'],
            support=log.get('support'),replaced_ms=log.get('replaced_ms',0),finger_edits=log['edits'],mode=log['mode'],kept=len(physical['rows']),refusals=log['refusals'],
            resolved=log['resolved'],total_contacts=len(whole['rows']),complete_hash=fingerprint(whole),elapsed=duration,
            changed_left=baseline[n]['left']!=sample['left'],changed_clock=baseline[n]['tempo']!=sample['tempo']))
    return result


def group(rows):
    out={}
    for k in ('direct','fingers','planned'):
        def ok(r):return r.get('keys_and_hands',False)
        def complete(t):return len(t)==3 and all(map(ok,t))
        traces=[r[k] for r in rows]
        jobs=[s for t in traces for s in t if ok(s)]
        out[k]=dict(requests=len(rows),physical=sum(complete(t) for t in traces),
             complete=sum(complete(t) and all(a['music'] for a in t) for t in traces),
             physical_and_music=sum(ok(a) and a['music'] for t in traces for a in t[1:]),
             waits=sum(bool(a.get('ms')) for a in jobs),max_wait=max([a.get('ms',0) for a in jobs]+[0]))
    choices=[s for r in rows for s in r['planned'] if s.get('keys_and_hands')]
    out.update(local=sum(bool(x['support']) for x in choices),saved_ms=sum(x['replaced_ms'] for x in choices),modes=Counter(x['mode'] for x in choices),promised=sum(len(x['resolved']) for x in choices),
        changed_left=sum(s['changed_left'] for s in choices),changed_clock=sum(s['changed_clock'] for s in choices),
        initial_declines=sum('failed' in s for r in rows for s in r['baseline']),
        planned_declines=sum('rejected' in s for r in rows for s in r['planned']),
        old_approaches=Counter('fault' if f else 'ok' for r in rows for s in r['baseline'] for f in s.get('faults',())),
        new_approaches=Counter('fault' if f else 'ok' for s in choices for f in s['faults']))
    return out

def main():
    rows=[]
    for i,spec in enumerate(frozen['cases']):
        j0=spec['jobs'][0]
        x=sequence(spec)
        row=dict(index=i,name=spec['name'],instrument=j0['instrument'],school=j0['school'],**x)
        print(i,[(v.get('mode'),v.get('ms'),v.get('rejected','')[:80]) for v in x['planned']],flush=True)
        rows.append(row)
    groups={'all':group(rows)}
    for label in ('harpsichord','organ'):
        groups[label]=group([r for r in rows if r['instrument']==label])
    for label in sorted({r['name'] for r in rows}):
        groups[label]=group([r for r in rows if r['name']==label])
    print(groups['all'])
    data=dict(checkpoint=meta['sha256'],archive=sha(player.with_suffix('.zip')),
              frozen=sha(source),groups=groups,rows=rows)
    out=HERE.parents[1]/'local/round029'/(player.name+'-'+tag+'.json')
    out.write_text(json.dumps(data,indent=1,default=lambda v:v.item())+'\n')
if __name__=='__main__':
    main()
