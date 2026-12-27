"""Exposed R059 diagnostics. The fixed clock is used solely for the transfer cases."""
from contextlib import nullcontext
from pathlib import Path
import sys,json,os
D=Path(__file__).resolve().parent
PRE=D.parents[1]
ROOT=PRE.parent
OUT=ROOT/'local/round060/support'
sys.path.insert(0,str(PRE/'round033/recognize'))
import run as fixed
def main():
    path=ROOT/'local/round059/player-eb77261b36e2'
    assert fixed.pins(path,True)['archive']=='165370a8911a3060c3e9a500154317c185edb877d565ed173841fb3798d4f515'
    fixed.init(path)
    import reader,keyaudit,substitution15
    from r029 import join29
    from r054 import support54
    from r055 import guard55
    import copy,mr09
    jobs=json.loads((PRE/'round054/trials/panel.json').read_bytes())
    groups=json.loads((PRE/'round059/transfer/panel.json').read_bytes())
    choices=[('trials'+str(i),jobs[i]['jobs']['single'],0) for i in (14,20,21)]
    choices.extend(('line'+str(i),dict(groups[i]['whole'],style=groups[i]['styles'][0]),2*groups[i]['width']+1) for i in (24,26,27,28,30))
    results={}
    for name,cfg,count in choices:
        with (fixed.fixed(count) if count else nullcontext()):p=reader.chains(**cfg)
        ns,tempo,ppq=keyaudit.decode(reader.verified24(p))
        clock=keyaudit.clock(tempo)
        rows=p['fingering']['assignments']
        assert keyaudit.scan(ns,tempo,ppq)['passed'] and substitution15.verify(ns,tempo,ppq,rows)
        holds=join29.sevenths(p,None)
        join29.complete(p,holds,rows)
        tr=p['round024']
        record=dict(cfg=cfg,trace=list(tr),mode=tr['mode'],supports=[(a,b,n['m']) for a,b,n,c,x in support54.candidates(p,holds)],sites=[])
        for i,rule in holds.items():
            a,b=p['structure'][i:i+2]
            t=round(960*a['t']);cut=round(960*b['t']);u=round(960*(b['t']+b['d']))
            def dt(x):return round((clock(x)-clock(t))/960000,2)
            site=dict(i=i,begin=t,cut=cut,ms=dt(cut),ap=a['voicing'],ar=b['voicing'],rule=rule,line=p['voicelines'][i],nextline=p['voicelines'][i+1],
                      windows=[[dt(m),dt(n)] for m,n in support54.windows(rows,a)],
                      support=[round(k/960000,3) for k in guard55.coverage(p,i)],contacts=[])
            for n in p['actions']:
                z=round(960*n['on']);y=round(960*n['end'])
                if z>=u or y<t-220:continue
                row=next(r for r in rows if r['tick']==z and r['pitch']==n['m'])
                site['contacts'].append([n['kind'],n['m'],z,y,dt(z),dt(y),row['finger'],row.get('transfer')])
            record['sites'].append(site)
        targets={'trials14':(18940,[(15360,62),(15376,67)]),
                 'trials20':(13920,[(11520,51)]),'line28':(18240,[(17319,72)]),'line30':(18240,[(17319,72)])}
        if name in targets:
            entry,notes=targets[name]
            alt=[]
            for ms in (80,120,150):
                stop=entry
                while clock(stop)-clock(entry)<ms*960000:stop+=1
                test=copy.deepcopy(rows)
                for when,pitch in notes:
                    item,=[r for r in test if (r['tick'],r['pitch'])==(when,pitch)]
                    item['end']=max(item['end'],stop)
                raw=sorted((r['tick'],r['end'],r['pitch'],r['track']) for r in test),tempo,ppq
                manual=dict(p,fingering=dict(p['fingering'],assignments=test))
                trial=dict(ms=ms,stop=stop,keyboard=keyaudit.scan(*raw)['passed'],fingers=substitution15.verify(*raw,test))
                trial['support']=[round(s/960000,2) for s in guard55.coverage(manual,i)]
                try:
                    join29.complete(manual,holds,test)
                    trial['complete']=True
                except (ValueError,AssertionError):trial['complete']=False
                try:trial['mr09']=mr09.verify(manual,raw)==p['mr09']['joined']
                except (ValueError,AssertionError):trial['mr09']=False
                alt.append(trial)
            record['extensions']=alt
            print(name,'extensions',alt,flush=True)
        results[name]=record
        print(name,tr['mode'],record['supports'],flush=True)
        for v in record['sites']:
            print(v['i'],v['line']['action'],v['ap'],v['ar'],v['support'],v['windows'],v['ms'])
            if min(v['support'])<80:print(v['contacts'])
    (OUT/'diagnostics.json').write_text(json.dumps(results,indent=1,default=lambda v:v.item())+'\n')
if __name__=='__main__':main()
