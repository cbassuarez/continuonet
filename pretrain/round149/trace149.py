"""Count dropped internal sevenths from the first performance to the final release."""
from pathlib import Path
import sys,json,gzip
from unittest.mock import patch
from collections import Counter
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'/D.name
sys.path.insert(0,str(P/'round143'))
from retained143 import jobs,read,digest,run

def trace(v,tag):
    past=read(v,tag)
    spec=run.init(v)
    import reader,keyaudit
    from r144 import entire144 as outer
    from r143 import interior143
    from r028 import ground28
    from r043 import rehearse43
    native=outer.check,ground28.prove
    def check(first,trial,i):
        try:out=native[0](first,trial,i)
        except ValueError as e:
            log['checks'].append(str(e)[:100])
            raise
        log['checks'].append('pass')
        return out
    def prove(a,b,start,*args,**kw):
        try:return native[1](a,b,start,*args,**kw)
        except ValueError as e:
            def notes(p):
                return {(round(n['on']*960),n['m'],n['kind']):round(n['end']*960)
                        for n in p['actions']if n['hand']=='R'and round(n['on']*960)<start}
            x,y=notes(a),notes(b)
            z=[(*k,x.get(k),y.get(k))for k in sorted(set(x)|set(y))if x.get(k)!=y.get(k)]
            log['reasons'].append(dict(stage=str(e)[:100],boundary=start,prev=z))
            raise
    rows={}
    with patch.object(outer,'check',check),patch.object(ground28,'prove',prove):
        for n,c,w in jobs(tag):
            if past[n]['actual']and not past[n]['log']:continue
            log=rows[n]=dict(checks=[],reasons=[])
            p=reader.chains(**c)
            assert digest(keyaudit.decode(reader.verified24(p))[0])==past[n]['keys']
            j=w[0];a,b=p['structure'][j-1:j+1]
            cad=[(x['kind'],x['level'])for x in p['cadential']['cadences']if x['arrival']==j]
            rec=p['round024']
            fixed=set(rec['allocation']['fixed'])
            log.update(cadence=cad,degree=past[n]['degree'],meter=p['meter'],
                       parent=past[n]['midi'],decisions=[a['voicing'],b['voicing']],
                       next=(p['structure'][j+1]['b']-b['b'])%12,
                       gestures=past[n]['gestures'],faults=past[n]['faults'])
            if not log['checks']:
                status='other'
                if ('half','internal')not in cad:status='not half'
                elif fixed&{j-1,j}:status='fixed'
                elif b['beat']!=0:status='offset'
                elif rec.get('details',{}).get('approaches'):status='planned'
                elif not list(interior143.target(p,fixed)):status='excluded'
                log['checks'].append(status)
            if len(rows)%20==0:print(v,tag,len(rows),flush=True)
    L.mkdir(exist_ok=True,parents=True)
    run.write(L/f'{v}-{tag}.json.gz',dict(source=spec['after_sha256'],rows=rows))
    print(tag,Counter(y['checks'][-1]for y in rows.values()),flush=True)
    print(Counter('pitch'if None in (a,b)else 'crosses' if max(a,b)>z['boundary'] else 'earlier'
                  for x in rows.values()for z in x['reasons'] for _,m,k,a,b in z['prev']),flush=True)

if __name__=='__main__':trace(*sys.argv[1:])
