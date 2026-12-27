"""Rebuild the complete repertoire before adding R033 title pairs."""
from hashlib import sha256
import sys,json,os
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from round031 import auditions as parent

def inherited(player):
    parent.HERE=HERE
    parent.earlier.prior.takes.main(player,report=HERE,extra=parent.earlier.prior.extra)
    parent.earlier.add(player,directory=HERE)
    parent.add(player)

if __name__=='__main__':
    player=Path(sys.argv[1]).resolve()
    inherited(player)

from unittest.mock import patch
from contextlib import nullcontext

def examples(player):
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader,play,keyaudit,substitution15
    from r024.ledger24 import fingerprint
    perform=play.perform
    read=parent.read
    folder=player.parent/('takes-'+player.name)
    src=read(folder/'source.json')
    bank=read(HERE/'takes.json')
    incumbent=read(HERE.parent/'round031/takes.json')
    assert all(bank['cases'][k]['sha256']==r['sha256'] for k,r in incumbent['cases'].items())
    bank['pulsePairs']=[]
    def fixed(*args,**kw):return perform(*args,**dict(kw,clock33=[750000]*7))
    for meter,pair in [('3/4',('chaconne','passacaille')),('6/8',('sicilienne','gigue'))]:
        history=[]
        for seed in range(3300,3364):
            common=dict(text='C3*3 | A2*3 | F2*3 | E2:6*3 | D3*3 | G2*3',key='C',
                        meter=meter,bpm=80,passes=1,finish='C3*3',seed=seed,timing='micro',
                        school='continuo',instrument='harpsichord',florid=1,upper='dance')
            def render(style,control):
                cfg=dict(common,style=style)
                with patch.object(play,'perform',fixed) if control else nullcontext():
                    p=reader.chains(**cfg)
                data=reader.verified33(p)
                notes,tempo,ppq=keyaudit.decode(data)
                assert ppq==960 and keyaudit.scan(notes,tempo,ppq)['passed']
                assert substitution15.verify(notes,tempo,ppq,p['fingering']['assignments'])
                if control:assert all(v==750000 for a,v in tempo)
                return p,data,notes,tempo,cfg
            try:
                held=[render(style,True) for style in pair]
            except reader.NoReading:
                history.append([seed,'fixed refusal'])
                continue
            a,b=held
            if a[1]==b[1]:
                history.append([seed,'collision'])
                continue
            def locate(left,right):
                left,right=map(set,(left[2],right[2]))
                if not left^right:return None
                delta=sorted(left^right)
                keep=lambda rows:sorted((u,m,h) for t,u,m,h in rows)
                if keep(left-right)!=keep(right-left) or any(h!=2 for t,u,m,h in delta):return None
                return delta
            delta=locate(a,b)
            if not delta or a[0]['structure']!=b[0]['structure'] or a[0]['registration']!=b[0]['registration']:
                history.append([seed,'different context'])
                continue
            slot=delta[0][0]//2880
            def logs(record):return {r['slot']:r['pulse33'] for r in record[0]['voicelines'] if 'pulse33' in r}
            def exact(left,right):
                for t,u,m,h in delta:
                    i=t//2880
                    x,y=logs(left).get(i),logs(right).get(i)
                    if not x or not y or x['before']!=y['before'] or x['draw']!=y['draw']:return False
                    if not any([t,m,u] in r['proposed'] for r in (x,y)):return False
                return all(not v[0]['round024']['pulse33']['unconfirmed'] for v in (left,right))
            if not exact(a,b):
                history.append([seed,'unattributed'])
                continue
            try:
                ordinary=[render(style,False) for style in pair]
            except reader.NoReading:
                history.append([seed,'adaptive refusal'])
                continue
            # Same intervention on the first differing pulse in the adaptive reader.
            def prefix(v):
                end=(slot+1)*2880
                return [[t,u,m,h] for t,u,m,h in v[2] if t<end]
            if (any(v[0]['round024']['pulse33']['unconfirmed'] for v in ordinary) or
                any(prefix(v)!=prefix(w) for v,w in zip(held,ordinary,strict=True)) or
                ordinary[0][3][:slot+1]!=ordinary[1][3][:slot+1]):
                history.append([seed,'adaptive entrance differed'])
                continue
            break
        else:raise ValueError(('no isolated change',meter,history))
        names=[]
        for clock,records in [('fixed',held),('source',ordinary)]:
            for p,data,notes,tempo,cfg in records:
                name=clock+'-dance-'+cfg['style']
                names.append(name)
                take=dict(parent.earlier.prior.takes.reading(p),rounds=1)
                bank['cases'][name]=dict(events=len(take['bass']),contacts=len(take['notes']),seconds=take['length'],
                    seed=p['seed'],sha256=sha256(data).hexdigest(),schedule=fingerprint(take),
                    pulse=p['round024']['pulse33'],clock='fixed' if clock=='fixed' else 'adaptive')
                src['takes'][name]=dict(config=cfg,take=take,controlled=clock=='fixed')
                (folder/(name+'.mid')).write_bytes(data)
        at=(delta[0][0]-2880*slot)*.75/960
        bank['pulsePairs'].append(dict(ids=names,seed=seed,previous=history,delta=delta,slot=slot,offset=at,
            left=sum(h!=2 for t,u,m,h in a[2]),unchanged=len(set(a[2])&set(b[2])),
            proposals=[logs(v)[slot] for v in held],adaptiveClockEqual=ordinary[0][3]==ordinary[1][3]))
        bank['probes'].append([*names[:2],slot,at,1.1])
        print(meter,names,seed,delta,at,flush=True)
    bank['workerCount']=incumbent['workerCount']+4
    assert len(bank['cases'])==len(incumbent['cases'])+8
    (folder/'source.json').write_text(json.dumps(src)+'\n')
    (HERE/'takes.json').write_text(json.dumps(bank,indent=2)+'\n')

if __name__=='__main__':examples(player)
