"""Identify the binding physical condition. Longer test budgets are measurement only."""
from pathlib import Path
import sys,json,gzip
from unittest.mock import patch
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from check129 import generate,L,run

def errors(tag):
    return json.loads(gzip.decompress((L/f'129-{tag}.json.gz').read_bytes()))['jobs']

def diagnose(v,tag):
    run.init(v)
    from r029 import join29
    from r029.contact import contact29 as hand
    import reader,keyaudit
    failed=errors(tag)
    native=hand.solve
    def see(p,s,max_ms=80):
        answer=native(p,s,max_ms)
        if not p or answer:return answer
        if not keyaudit.scan(*hand._input(s))['passed']:issues.append(dict(source=False));return answer
        result={}
        for name in ('R','L'):
            h=hand._hand(p,s,name,1100,shortest=True)
            result[name]=h[0]if h else None
        proof=native(p,s,1100)
        result['t']=proof['pause_ms']if proof else None
        result['out']=[(n['pitch'],n['end']-p['cut'],n['finger'],n['hand'])for n in p['rows']if n['end']>p['cut']-220]
        result['in']=[(n['pitch'],n['tick'],n['finger'],n['hand'])for n in s['rows']if n['tick']<240]
        issues.append(result)
        return answer
    out={}
    for ident,a,b in generate(tag):
        if 'failed'not in failed[ident]:continue
        prior=reader.chains(**a)
        b=dict(b,continuation=dict(after=prior['round024']['join29']['after'],keep=None))
        issues=[]
        with patch.object(hand,'solve',see):
            try:reader.chains(**b)
            except ValueError:pass
            else:raise AssertionError('Unexpected success')
        out[ident]=issues
        print(ident,[(item.get('R'),item.get('L'),item.get('t'))for item in issues[:5]],flush=True)
    (L/f'why-{tag}.json').write_text(json.dumps(out,indent=1)+'\n')

if __name__=='__main__':diagnose('129',sys.argv[1])
