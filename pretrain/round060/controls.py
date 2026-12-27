"""Research ablations outside the reader. Keep the same requests and noise."""
from pathlib import Path
from statistics import median
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from round054.regression import capture as audit
from round024.takes import reading
L=D.parents[1]/'local'/D.name
spec=audit.read(D/'candidate.json')
player=L/spec['source']
audit.check(player,'060',spec['after_sha256'])
import reader,keyaudit,substitution15
from r060 import motion60
from r029 import join29
from r044 import back44
from r055 import guard55
from r059 import free59
from r054 import flow54
base=audit.read(L/('takes-'+player.name)/'source.json')['takes']
span=motion60.ranges
g=motion60.gap
def measure(label,kind):
    config=base['source-r060-'+kind]['config']
    motion60.ranges=(lambda *args:[]) if label=='clockOnly' else span
    motion60.gap=free59.gap=(lambda *a:g(*a[:-1],[])) if label=='noHistory' else g
    motion60.interval.cache_clear()
    r=reader.chains(**config)
    doc=reader.performance(r)
    ns,tempo,ppq=dec=keyaudit.decode(reader.verified60(r))
    rows=r['fingering']['assignments']
    assert keyaudit.scan(*dec)['passed'] and substitution15.verify(*dec,rows)
    assert sorted((n['tick'],n['end'],n['pitch'],n['track']) for n in rows)==ns
    assert all(back44.physical(r,m)for m in back44.motions(r))
    holds=join29.sevenths(r,None)
    join29.complete(r,holds,rows)
    info=r['round024']['performance54']
    if label=='whole':
        assert doc['midi']==audit.read(D/'takes.json')['cases']['source-r060-'+kind]['sha256']
    result=dict(midi=doc['midi'],status=info['status'],attempts=info['attempts'])
    if not info.get('roll'):return result,None
    time=keyaudit.clock(tempo)
    cells=[];trajectory=[]
    for v,s in zip(r['voicelines'],r['structure'],strict=True):
        f=v.get('flow54')
        if not f:continue
        notes=f['pitches'];ticks=f['times']
        assert [(a,m) for a,u,m,h in ns if h==2 and round(s['t']*ppq)<=a<round((s['t']+s['d'])*ppq)]==list(zip(ticks,notes))
        at=[time(a)/(ppq*1000) for a in ticks]
        trajectory.extend(at)
        cells.append(dict(strikes=len(notes),semitones=max(notes)-min(notes),gate=f['gate'],distinct=len(set(notes)),
             widened=f['expanded'],bassMs=round(time(round(s['t']*ppq))/(ppq*1000),2),
             echo4=round(sum(t==v for t,v in zip(notes,notes[4:]))/(len(notes)-4),4)))
    dt=[b-a for a,b in zip(trajectory,trajectory[1:])]
    result.update(cells=cells,attacks=len(trajectory),median=round(median(dt),2),
        first=round(dt[0],3),last=round(trajectory[-1],2),
        diffMs=round(median(abs(b-a) for a,b in zip(dt,dt[1:])),3))
    return result,dict(reading(r),rounds=config['passes'])
out={};samples={}
for kind in ['wave','circle']:
    out[kind]={};samples[kind]={}
    for label in ['clockOnly','noHistory','whole']:
        q,a=measure(label,kind)
        out[kind][label]=q
        samples[kind][label]=a
        print(kind,label,q['status'],q.get('median'),q.get('attacks'),[s['semitones']for s in q.get('cells',[])],flush=True)
    on,off=out[kind]['whole'],out[kind]['noHistory']
    assert on['midi']!=off['midi'] and on['first']==off['first']
    for a,b in zip(samples[kind]['whole']['notes'],samples[kind]['noHistory']['notes']):
        if a[:2]!=b[:2]:
            out[kind]['firstDivergenceMs']=round((a[1]-b[1])*1000,4)
            break
    if kind=='wave':
        assert all(v['widened'] for v in on['cells'])
        assert all(not v['widened'] for v in out[kind]['clockOnly']['cells'])
(L/'controls.json').write_bytes(audit.jsonbytes(samples))
(D/'controls.json').write_text(json.dumps(out,indent=1)+'\n')
