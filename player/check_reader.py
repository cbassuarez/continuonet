"""Small local smoke tests of the unpacked candidate. No source scores required."""
from pathlib import Path
from itertools import combinations
import hashlib,json
from reader import realize
from assess10 import encode
from assess15 import audit
from sequences import recognize
from figures import read

short=dict(text='53 6 53 54 5#3 53',bass='D3 F3 G3 A2 A2 D3',key='Dm',bpm=58,seed=1110)
ground=dict(text='C3:53*2 B2:6 | A2:6 B2:6 G2:7',key='C',passes=5,finish='C3:53*3',instrument='organ',seed=32,bpm=83)
alternating=dict(text='- 6 - 6 - 6 7 -',bass='C3 B2 D3 C3 E3 D3 G2 C3',meter=4,bpm=74,seed=21503)
sixths=dict(text='6 6 6 6 6 53',bass='G3 F3 E3 D3 C3 G2',seed=419,bpm=70)
ninths=dict(text='C3:53 D3:9-8*2 E3:9-8*2 F3:9-8*2 G3:7 C3:53*2',key='C',bpm=113,seed=38153,instrument='organ')
sevenths=dict(text='G2:53 C3:7-6*2 B2:7-6*2 A2:7-6*2 G2:7-6*2 D3:7 G2:53*2',key='G',bpm=105,seed=38152)
inner=dict(text='C3:53*2 A2:6*2 | D3:6*2 B2:6*2 | C3:53*2 F2:53*2 | G2:7*2 C3:53*2',key='C',meter=4,bpm=74,seed=21307)
def check(cfg):
    p=realize(**cfg)
    stats=audit(p,p['right'])['stats']
    assert p['temperament']['reference_hz']==415
    assert not p['counterpoint']['parallels'] and not p['counterpoint']['unprepared']
    assert not any(stats[k] for k in ('missing','hard','cadential_gaps','under_145ms','reset_under_48ms','no_fingering'))
    previous=None;hands=[];line=();examples=0
    if cfg==ninths:
        assert p['voicelines'][0]['reader']['through']==6
        for k in (1,3,5):
            s=p['structure'][k]
            a=s['t'];b=a+s['d']
            assert any(n['hand']=='R' and n['on']<a<n['end'] and n['m']>=s['b']+13 and
                    any(r['hand']=='R'and r['on']==b and r['m']==s['b']+12*(int((n['m']-s['b'])//12)) and
                        n['m']-r['m'] in (1,2)for r in p['actions'])for n in p['actions'])
    ids={}
    for j,r in enumerate(p['voicelines']):
        evidence=r['reader'];t=evidence['texture']
        assert previous==evidence['prior']
        assert t['heard_lead']in t['heard']and t['line']
        assert tuple(t['historical']['previous'])==line
        line=tuple(t['line']);examples+=int('period' in t)
        now={0:p['structure'][j]['b']}|{part:m for m,part in t['voices']}
        assert len(now)==len(t['heard'])+1 and now[t['carrier']]==t['heard_lead']
        for x,y in combinations(ids.keys()&now.keys(),2):
            m,n=ids[x],ids[y];v,w=now[x],now[y]
            if m>n:m,n,v,w=n,m,w,v
            assert not ((v-m)*(w-n)>0 and (n-m)%12==(w-v)%12 and (n-m)%12 in (0,7)),(j,x,y)
        ids=now
        previous=evidence['heard'];hands.append(len(t['heard']))
        if not evidence['span']:assert evidence['through']==min(j+1,len(p['structure'])-1)
    return dict(period_lines=examples,steps=len(hands),notes=len(p['actions']),voices=sorted(set(hands)),
                midi=hashlib.sha256(encode(p)).hexdigest())
def suite():
    cases={name:check(c)for name,c in (('six figures',short),('alternating',alternating),
                                      ('sixths',sixths),('organ ground',ground),('inner',inner),
                                      ('rising ninths',ninths),('sevenths',sevenths))}
    assert sum(case['period_lines'] for case in cases.values())>0
    assert cases['six figures']==check(short)
    return cases

if __name__=='__main__':
    assert __debug__
    meta=json.loads(Path('checkpoint.json').read_text())
    assert all(hashlib.sha256(Path(name).read_bytes()).hexdigest()==value for name,value in meta['weights'].items())
    assert recognize(read('C3:5-6 D3:5-6 E3:5-6 G2:7')['slots'])[0].period==2
    cases=suite()
    if 'inference_checks' in meta:assert cases==meta['inference_checks']
    print(json.dumps(cases,indent=1))
