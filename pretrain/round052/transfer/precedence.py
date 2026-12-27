"""Post-hoc controls at R051's natural first rise. Do explicit overrides keep precedence?"""
from pathlib import Path
from collections import Counter
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from test52 import BASE,ZIP,SOURCE,LOCAL,DATA,HERE,sha,fp,encode,sites,records,jobs,compare
from read52 import init,attempt,check


def controls(archive):
    player=LOCAL/archive
    raw=json.loads((DATA/(player.name+'-explicit.json')).read_bytes())
    assert raw['driver']==sha(Path(__file__).read_bytes())
    return raw['cases']


def collect(name=BASE,pin=ZIP):
    player=LOCAL/name
    check(player.with_suffix('.zip'),pin)
    src,capture=records()
    assert capture==SOURCE
    init(player)
    outcomes=[]
    for (i,j,d),s in zip(jobs(),src,strict=True):
        if j['cfg']['instrument']!='harpsichord' or not sites(s['plain']):continue
        event=sites(s['plain'])[0]
        for mode in ('rise','even','off'):
            stroke=dict(mode=mode,event=event)
            response=attempt(j['cfg'],stroke)
            outcomes.append(dict(index=i,stroke=stroke,response=response))
            print(name,i,event,mode,response['status'],flush=True)
    assert len(outcomes)==15
    out=encode(dict(driver=sha(Path(__file__).read_bytes()),archive=pin,cases=outcomes))
    path=DATA/(player.name+'-explicit.json')
    if path.exists():assert path.read_bytes()==out
    else:path.write_bytes(out)


def report(name,pin):
    base,h=records()
    trial,t=records(name,pin)
    matrix=[]
    for a,b in zip(controls(BASE),controls(name),strict=True):
        i=a['index']
        assert i==b['index'] and a['stroke']==b['stroke']
        mode=a['stroke']['mode']
        _,j,d=jobs()[i]
        row=compare(i,j,d,a['response'],b['response'],mode)
        row.update(requested=a['stroke']['event'],automatic_would_play=bool(trial[i]['plain'].get('log')),
                source_midi=base[i]['plain']['midi'],ordinary_new=trial[i]['plain']['midi'])
        if 'rows' in b['response'] and b['response']['log']['reference']!=row['source_midi']:
            row['issues'].append('wrong reference')
        if mode=='off' and row['source_midi']!=row['midi']:
            row['issues'].append('off did not reproduce R051')
        matrix.append(row)
    doc=dict(primary=h,comparison=t,driver=sha(Path(__file__).read_bytes()),
        outcomes={k:Counter(row['new'] for row in matrix if row['control']==k) for k in ('rise','even','off')},
        issues=[r for r in matrix if r['issues']],checks=matrix)
    print('post hoc controls',doc['outcomes'],'issues',len(doc['issues']))
    (HERE/'precedence.json').write_text(json.dumps(doc,indent=1)+'\n')


if __name__=='__main__':
    collect(*sys.argv[1:])
    if len(sys.argv)>1:report(*sys.argv[1:])
