"""Fork only the finger ranking within the frozen whole-score plan."""
from pathlib import Path
from unittest.mock import patch
from contextlib import nullcontext
from hashlib import sha256
import os,sys,json,time
D=Path(__file__).resolve().parent
P=D.parent
L=D.parents[2]/'local/round045/precision'
player=L.parent/'player-6dd3c984d187'
def sha(b):return sha256(b).hexdigest()
def read(path,pin=None):
    raw=path.read_bytes()
    if pin:assert sha(raw)==pin
    return json.loads(raw)
assert __debug__ and sys.dont_write_bytecode
controls=read(P/'transfer-control.json','f1f47fb38ab18522f942ee30170d3bf38069966070e55fdb92c5110abb63055f')
jobs=read(P/'transfer/panel.json','237ef914a242e03dd0e10af63d65736d3aa4b5096baaa2a4aced9facde591902')
assert sha(player.with_suffix('.zip').read_bytes())==controls['archive']
manifest=read(player/'r045/manifest.json')
for name,h in manifest['files'].items():assert sha((player/name).read_bytes())==h
os.chdir(player)
sys.path.insert(0,str(player))
import reader,keyaudit,substitution15,numpy as np
from r045 import turn45 as t,fingers45 as f
from r024.ledger24 import fingerprint
from r038.answer38 import ticks
assert (player/'r045/hand45.json').read_bytes()==(L/'fp32.json').read_bytes()
arms=['fp32','fp16','w8','g8','w8g8','w8g8_plain','w4g4']
models={a:f.unpack(read(L/(a+'.json'),read(L/(a+'-report.json'))['sha256'])) for a in arms}
models['master']=tuple(np.load(L/'fp32.npz').values())
def brief(p):
    data=reader.verified45(p)
    raw=keyaudit.decode(data)
    rows=p['fingering']['assignments']
    assert keyaudit.scan(*raw)['passed'] and substitution15.verify(*raw,rows)
    trace=p['round024']
    assert trace['sha256']==sha(data)
    return dict(midi=trace['sha256'],hands=fingerprint(rows),proposal=trace.get('turn45'),physical=len(rows))
def serial(a):return json.loads(json.dumps(a,default=lambda x:x.item()))
def once(ref):
    idx=ref['index']
    trials=[]
    native=t.plan
    choices=f.choices
    def capture(base,p):
        before=brief(p)
        result={}
        for name in ['fp32','master']+arms[1:]:
            probes=[]
            def order(notes,*args):
                paths=list(choices(notes,*args))
                probes.append((notes,paths))
                yield from paths
            with patch.object(f,'choices',order), (nullcontext() if name=='fp32' else patch.object(f,'model',lambda:models[name])):
                q=native(base,p)
            if name=='fp32':original=q
            value=brief(q)
            offer=value.get('proposal')
            if offer:
                notes=serial(offer['notes'])
                paths=next(paths for ns,paths in reversed(probes) if serial(ns)==notes)
                assert tuple(offer['fingers'])==paths[offer['choice']]
                value.update(first=paths[0],rank=offer['choice'],fingers=offer['fingers'])
            else:value.update(first=None,rank=None,fingers=None)
            value.update(all_first=[p[0] for _,p in probes])
            value.pop('proposal')
            result[name]=value
            assert brief(p)==before
        trials.append((original,serial(result),serial(before)))
        return original
    with patch.object(t,'plan',capture):p=reader.chains(**jobs[idx]['cfg'])
    assert serial(brief(p))==ref['final']
    assert len(trials)==ref['attempts']
    same=[(r,b) for q,r,b in trials if serial(brief(q))==ref['final']]
    if not same:
        assert not ref['final']['proposal']
        return dict(index=idx,attempts=len(trials),unchanged=True)
    result,before=same[-1]
    assert before==ref['selected']['reference']
    return dict(index=idx,attempts=len(trials),arms=result)

def main():
    start=time.perf_counter()
    changed=[once(x) for x in controls['changes']]
    assert len(changed)==8
    ctrl=(L.parent/'transfer-control.jsonl').read_bytes()
    assert sha(ctrl)==controls['source']
    row=json.loads(ctrl.splitlines()[0])
    assert not row['final']['proposal']
    unchanged=once(row)
    if 'arms' in unchanged:assert all(a['midi']==row['final']['midi'] and a['hands']==row['final']['hands'] for a in unchanged['arms'].values())
    summary={}
    for name in models:
        def total(fn):return sum(fn(r['arms'][name],r['arms']['fp32']) for r in changed)
        summary[name]=dict(first_equal=total(lambda a,b:a['first']==b['first']),
             first_success=total(lambda a,b:a['rank']==0),all_first_equal=total(lambda a,b:a['all_first']==b['all_first']),
             hand_equal=total(lambda a,b:a['hands']==b['hands']),midi_equal=total(lambda a,b:a['midi']==b['midi']))
    print(summary)
    report=dict(source=sha(Path(__file__).read_bytes()),archive=controls['archive'],seconds=time.perf_counter()-start,
                summary=summary,rows=changed,unchanged=unchanged)
    (D/'replay.json').write_text(json.dumps(report,indent=1)+'\n')
if __name__=='__main__':main()
