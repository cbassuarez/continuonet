"""Check the optional orientation through the prepared and emitted hands."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from bass_orientation import BASE,take,preview,form_test
from balance_returns import digest

EXPECTED='87fa40fc3c2efcc706b55182e6f33698279e3058cad8118235fd4f5e22c97147'


def hashes(files):
    return digest({k:sha256(v).hexdigest() for k,v in files.items() if k!='checkpoint.json'})


def mutations(module,parent,child,n,wanted):
    assert module.check(parent,child,n,wanted)
    boundary=parent['structure'][n]['t']*960
    tests={}
    for key in ('seed','registration','tempo','grip','bassFinger','laterFinger','onset','outside','transfer'):
        copy=deepcopy(child)
        hand=copy['fingering']['assignments']
        if key in ('seed','registration'):copy[key]=None
        if key=='tempo':copy['trajectory'][1]['mpb']+=1
        if key=='grip':copy['structure'][n]['voicing']=wanted[0]
        if key=='bassFinger':next(a for a in hand if a['hand']=='L')['finger']=0
        if key=='laterFinger':next(a for a in hand if a['hand']=='R' and a['tick']>=boundary)['finger']=0
        if key=='transfer':next(a for a in hand if a['hand']=='R' and a['tick']>=boundary)['transfer']=True
        if key=='onset':next(a for a in copy['actions'] if a['event']>=n)['on']+=1/960
        if key=='outside':next(a for a in copy['actions'] if a['hand']=='R')['m']+=1
        tests[key]=not module.check(parent,copy,n,wanted)
    assert all(tests.values()),tests
    return tests


def describe(row,at):
    keys=[f for f in row['hand'] if f['hand']=='R' and f['tick']<at]
    end=[f for f in row['hand'] if f['hand']=='L' or f['tick']>=at]
    return dict(midi=row['sha256'],verified=row['verified'],figures=row['figures'],
                bassAndExit=digest(end),times=digest(row['clock']),grips=row['grips'][:6],
                upper=len(keys),counts={k:sum(f['pitch']==k for f in keys) for k in (57,62,65,69)})


def main():
    assert __debug__ and preview.ANCHOR_BASS
    with patch.object(preview,'ANCHOR_BASS',False):
        parent,_=preview.snapshot()
    assert hashes(parent)==EXPECTED
    files,meta=preview.snapshot()
    with patch.object(preview,'snapshot',return_value=(files,meta)):
        api=form_test.bridge()
    proof=json.loads((BASE/'register/orientation_anchor.json').read_bytes())
    reader=api['reader']
    an=api['bass_anchor']
    rows=[]
    for amount in (0,25,50,75,100):
        baseline=json.loads((BASE/f'listen/65445/pedal-{amount}.json').read_bytes())
        cfg=baseline['config']
        with patch.object(reader,'chains',reader.chains.__wrapped__):
            before=take(api,cfg,0)
        assert before['sha256']==baseline['fresh']['bridge']['sha256']
        with patch.object(an,'check',wraps=an.check) as audit:
            after=take(api,cfg,0)
        changed=before!=after
        assert changed==audit.called==(amount in (75,100))
        left,right=describe(before,19200),describe(after,19200)
        assert left['times']==right['times'] and left['bassAndExit']==right['bassAndExit']
        row=dict(amount=amount,before=left,after=right)
        if changed:
            assert after['sha256']==proof['rows'][str(amount)]['4']['sha256']
            x,y,n,wanted=audit.call_args.args
            row['mutations']=mutations(an,x,y,n,wanted)
            row['predictedExposure']=an.exposure(x,x['structure'][n-1]['t'],57)*.025
            with patch.object(an,'check',return_value=False):
                assert take(api,cfg,0)==before
            for error in (ValueError,AssertionError,IndexError,KeyError,RuntimeError):
                with patch.object(an,'request',side_effect=error) as refuse:
                    assert take(api,cfg,0)==before and refuse.called
            row['withdrawals']=6
        print(amount,left['upper'],right['upper'],right['midi'][:12],flush=True)
        rows.append(row)
    for ext in (dict(instrument='organ'),dict(instrument='viol'),dict(silent=[1]),dict(light=[0]),
                dict(hands=[[0,0,1,'bare']]),dict(florid=0),dict(passes=2)):
        body=json.dumps(dict(cfg,**ext))
        with patch.object(reader,'chains',reader.chains.__wrapped__):
            reference=api['realize'](body)
        with patch.object(an,'request',side_effect=ValueError('inactive')) as probe:
            assert api['realize'](body)==reference and not probe.called
        assert 'error' not in json.loads(reference),ext
        print('unchanged',ext,flush=True)
    out=BASE/'oriented'
    out.mkdir(exist_ok=True)
    (out/'checks.json').write_text(json.dumps(dict(session=meta['session'],parent=EXPECTED,
          resources=hashes(files),policy=sha256(files['practice/bass_anchor.py']).hexdigest(),
          cases=rows,bypass=7),indent=1)+'\n')


if __name__=='__main__':main()
