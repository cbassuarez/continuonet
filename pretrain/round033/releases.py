"""Replay all 208 ordinary R031 calls and trace the disputed final key of the shake."""
from pathlib import Path
import sys,os,json
from hashlib import sha256
from unittest.mock import patch
from contextlib import nullcontext
from collections import Counter
HERE=Path(__file__).resolve().parent
LOCAL=HERE.parents[1]/'local/round033'
sys.path.insert(0,str(HERE/'behavior'))
import stock

def main(player):
    sys.path.insert(0,str(player))
    os.chdir(player)
    import reader,keyaudit,play,substitution15,mr09
    old=stock.OUT/'stock.jsonl'
    data=list(map(json.loads,old.read_text().splitlines()))
    assert len(data)==208 and [r['cfg'] for r in data]==list(stock.jobs())
    cases=Counter()
    changed=[]
    for r in data:
        q=r['cfg']
        try:p=reader.chains(**q)
        except reader.NoReading as error:
            cases['still refused' if 'decline' in r else 'new refusal']+=1
            changed.append(dict(config=q,error=str(error)[-290:]))
            continue
        midi=reader.verified33(p)
        assert keyaudit.scan(*keyaudit.decode(midi))['passed']
        sha=sha256(midi).hexdigest()
        if sha==r.get('midi'):
            cases['unchanged']+=1
        else:
            cases['recovered' if 'decline' in r else 'changed']+=1
            changed.append(dict(config=q,sha256=sha,prior=r.get('midi')))
    print(cases,flush=True)
    inspect=[]
    original=play.perform
    verify=mr09.verify
    def controlled(*args,**kw):return original(*args,**dict(kw,clock33=[750000]*9))
    for fixed in (True,False):
        for style in ('chaconne','passacaille'):
            cfg=dict(text="G2*3 | B2:6*3 | C3*3 | D3*3",finish="G2*3",key="G",bpm=80,school="continuo",
                florid=1,timing="micro",passes=2,style=style,upper='dance',meter='3/4',seed=33083)
            failures=[]
            def watch(p,decoded):
                try:return verify(p,decoded)
                except AssertionError:
                    hit=p['voicelines'][4]['close07']
                    t,m=hit['onsets'][-1],hit['keys'][-1]
                    actual,=[b for a,b,k,h in decoded[0] if h==2 and (a,k)==(t,m)]
                    failures.append(dict(tick=t,pitch=m,promised=hit['end'],actual=actual))
                    raise
            with patch.object(play,'perform',controlled) if fixed else nullcontext(),patch.object(mr09,'verify',watch):
                try:p=reader.chains(**cfg)
                except reader.NoReading:
                    assert failures and all(v['actual']<v['promised'] for v in failures)
                    inspect.append(dict(fixed=fixed,style=style,failures=failures))
                    continue
            midi=reader.verified33(p)
            decoded=keyaudit.decode(midi)
            verify(p,decoded)
            assert keyaudit.scan(*decoded)['passed']
            assert substitution15.verify(*decoded,p['fingering']['assignments'])
            inspect.append(dict(fixed=fixed,style=style,accepted=sha256(midi).hexdigest(),
               final=p['voicelines'][4].get('close07',{}).get('result','withdrawn'),
               retries=len(p['fingering']['retries']),contacts=len(decoded[0])))
    report=dict(player=player.name,archive=sha256(player.with_suffix('.zip').read_bytes()).hexdigest(),
       controls=sha256(old.read_bytes()).hexdigest(),summary=cases,changed=changed,fixture=inspect)
    (HERE/('releases-'+player.name[7:]+'.json')).write_text(json.dumps(report,indent=1)+'\n')
    print(inspect)
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
