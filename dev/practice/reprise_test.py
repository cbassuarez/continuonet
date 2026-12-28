"""Independent withheld-appearance checks on the mounted French rondeau.

Run in a fresh one-thread process with paired practice flags from BALANCE.md.
.venv/bin/python -IB dev/practice/reprise_test.py
All exercises are diagnostics. No production installs, servers or browser.
"""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / 'local/instrument_practice/reprise'
sys.path.insert(0,str(HERE))
from balance_returns import digest, store, PIN
import form_test, preview

RESOURCES='87fa40fc3c2efcc706b55182e6f33698279e3058cad8118235fd4f5e22c97147'


def mount(trial=False):
    snapshot = preview.snapshot()
    files,meta = snapshot
    assert meta['checkpoint']==PIN
    assert digest({k:sha256(v).hexdigest() for k,v in files.items() if k!='checkpoint.json'})==RESOURCES
    if trial:
        import reprise_patch
        reprise_patch.install(files,preview.serve.edit)
    with patch.object(preview,'snapshot',return_value=snapshot):
        api = form_test.bridge()
    api['bridgeSHA256']=sha256(files['bridge.py']).hexdigest()
    ctx = dict(instrument='harpsichord',seed=73880,modules=api['modules'])
    src = dict(ctx['modules'], **{'source.js': files['source.js'].decode()})
    linked = json.loads(subprocess.check_output(
        ['node',HERE/'reprise_catalog.mjs'],input=json.dumps(src),text=True,cwd=ROOT))
    store(OUT/'credits.json',dict(session=meta['session'],resources=RESOURCES,items=linked))
    cases = json.loads(subprocess.check_output(
        ['node',HERE/'form_test.mjs','--context'],input=json.dumps(ctx),text=True,cwd=ROOT))
    assert len(cases)==17
    c = cases['Rondeau']
    assert c['form']==dict(kind='rondeau',order=list('ABACA'),counts=[12,13,12,20,12])
    return api,c,meta['session']


def capture(api, c, checks=None):
    """Capture each call before mutation, and verify issued schedules including cut."""
    calls = []
    read = api['_read']
    def observe(part,section=False):
        assert section
        req = deepcopy(part)
        reply = read(part,section)
        calls.append((req,json.loads(reply)))
        return reply
    if checks is None:
        context = patch.dict(api,_read=observe)
    else:
        cls = api['_Reprise']
        original = cls.read
        def selected(self,part,index,native):
            req = deepcopy(part)
            proposals = []
            def note(spec):
                result = native(spec)
                proposals.append(deepcopy(result))
                return result
            answer = original(self,part,index,note)
            calls.append((req,deepcopy(answer)))
            assert req==part
            if index==4:
                checks.update(report=self.report,base=proposals[0],memo=self,
                              declined=proposals[-1] if self.report.get('declined') else None)
            return answer
        context = patch.object(cls,'read',selected)
    with context:
        result = json.loads(api['realize'](json.dumps(c)))
    assert 'error' not in result, result.get('error')
    sections = result['trace']['sections']
    assert ''.join(s['label'] for s in sections)=='ABACA'
    assert [s['previous'] for s in sections]==[0,0,1,0,2]
    assert [s['phase'] for s in sections]==[2]*5
    assert len(calls)==5
    notes,bass,elapsed=[],[],0.
    for j, ((req,out),s) in enumerate(zip(calls,sections,strict=True)):
        join = out['join29']
        assert join['source']==out['sha256']==s['midiSHA256']
        assert join['before']==(req['continuation']['after'] or {}).get('digest')
        assert join['after']['digest']==api['fingerprint'](join['after']['body'])
        assert out['seed']==s['seed']
        if j:
            elapsed += join['pause_ms']/1000
        n = join['keep']
        limit = out['bass'][n] if n else out['length']
        bass.extend(elapsed+t for t in out['bass'][:n])
        issued = [[m,elapsed+on,elapsed+min(limit,off),tag] for m,on,off,tag in out['notes']
                  if not n or on<limit-.01]
        assert len(issued)==join['notes']
        notes.extend(issued)
        elapsed += limit
    assert (notes,bass,elapsed)==(result['notes'],result['bass'],result['length'])
    assert result['sha256']==api['fingerprint']([notes,bass,elapsed])
    assert result['join29']['after']==calls[-1][1]['join29']['after']
    return calls,result


def signature(out):
    join=out['join29']
    body=join['after']['body']
    return dict(seed=out['seed'],midi=out['sha256'],notes=digest(out['notes']),
                fingers=digest(body['physical']['rows']),clock=digest(body['physical']['tempo']),
                pause=join['pause_ms'],played=out['variation'][0]['played'],
                count=join['notes'],bass=digest(out['bass']))


def intervention(api,req,action):
    """Change the oldest A observation in both mirrors, leaving every hand untouched."""
    c=deepcopy(req)
    packet=c['continuation']['after']
    body=packet['body']
    assert packet['digest']==api['fingerprint'](body)
    logs=[body['form106'],body['strains']['heard']['A']]
    first,last=logs[0]['past']
    assert logs[0]['past']==logs[1]['past']
    altered={'remove':[last],'match':[last,last],'keep':[first,last]}[action]
    for log in logs:
        log['past']=deepcopy(altered)
    packet['digest']=api['fingerprint'](body)
    assert all(body[k]==v for k,v in req['continuation']['after']['body'].items()
               if k not in ('strains','form106'))
    assert body['form106']['past'][-1]==last
    out=json.loads(api['_read'](c,section=True))
    assert 'error' not in out, out.get('error')
    assert out['variation'][0]['previous']==len(altered)
    return out


def head(out):
    body=out['join29']['after']['body']
    at = body['starts'][-1]
    return [[f['tick']-at for f in body['physical']['rows'] if f['hand']=='R'
             and at+j*960<=f['tick']<at+(j+1)*960] for j in range(2)]


def survey(api,c,session):
    rows=[]
    for seed in range(73880,73900):
        calls,result=capture(api,dict(c,seed=seed))
        req,last=calls[-1]
        old=req['continuation']['after']['body']['form106']['past']
        assert old==[calls[i][1]['variation'][0]['played'] for i in (0,2)]
        control=signature(last)
        arms={}
        for variant in ('keep','remove','match'):
            arm = signature(intervention(api,req,variant))
            assert arm['seed']==control['seed']
            arms[variant]=[k for k,v in arm.items() if control[k]!=v]
        assert not arms['keep']
        row=dict(seed=seed,output=result['sha256'],prior=old,control=control,
                 ageChanges=arms,heads=[head(calls[j][1]) for j in (0,2,4)])
        rows.append(row)
        print(seed,old,[list(map(len,h)) for h in row['heads']],arms,flush=True)
        store(OUT/'survey.json',dict(session=session,resources=RESOURCES,
                                    bridge=api['bridgeSHA256'],rows=rows))


def exclusions(api, c):
    import pedal_improv
    def enabled(cfg,phase=2):
        return api['_Reprise'](cfg,cfg['form'],phase).enabled
    assert enabled(c) and not enabled(c,0)
    controls = [dict(instrument='organ'),dict(instrument='viol'),dict(passes=2),
        dict(florid=0),dict(style='courante'),dict(meter='3/2'),dict(silent=[1]),
        dict(hands=[[0,0,1,'solo']]),dict(light=[1]),dict(finish='end'),
        dict(form=dict(kind='binary',order=list('AABB'))),dict(continuation=dict(keep=69))]
    for change in controls:
        assert not enabled(dict(c,**change)),change
    token=pedal_improv.KEYBOARD.set(False)
    try:
        assert not enabled(c)
    finally:
        pedal_improv.KEYBOARD.reset(token)
    return len(controls)+2


def runtime(api, result):
    ctx=dict(instrument='harpsichord',seed=result['seed'],modules=api['modules'],
             readings={'Rondeau':result})
    subprocess.run(['node',HERE/'form_test.mjs','--play'],input=json.dumps(ctx),
                   text=True,cwd=ROOT,check=True)


def check_changed(req,old,trial):
    """Independent comparisons in physical ticks and on the emitted wire."""
    assert old['bass']==trial['bass'] and old['length']==trial['length']
    assert old['seed']==trial['seed']==req['seed']
    a,b=old['join29'],trial['join29']
    assert all(a[k]==b[k] for k in ('before','pause_ms','resolved','keep'))
    assert a['before']==req['continuation']['after']['digest']
    early,late=a['after']['body'],b['after']['body']
    assert early['physical']['tempo']==late['physical']['tempo']
    assert early['starts']==late['starts']
    start=early['starts'][-1]
    def owned(body,pred):
        return [f for f in body['physical']['rows'] if pred(f['tick']-start,f['hand'])]
    def fixed(t,h):
        return h=='L' or t<960 or t>=3840
    assert owned(early,fixed)==owned(late,fixed)
    def head(t,h):
        return h=='R' and 1920<=t<3840
    for x,y in zip(owned(early,head),owned(late,head),strict=True):
        assert dict(x,tick=y['tick'],end=y['end'])==y
    left=old['bass'][1]
    downbeat=old['bass'][2]
    after=old['bass'][3]
    pick=lambda r:[n for n in r['notes'] if left<=n[1]<downbeat]
    other=lambda r:[n for n in r['notes'] if n[1]<left or n[1]>=after]
    arrive=lambda r:[n for n in r['notes'] if downbeat<=n[1]<after]
    assert other(old)==other(trial)
    lag=0.
    for orig,fresh in zip(arrive(old),arrive(trial),strict=True):
        assert orig[0]==fresh[0] and orig[3]==fresh[3]
        lag=max(lag,abs(orig[1]-fresh[1]),abs(orig[2]-fresh[2]))
    assert lag<=.03 and len(pick(old))>len(pick(trial))
    return dict(pickupUpper=[len(pick(o))-1 for o in (old,trial)],arrivalMaxMs=round(lag*1000,4),
                fixedRows=len(owned(early,fixed)),tailNotes=sum(n[1]>=after for n in old['notes']),
                old=signature(old),new=signature(trial))


def trial(api,c,session):
    base=json.loads((OUT/'survey.json').read_bytes())
    assert len(base['rows'])==20
    rows=[]
    report=dict(session=session,resources=RESOURCES,bridge=api['bridgeSHA256'],
                surveySHA256=digest(base),controls=exclusions(api,c),rows=rows)
    for source in base['rows']:
        seed=source['seed']
        ctx={}
        calls,result=capture(api,dict(c,seed=seed),ctx)
        req,issued=calls[-1]
        old=ctx['base']
        assert signature(old)==source['control']
        assert [head(r) for r in (calls[0][1],calls[2][1],old)]==source['heads']
        assert source['prior']==req['continuation']['after']['body']['form106']['past']
        receipt=ctx['report']
        row=dict(seed=seed,history=receipt,changed=result['sha256']!=source['output'],
                 digest=result['sha256'],input=digest(req))
        assert row['changed']==bool(receipt.get('restated'))
        assert digest(old)==digest(issued) or row['changed']
        if receipt.get('asked'):
            # Withhold *only* A1's independently collected pulse cue.
            # Keep the entire request including both R106 observations,
            # complete hand, voice, traces, pulse and seed byte-identical.
            memo=deepcopy(ctx['memo'])
            memo.history[0]=memo.history[1]
            alternate=memo.read(req,4,api['_with_resolution'])
            assert alternate==old and row['input']==digest(req)
            row['cueControl']=signature(alternate)
        if row['changed']:
            row['witness']=check_changed(req,old,issued)
            assert result['trace']['sections'][-1]['reprise']==receipt
            # Restore the ordinary final call and recompute the full baseline
            # hash to detect any change to the first four issued sections.
            n=result['trace']['sections'][-1]['first']
            begin=result['bass'][n]
            prefix=[note for note in result['notes'] if note[1]<begin]
            wire=prefix+[[m,begin+on,begin+off,tag] for m,on,off,tag in old['notes']]
            assert api['fingerprint']([wire,result['bass'],result['length']])==source['output']
            runtime(api,result)
        if ctx['declined']:
            row['declinedProposal']=signature(ctx['declined'])
        rows.append(row)
        print(seed,receipt,row['changed'],flush=True)
        store(OUT/'trial.json',report)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--trial',action='store_true')
    args=cli.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    (trial if args.trial else survey)(*mount(args.trial))
