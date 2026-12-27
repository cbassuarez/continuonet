"""Read call frames after or before decisions without changing their inputs, outputs or state."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import screen as s

def trace(cfg,style):
    import voice14,voice15,legacy06,priority_runtime
    frames=[]
    def watch(f,event,returned):
        code=f.f_code
        if event=='call':
            if code is legacy06.perform.__code__:
                frames.append(dict(stage='solve'))
            if code is priority_runtime.remember.__code__:
                loc=f.f_locals
                if d:=loc['detail']:
                    frames.append(dict(stage='vote',slot=d['slot'],head=d['head'],tilt=d['tilt'],chosen=loc['decision'][0]))
        if event!='return':return
        if code is voice14.Player.decide14.__code__:
            l=f.f_locals
            if l['head'] in (1,2):
                frames.append(dict(stage='draw',slot=l['i'],head=l['head'],noise=l['noise'],logits=l['logits'],chosen=l['k']))
        elif code is voice15.Player.segment.__code__:
            l=f.f_locals
            frames.append(dict(stage='committed',slot=l['i'],trial=l['trial'],reasons=l['reject']))
    try:
        sys.setprofile(watch)
        p=s.reader.chains(**cfg,style=style)
    finally:
        sys.setprofile(None)
    return dict(sha=s.sha(s.reader.verified50(p)),steps=frames)

if __name__=='__main__':
    assert s.sha(s.PLAYER.with_suffix('.zip').read_bytes())==s.ZIP
    s.start()
    for seed in [50115,50117]:
        r=json.loads((s.OUT/f'1-6-{seed}.json').read_bytes())
        traces=[]
        for key in ['a','b']:
            t=trace(r['cfg'],r[key]['style'])
            assert t['sha']==r[key]['sha']
            traces.append(t)
        (s.OUT/f'trace-{seed}.json').write_text(s.dump(traces)+'\n')
        for a,b in zip(*[z['steps'] for z in traces]):
            if s.dump(a)!=s.dump(b) and (a.get('chosen')!=b.get('chosen') or a['stage']!=b['stage']):
                print(seed,a,b)
                break
        for t in traces:
            print(seed,[z for z in t['steps'] if z['stage']=='committed' and z['trial']>0])
