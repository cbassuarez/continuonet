"""Withdraw the new option, deny all rehearsals, and falsify the actual hand evidence."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import sys,json
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D),str(D.parent/'round163')]
from capture163 import load,sources,run,verify

def main():
    parent=load()
    current=load('165')
    inputs=dict(sources('first'))
    run.init('165')
    from r164 import stroke164,answer164
    from r069 import plan69
    import reader,keyaudit
    count=Counter()
    original=answer164.preserve
    def reject(tag,f,*args):
        try:f(*args)
        except ValueError:count[tag]+=1;return
        raise AssertionError('unverified evidence accepted for '+tag)

    def guard(old,trial,request,details,marks):
        original(old,trial,request,details,marks)
        hands=trial['fingering']['assignments']
        first=next(x for x in hands if x['track']==2)
        for k,extra in [('transfer',dict(transfer=dict(start=0,end=1,fingers=[3,4]))),
                        ('finger',dict(finger=first['finger']%5+1))]:
            fake=dict(trial,fingering=dict(trial['fingering'],assignments=[
                 {**row,**extra}if first is row else row for row in hands]))
            reject(k,original,old,fake,request,details,marks)

    for label,p in current.items():
        if p['mode']!='wave':continue
        cfg=inputs[label]
        changed=p['midi']!=parent[label]['midi']
        with patch.object(answer164,'passages',return_value=()):
            q=reader.chains(**cfg)
        assert verify(q,cfg)['midi']==parent[label]['midi']
        count['withdrawn']+=1
        if not changed:continue
        with patch.object(answer164,'preserve',side_effect=ValueError('no hand available'))as veto:
            q=reader.chains(**cfg)
        assert veto.called and verify(q,cfg)['midi']==parent[label]['midi']
        count['fullyDeclined']+=1
        with patch.object(answer164,'preserve',guard):
            q=reader.chains(**cfg)
        assert verify(q,cfg)['midi']==p['midi']
        notes=keyaudit.decode(reader.verified24(q))[0]
        for s in p['slots']:
            if 'reply164'not in s['flow']:continue
            i=s['i'];f=q['voicelines'][i]['flow54']
            args=(s['grip'],s['mpb'],s['a'],s['b'])
            def audit(part,keys):
                return stroke164.audit(p['seed'],s['s'],part,keys,*args,set())
            old,witness=audit(f,notes)
            before=next(x for x in parent[label]['slots']if x['i']==i)
            assert json.loads(json.dumps(old))==before['flow']
            assert sorted(witness)==sorted(tuple(k)for k in before['all']if k[-1]==2 and k[0]>=s['a'])
            j,n,d=f['reply164']['window']
            for key in ('original','onset','orientation','exit','partner','probability','random','index'):
                if key in ('partner','probability','random')and n==6:continue
                test=deepcopy(f)
                mark=test['reply164']
                if key=='original':mark['original'].pop()
                elif key=='index':mark['window'][0]=2
                elif key=='orientation':mark['window'][2]=1-d
                elif key=='onset':test['times'][j+1]+=1
                elif key=='exit':test['tail64'][-1]+=1
                elif key=='partner':test['extra62']=[x for x in test['extra62']if x[0]!=test['times'][j+3]]
                elif key=='probability':mark['history'][0][3]+=.001
                elif key=='random':mark['history'][-1][-1]*=.9
                reject(key,audit,test,notes)
            edited=[(t,u+int(h==2 and t==f['times'][j+1]),m,h)for t,u,m,h in notes]
            reject('release',audit,f,edited)
            voice=q['voicelines'][i]
            fake=dict(q,voicelines=[dict(v,flow54=test)if v is voice else v for v in q['voicelines']])
            reject('public',reader.verified24,fake)
            count['attempted']+=1
        assert not answer164._plan.get()and not plan69.choice.get()
    assert count['withdrawn']==27 and count['fullyDeclined']==count['finger']==count['transfer']==10
    return count

if __name__=='__main__':
    result=main()
    path=D/'corruptions.json'
    if '--write'in sys.argv:path.write_text(json.dumps(result,indent=1,sort_keys=True)+'\n')
    print(result)
    assert json.loads(path.read_bytes())==result
