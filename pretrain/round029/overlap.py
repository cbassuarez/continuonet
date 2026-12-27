"""Post-hoc sounding durations, preserving zeroes and failures at every written return."""
from pathlib import Path
from hashlib import sha256
import os,sys,json
from collections import Counter
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from round028.overlap import longest,check_boundaries
player=Path(sys.argv[1]).resolve()
os.chdir(player)
sys.path.insert(0,str(player))
import reader,keyaudit
from r029 import join29 as j


def measure(p,keep):
    part,_,_=j.portion(p,reader.verified29(p),keep)
    notes=[(r['tick'],r['end'],r['pitch'],r['track']) for r in part['rows']]
    clock=keyaudit.clock(part['tempo'])
    (i,target),=j.sevenths(p,keep).items()
    a,b=p['structure'][i:i+2]
    src,dst=a['voicing'],b['voicing']
    t,u,z=(round(960*k) for k in (a['t'],b['t'],b['t']+b['d']))
    held=[(s,v,k) for s,v,k,h in notes if h==2 and k in set(src)&set(dst) and s<u<v]
    before=[(s,v,k) for s,v,k,h in notes if h==2 and s<u and t<v]
    after=[(s,v,k) for s,v,k,h in notes if h==2 and s<z and u<v]
    valid=True
    try:
        j.complete(p,{i:target},part['rows'])
    except ValueError:
        valid=False
    ms=[0,0]
    if valid:
        key,=held
        ms=[round(longest(notes,l,r,q,w,key,clock)/960000,5)
            for l,r,q,w in [(t,u,src,a['b']),(u,z,dst,b['b'])]]
    def detail(group,base):
        return dict(contacts=len(group),fresh=sum(s>=base for s,v,k in group),
                    attacks=len({s for s,v,k in group if s>=base}))
    return dict(seed=p['seed'],midi=p['round024']['sha256'],degree=target['degree'],
        before=detail(before,t),after=detail(after,u),start=round(clock(t)/960000000,4),
        landing=round(clock(u)/960000000,4),source=src,destination=dst,
        extra_left=sum(1 for s,v,k,h in notes if h==1 and s<z and v>t),
        valid=valid,ms=ms,chord80=min(ms)>=80)


def count(rows):
    def summarize(k):
        a=[t[k] for t in rows]
        return dict(n=len(a),clean=sum(w['valid'] for w in a),ms80=sum(w['chord80'] for w in a),
            before=sum(w['before']['contacts'] for w in a),after=sum(w['after']['contacts'] for w in a),
            active_before=sum(w['before']['contacts']>3 for w in a),active_after=sum(w['after']['contacts']>3 for w in a),
            extra_left=sum(w['extra_left'] for w in a))
    return dict(baseline=summarize('baseline'),joined=summarize('joined'),
                losses80=[r['joined']['seed'] for r in rows if r['baseline']['chord80'] and not r['joined']['chord80']],
                gains80=[r['joined']['seed'] for r in rows if not r['baseline']['chord80'] and r['joined']['chord80']])


def read(name):return json.loads((HERE/(name+'.json')).read_bytes())


def main():
    check_boundaries()
    results={}
    for source,out in [('frozen','chains'),('confirm','confirm-results'),('verify','verify-results')]:
        rows=[]
        panel=read(out)
        for spec,obs in zip(read(source)['cases'],panel['rows'],strict=True):
            if spec['name'] not in ('major','minor'):continue
            token=None
            for k,job in enumerate(spec['jobs']):
                keep=spec['width'] if k<2 else None
                original=reader.chains(**job)
                p=reader.chains(**job,continuation=dict(after=token,keep=keep))
                token=p['round024']['join29']['after']
                baseline=measure(original,keep)
                chosen=measure(p,keep)
                assert baseline['midi']==obs['baseline'][k]['sha']
                assert chosen['midi']==obs['planned'][k]['sha'] and chosen['valid']
                rows.append(dict(board=job['instrument'],design=obs['index'],part=k,baseline=baseline,joined=chosen))
        results[source]=dict(summary=count(rows),rows=rows)
        print(source,results[source]['summary'],flush=True)
    book=read('takes')
    for k,case in book['cases'].items():
        if k.startswith('continued-'):
            for stage in case['parts']:
                row,=[r['joined'] for r in results['frozen']['rows'] if r['joined']['seed']==stage['seed']]
                assert row['midi']==stage['source'] and abs(row['landing']+stage['start']-stage['arrival'])<.0001
    data=dict(archive=sha256(player.with_suffix('.zip').read_bytes()).hexdigest(),results=results)
    (HERE/'overlap.json').write_text(json.dumps(data,indent=1,default=lambda v:v.item())+'\n')
if __name__=='__main__':main()
