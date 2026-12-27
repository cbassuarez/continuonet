"""Separate a changed earlier player decision from later bass motion. No training."""
from pathlib import Path
from collections import Counter
import json,sys
from unittest.mock import patch
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D.parent/'round143')]
from retained143 import run,L,jobs,read,digest
def capture(v,tag):
    recorded=read(v,tag)
    spec=run.init(v)
    from r144 import entire144
    from r028 import ground28
    import reader,keyaudit
    original=entire144.check,ground28.prove
    rows={}
    def check(first,trial,i):
        try:z=original[0](first,trial,i)
        except ValueError as e:
            data['end']=str(e)[:85]
            raise
        data['end']='pass'
        return z
    def prove(base,trial,start,*args,**kw):
        try:return original[1](base,trial,start,*args,**kw)
        except ValueError as e:
            head=lambda p:[r for r in p['actions']if r['hand']=='R'and round(r['on']*960)<start]
            bass=lambda p:[r for r in p['actions']if r['hand']!='R']
            changes=[]
            for name,fn in [('prefix',head),('lower',bass)]:
                old,new=map(fn,(base,trial))
                if old==new:continue
                early=set(n['i']for n in old if n not in new)
                late=set(n['i']for n in new if n not in old)
                changes.append([name,sorted(early|late)])
            data['failures'].append([str(e)[:85],changes])
            raise
    with patch.object(entire144,'check',check),patch.object(ground28,'prove',prove):
        for name,c,w in jobs(tag):
            if recorded[name].get('failed'):continue
            data=rows[name]=dict(failures=[])
            p=reader.chains(**c)
            assert digest(keyaudit.decode(reader.verified24(p))[0])==recorded[name]['keys']
            if len(rows)%24==0:print(v,tag,len(rows),flush=True)
    run.write(L/f'declines-{v}-{tag}.json.gz',dict(source=spec['after_sha256'],rows=rows))
    print(Counter(z.get('end')for z in rows.values()))
    print(Counter(str([k for k,entries in changes])for z in rows.values()for reason,changes in z['failures']))
if __name__=='__main__':capture(*sys.argv[1:])
