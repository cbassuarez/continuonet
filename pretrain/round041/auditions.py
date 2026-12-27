"""Four unedited pairs. The listening window stops before the next bass."""
from pathlib import Path
from hashlib import sha256
import sys,json,subprocess
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from round041.comparison import PLAYERS,WORK,init,read,prior
PLAYERS=[prior.PLAYERS[0],PLAYERS[1]]
from round024.takes import reading

EXAMPLES=[('g-third',40,7),('e-major',40,18),('e-minor',40,85),('em-inner',38,40)]

def capture(j):
    player=PLAYERS[j]
    init(player)
    import reader,keyaudit,record,substitution15
    from r024.ledger24 import fingerprint
    result={}
    for label,panel,i in EXAMPLES:
        src=HERE.parent/f'round{panel:03}'
        case=(read(src/'frozen.json')['test'] if panel==28 else read(src/'transfer/panel.json'))[i]
        cfg=case['cfg']
        p=reader.chains(**cfg)
        raw=reader.verified24(p)
        decoded=keyaudit.decode(raw)
        assert keyaudit.scan(*decoded)['passed'] and substitution15.verify(*decoded,p['fingering']['assignments'])
        comp=p['round024'].get('return40')
        assert bool(comp)==bool(j)
        take=dict(reading(p),rounds=cfg['passes'])
        name=('return-' if j else 'plain-')+'r041-'+label
        dest=WORK/('takes-'+PLAYERS[1].name)
        dest.mkdir(exist_ok=True)
        (dest/(name+'.mid')).write_bytes(raw)
        entry=dict(seed=cfg['seed'],index=i,panel=panel,instrument=cfg['instrument'],events=len(take['bass']),
                   seconds=take['length'],contacts=len(take['notes']),sha256=sha256(raw).hexdigest(),
                   schedule=fingerprint(take),source=player.name)
        proof=None
        if comp:
            clock=record.clock(p)[1]
            r=comp['route']
            times=[[round(clock(a/960),6),round(clock(b/960),6),m] for a,b,m in r['notes']]
            proof=dict(position=r['slot'],times=times,role=r['role'],shift=r['shift'],fingers=r['fingers'],
                       reference=comp['reference'],retimed=r['retimed'])
        result[name]=dict(row=entry,take=take,config=cfg,change=proof)
    (WORK/(player.name+'-takes.json')).write_text(json.dumps(result)+'\n')

def main():
    for j in range(2):
        subprocess.run([sys.executable,'-IB',__file__,str(j)],check=True)
    old,new=[read(WORK/(p.name+'-takes.json')) for p in PLAYERS]
    dest=WORK/('takes-'+PLAYERS[1].name)
    tag=read(PLAYERS[1]/'r041/manifest.json')['sha256']
    src=dict(checkpoint=tag,takes={})
    report=dict(checkpoint=tag,studyOnly=True,comparisons={},cases={},probes=[],workerCount=len(new),changes={})
    for name,obj in {**old,**new}.items():
        src['takes'][name]=dict(config=obj['config'],take=obj['take'],source=obj['row']['source'])
        report['cases'][name]=obj['row']
    for name,row in new.items():
        previous=name.replace('return-','plain-')
        before=old[previous]
        t=row['take']
        assert before['config']==row['config'] and t['bass']==before['take']['bass']
        change=row['change']
        assert before['row']['sha256']==change['reference']
        slot=change['position']
        start,stop=t['bass'][slot:slot+2]
        times=change['times']
        assert start<=times[0][0]<times[0][1]<=times[1][0]<times[-1][0]<stop
        # Check that the compared excerpt contains only this one added motion.
        def window(t):
            return sorted((m,a,min(b,stop),rank) for m,a,b,rank in t['notes'] if a<stop)
        past=window(before['take'])
        after=window(t)
        for a,b,m in times:
            n,=[n for n in after if n[0]==m and abs(n[1]-a)<1.e-6 and abs(n[2]-b)<1.e-6]
            after.remove(n)
        assert all(n in past for n in after)
        diff,=[n for n in past if n not in after]
        assert diff[0]==times[0][2] and abs(diff[1]-times[0][0])<1.e-6 and abs(diff[2]-times[-1][1])<1.e-6
        report['changes'][name]=change
        report['probes'].append([previous,name,slot,-.09,round(stop-start+.08,4),row['row']['instrument']])
        print(name,slot,times)
    (dest/'source.json').write_text(json.dumps(src)+'\n')
    (HERE/'takes.json').write_text(json.dumps(report,indent=1)+'\n')

if __name__=='__main__':
    if len(sys.argv)==1:main()
    else:capture(int(sys.argv[1]))
