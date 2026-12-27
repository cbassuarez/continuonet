"""Re-read the frozen export like a renderer, checking schedule and options in seconds."""
from collections import Counter
from math import isclose
from pathlib import Path
import json,sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import panel


def main():
    expected=json.loads((panel.HERE/'summary.json').read_text())
    path=panel.OUT/'panel.json'
    assert panel.sha(path)==expected['panel']
    data=json.loads(path.read_text())
    assert data['checkpoint']==panel.start()==expected['checkpoint']
    wanted={(split,name,cfg['seed'],cfg['school'],i):(cfg,sha,source)
            for split,name,cfg,i,sha,source in panel.selected()}
    seen=set()
    ok=Counter()
    for c in data['cases']:
        p,q=c['plain'],c['turn']
        i=c['event']
        cfg,digest,source=wanted.pop((c['split'],c['name'],c['seed'],c['school'],i))
        assert cfg==c['cfg'] and digest==q['sha'] and (not source or source==p['sha'])
        assert p['bass']==q['bass'] and p['length']==q['length']
        token=(q['length'],tuple(map(tuple,q['notes'])))
        assert token not in seen
        seen.add(token)
        for t,hands in ((p,[0]),(q,[0,1,1])):
            assert len(t['tracks'])==len(t['notes'])
            assert [t['tracks'][j] for j in t['left']]==hands
            assert t['tracks'][t['next']]==0
            assert t['notes'][t['next']][1]==t['bass'][i+1]
            assert t['notes'][t['left'][0]][1]==t['bass'][i]
        def rest(t):
            return [(n,t['tracks'][j]) for j,n in enumerate(t['notes']) if j not in t['left']]
        assert rest(p)==rest(q)
        principal=p['notes'][p['left'][0]]
        one,neighbor,back=[q['notes'][j] for j in q['left']]
        assert one[0]==back[0]==principal[0]>neighbor[0]
        assert one[1]==principal[1] and one[2]<neighbor[1]<neighbor[2]<back[1]<back[2]==principal[2]
        assert q['sha']==c['options'][0]['sha']
        for ms,o in zip(panel.STEPS,c['options'],strict=True):
            delta=(back[2]-o['end'])*1000
            sustain=o['end']-back[1]
            share=sustain/(principal[2]-principal[1])
            assert o['ms']==ms and isclose(delta,o['actual_ms'],abs_tol=1e-8) and abs(delta-ms)<0.5
            assert isclose(sustain*1000,o['sustain_ms']) and isclose(share,o['share'])
            assert o['ok']==(sustain>=.310 and share>=.55)==('sha' in o)==(o['reason'] is None)
            if o['ok']:
                ok[c['split'],ms]+=1
    assert len(seen)==70 and len(wanted)==4
    assert {'-'.join(map(str,key)) for key in wanted}=={r['id'] for r in expected['skipped']}
    for split,t in expected['parts'].items():
        assert {str(ms):ok[split,ms] for ms in panel.STEPS}==t['eligible']
    print(len(seen),'pairs,',sum(ok.values()),'legal options including uncut turns')


if __name__=='__main__':
    main()
