"""Compare the emitted keyboard contacts by arm with no retry across seeds."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import os
import sys
HERE=Path(__file__).resolve().parent
OUT=HERE.parents[2]/'local/round025/opening'
CASES={
    'short': ('C3*4 | F3*4 | G3*4 | C3*4','C',4,78,1),
    'ground': ('C3*3 | A2*3 | F2*3 | G2*3','C',3,88,3),
    'short_twice': ('C3*4 | F3*4 | G3*4 | C3*4','C',4,78,2),
    'major': ('C3*2 F2:6*2 | Ab2:763*2 G2:85n3*2','Cm',4,76,1),
    'minor': ('C3*2 F2:6*2 | Ab2:763*2 G2:853*2','Cm',4,76,1),
    'brief': ('C3*1','C',4,180,1),
    'long': ('C3*2 E3*2 | A2*2 D3*2 | F2*2 A2*2 | D3*2 G2*2','C',4,78,3),
}


def config(case,seed):
    text,key,meter,bpm,passes=CASES[case]
    cfg=dict(text=text,key=key,meter=meter,bpm=bpm,passes=passes,instrument='harpsichord',
             seed=seed,school='continuo',timing='micro' if key=='Cm' else 'auto',closing='key')
    if case=='long':
        cfg.update(finish='C3*4')
    return cfg


def examine(p):
    import reader,keyaudit
    record=reader.performance(p)
    assert not record['summary']['physical']['unresolved_exact']
    assert not p['counterpoint']['parallels'] and not p['counterpoint']['unprepared']
    decisions=[r['opening25'] for r in p['voicelines'] if 'opening25' in r]
    checked=p['round024']['details']['approaches']
    notes,t,ppq=keyaudit.decode(reader.verified25(p))
    return dict(midi=record['midi'],contacts=len(notes),choices=decisions,
                actions=p['round024'].get('opening25',{}),faults=[r['faults'] for r in checked if r['faults']])


def match(p,q,event):
    import reader,keyaudit
    def snapshot(p):
        notes,t,ppq=keyaudit.decode(reader.verified25(p))
        cut=round(p['bass'][event][1]*ppq)
        prefix=[(a,min(b,cut),m,h) for a,b,m,h in notes if a<cut]
        return dict(prefix=prefix,clock=[v for v in t if v[0]<cut],
            fingers=sorted((n['tick'],n['pitch'],n['track'],n['finger'],n.get('transfer'))
                 for n in p['fingering']['assignments'] if n['tick']<cut),
            left=[n for n in notes if n[3]!=2],tempo=t,grips=[s['voicing'] for s in p['structure']],
            taps=[(n['m'],round(n['on']*960)-cut) for n in p['actions'] if n['event']==event and n['hand']=='R'])
    a,b=snapshot(p),snapshot(q)
    return {k:a[k]==b[k] for k in a}|dict(contacts=[a['taps'],b['taps']])


def run(cfg,mode,**kw):
    import reader
    try:
        p=reader.chains(**cfg,opening=(dict(mode=mode,**kw) if mode else None))
    except reader.NoReading as exc:
        return None,dict(refused=[e['stage'] for e in exc.args[1]])
    return p,examine(p)


def main(player):
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader
    data=[]
    summary={}
    demos=[]
    for case in CASES:
        counter=summary[case]=Counter()
        for seed in (range(25081,25105) if case=='long' else range(71102,71110)):
            cfg=config(case,seed)
            r=dict(case=case,seed=seed)
            data.append(r)
            counter['requests']+=1
            base,r['base']=run(cfg,None)
            passive,r['trace']=run(cfg,'trace')
            assert (base is None)==(passive is None)
            if base is None:
                counter['no_source']+=1
                continue
            assert reader.verified25(base)==reader.verified25(passive)
            assert base['fingering']==passive['fingering']
            counter['eligible']+=len(r['trace']['choices'])
            counter['active_history']+=sum(a['prior']>0 for a in r['trace']['choices'])
            for mode in ['recent','long']:
                p,info=r[mode+'_obj'],r[mode]=run(cfg,mode)
                if p is None:
                    counter[mode+'_failed']+=1
                    continue
                assert info['faults']==r['base']['faults']
                events=[v for v in info['choices'] if v['status']=='offer']
                counter[mode+'_applied']+=len(events)
                counter[mode+'_changed']+=int(info['midi']!=r['base']['midi'])
                if events:
                    comparison=match(base,p,events[0]['event'])
                    r[mode]['first']=comparison
                    for field in ('prefix','clock','fingers','left','tempo','grips'):
                        counter[mode+'_altered_'+field]+=int(not comparison[field])
            a,b=r.pop('recent_obj'),r.pop('long_obj')
            if a is not None and b is not None and reader.verified25(a)!=reader.verified25(b):
                counter['long_vs_recent']+=1
            for row in r['trace']['choices']:
                i=row['event']
                if i<8 or (row['up']['recent']>row['draw'])==(row['up']['long']>row['draw']):
                    continue
                counter['past_crossing']+=1
                a,short=run(cfg,'recent',event=i)
                b,long=run(cfg,'long',event=i)
                if a is None or b is None or short['midi']==long['midi']:
                    continue
                comparison=match(a,b,i)
                counter['contrast']+=1
                if comparison['fingers'] and comparison['prefix'] and comparison['clock'] and not comparison['taps']:
                    counter['pinned']+=1
                demos.append(dict(case=case,seed=seed,event=i,comparison=comparison,prior=row['prior'],
                              recent=short['midi'],long=long['midi']))
                break
        print(case,counter,flush=True)
    OUT.mkdir(exist_ok=True,parents=True)
    log=OUT/('panel-'+player.name+'.json')
    log.write_text(json.dumps(data,indent=1)+'\n')
    (HERE/'panel.json').write_text(json.dumps(dict(model=player.name,summary=summary,
        contrasts=demos,sha256=sha256(log.read_bytes()).hexdigest()),indent=1)+'\n')


if __name__=='__main__':
    main(Path(sys.argv[1]).resolve())
