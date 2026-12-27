"""Pair committed earlier fingers on two keyboards. Leave the earlier archive unmodified."""
from pathlib import Path
from hashlib import sha256
import os,sys,json,subprocess
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from round039.replay import ROOT,WORK,PLAYERS,read
from round036 import auditions as prior

def capture(player,current):
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader,keyaudit,substitution15,record
    from r024.ledger24 import fingerprint
    result={}
    for group,src,indices in [('em',HERE.parent/'round038/transfer/panel.json',[56,57,60,61]),
                              ('cm',HERE/'transfer/panel.json',[9,13])]:
        panel=read(src)
        for i in indices:
            job=panel[i]
            cfg=job['cfg']
            tag='hold39-'+group+'-'+cfg['instrument']+'-'+('major' if job['degree']=='V' else 'minor')
            p=reader.chains(**cfg)
            raw=reader.verified38(p)
            decoded=keyaudit.decode(raw)
            assert keyaudit.scan(*decoded)['passed'] and substitution15.verify(*decoded,p['fingering']['assignments'])
            trace=p['round024']
            hold=trace.get('ground28',{}).get('continued39')
            assert bool(hold)==current
            take=dict(prior.auditions.parent.earlier.prior.takes.reading(p),rounds=cfg['passes'])
            name=tag+('-after' if current else '-before')
            dest=WORK/('takes-'+PLAYERS[1].name)
            dest.mkdir(exist_ok=True)
            (dest/(name+'.mid')).write_bytes(raw)
            entry=dict(seed=cfg['seed'],index=i,instrument=cfg['instrument'],events=len(take['bass']),
                       seconds=take['length'],contacts=len(take['notes']),sha256=sha256(raw).hexdigest(),
                       schedule=fingerprint(take),source=player.name)
            times=[]
            if hold:
                clock=record.clock(p)[1]
                times=[round(clock(hold[k]/960),6) for k in ('tick','original','join','end')]
            result[name]=dict(row=entry,take=take,config=cfg,hold=hold,times=times)
    (WORK/(player.name+'-takes.json')).write_text(json.dumps(result)+'\n')

def main():
    for i,player in enumerate(PLAYERS):
        subprocess.run([sys.executable,'-IB',__file__,str(i)],check=True)
    old,new=[read(WORK/(p.name+'-takes.json')) for p in PLAYERS]
    dest=WORK/('takes-'+PLAYERS[1].name)
    tag=read(PLAYERS[1]/'r039/manifest.json')['sha256']
    src=dict(checkpoint=tag,takes={})
    report=dict(checkpoint=tag,studyOnly=True,comparisons={},cases={},probes=[],workerCount=6,changes={})
    for name,obj in {**old,**new}.items():
        src['takes'][name]=dict(config=obj['config'],take=obj['take'],source=obj['row']['source'])
        report['cases'][name]=obj['row']
    for name,row in new.items():
        previous=name.removesuffix('-after')+'-before'
        before=old[previous]
        t=row['take']
        assert before['config']==row['config'] and t['bass']==before['take']['bass']
        hold=row['hold']
        slot=hold['approach']
        start=t['bass'][slot]
        previous_end=row['times'][1]
        assert start<previous_end<=row['times'][2]<row['times'][3]
        report['changes'][name]=dict(hold=hold,times=row['times'],position=slot,
            delta_keys=row['row']['contacts']-before['row']['contacts'])
        report['probes'].append([previous,name,slot,-.13,round(t['bass'][slot+2]-start+.12,4),row['row']['instrument']])
        print(name,slot,row['times'])
    (dest/'source.json').write_text(json.dumps(src)+'\n')
    (HERE/'takes.json').write_text(json.dumps(report,indent=1)+'\n')
if __name__=='__main__':
    if len(sys.argv)==1:main()
    else:capture(PLAYERS[int(sys.argv[1])],bool(int(sys.argv[1])))
