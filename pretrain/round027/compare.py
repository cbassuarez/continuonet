"""Compare matched returns including all conservative possible crossings and protected refusals."""
from collections import Counter
from pathlib import Path
import sys,os,json,math
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent/'round026/sequence'))
import playback as prior
from playback import echo_panel as panel

SCORES={
    'triple':('3/4','C3*2 D3 | E3*2 F3 | E3*2 D3 | C3*2 D3'),
    'compound':('6/8','C3 D3*2 | E3 F3*2 | E3 D3*2 | C3 D3*2'),
    'dotted':('6/8','C3*1.5 D3*1.5 | E3*1.5 F3*1.5 | E3*1.5 D3*1.5 | C3*1.5 D3*1.5')
}


def history(p):
    import reader,keyaudit
    from r025.returns import returns25
    notes,tempo,ppq=keyaudit.decode(reader.verified27(p))
    clock=keyaudit.clock(tempo)
    t=[round(n[1]*ppq) for n in p['bass']]+[round(p['length']*ppq)]
    meter='/'.join(map(str,p['time_signature'])) if p.get('time_signature') else p['meter']
    rows=[]
    for i,(m,start,d,fig) in enumerate(p['bass']):
        group=[s for s in p['structure'] if s['event']==i]
        if len(group)!=1:
            rows.append(None)
            continue
        a,b=t[i:i+2]
        dur=(clock(b)-clock(a))/(1000*ppq)
        times=[(key,(clock(u)-clock(a))/(1000*ppq)) for u,v,key,h in notes if h==2 and a<=u<b]
        y=returns25.activity(m,dur,times)
        score=returns25.written(d,group[0]['beat'],meter)
        rows.append([y-.5,*score[1:],math.log2(dur/(1000*d))])
    return rows


def run(p,cfg,x,j,lag,mode):
    import reader
    from r027 import memory27
    q=reader.chains(**cfg,repeat=dict(event=j,lag=lag,state=mode))
    trace=q['round024']
    token=trace['echo25']
    proof=token['comparison']
    if 'source' not in proof:
        assert not proof['passed'] and trace['sha256']==p['round024']['sha256']
        assert p['fingering']['assignments']==q['fingering']['assignments']
        return dict(status='blocked',candidate=None,midi=trace['sha256'],active=int(x[j][0]+.5),
                    rejected=list(proof['checks']),grips=None,retry_log_changed=False)
    assert proof['source']==p['round024']['sha256']
    new=trace['sha256']
    assert new==proof['candidate' if proof['passed'] else 'source']
    status='blocked' if not proof['passed'] else 'changed' if proof['changed'] else 'same'
    row,=token['rows']
    state=q['voicelines'][row['slot']]['echo25'][0]['state']
    assert state['history']==x[:j]==history(q)[:j]
    if status!='blocked':
        assert math.isclose(row['correction'],memory27.score(x[:j],lag,mode),abs_tol=1e-12)
    if status=='changed':
        comparison=panel.compare(p,q,j)
        assert comparison['distinct'] and all(comparison[k] for k in (
            'prefix','complete_prior','fingers','left','left_fingers','tempo','before','registration','omit'))
        assert proof['checks']['protected'] and proof['changed_attacks']
        if x[j][0]+.5!=row['target']:
            status='activity'
    else:
        # Unplayed attempts are recalculated on the paired clock. Every performed
        # assignment, including its end and silent exchanges, must still agree.
        assert p['fingering']['assignments']==q['fingering']['assignments']
    return dict(status=status,candidate=proof['candidate'],midi=new,active=row['target'],
                retry_log_changed=p['fingering']['retries']!=q['fingering']['retries'],
                rejected=[k for k,v in proof['checks'].items() if not v],grips=proof['all_grips'])


def compare(cfg,case,p,x,v,lag,old=None,force=False):
    from r027 import memory27 as m
    seed=cfg['seed']
    j=v['echo25'][0]['event']
    offsets={k:m.score(x[:j],lag,k) for k in m.MODES}
    if old:
        assert old['source']==p['round024']['sha256']
        assert abs(offsets['full']-old['offsets']['packed'])<1.e-10
    possible={k:bool(prior.possible(seed,v,d)) for k,d in offsets.items()}
    item=dict(case=case,cfg=cfg,event=j,lag=lag,offsets=offsets,possible=possible,
              source=p['round024']['sha256'],active=int(x[j][0]+.5))
    item['trials']=trials={}
    for mode in m.MODES:
        r=trials[mode]=run(p,cfg,x,j,lag,mode)
        if not possible[mode] and r['status']!='same':
            item.setdefault('unexpected',[]).append(mode)
            print('off-screen',cfg['meter'],seed,j,mode,r['status'],r['rejected'],flush=True)
    if old:
        verdict=old['trials']['packed']
        assert trials['full']['candidate']==verdict.get('midi',old['source'])
        if verdict['status']=='withheld':
            assert trials['full']['status']=='blocked'
    return item


def standard():
    import reader
    frozen=json.loads((HERE.parent/'round026/sequence/playback.json').read_bytes())['comparisons']
    for old in frozen:
        cfg=panel.config(old['case'],old['seed'])
        p=reader.chains(**cfg,repeat=dict(trace=True))
        v=p['voicelines'][old['event']]
        yield compare(cfg,old['case'],p,history(p),v,v['echo25'][0]['lag'],old,True)


def fresh(totals,group):
    import reader
    for case,(meter,text) in SCORES.items():
        if group not in ('fresh',case):
            continue
        for inst in ('harpsichord','organ'):
            key=case+'-'+inst
            totals[key]=count=Counter()
            for seed in range(27001,27017):
                cfg=dict(panel.config('steps',seed),text=text,meter=meter,finish='C3*3',instrument=inst)
                try:
                    p=reader.chains(**cfg,repeat=dict(trace=True))
                except reader.NoReading:
                    count['refused']+=1
                    continue
                count['scores']+=1
                x=history(p)
                for v in p['voicelines']:
                    if v.get('echo25'):
                        count['positions']+=1
                    for echo in v.get('echo25',[]):
                        count['distances']+=1
                        item=compare(cfg,case,p,x,v,echo['lag'])
                        if 'trials' in item:
                            count['checked']+=1
                        yield item
            print(key,count,flush=True)


def save(name,rows,player,totals):
    from r027 import memory27 as m
    active=[r for r in rows if 'trials' in r]
    counts={k:Counter(r['trials'][k]['status'] for r in active) for k in m.MODES}
    delta={k:Counter() for k in m.MODES[1:]}
    for i,r in enumerate(active):
        a=r['trials']['full']
        for k,count in delta.items():
            b=r['trials'][k]
            if a['midi']==b['midi']:
                continue
            if 'blocked' in (a['status'],b['status']):
                count['blocked']+=1
            else:
                count['midi']+=1
                count['activity']+=int(a['active']!=b['active'])
    out=ROOT/'local/round027'
    prior.old.save(out/(name+'-'+player.name+'.json'),rows)
    prior.old.save(HERE/(name+'.json'),dict(player=player.name,groups=totals,eligible=len(rows),
        checked=len(active),counts=counts,vs_full=delta,comparisons=active))
    print(name,counts,delta,flush=True)


def main(player,group):
    sys.path.insert(0,str(player))
    os.chdir(player)
    import reader
    assert reader.chains is reader.round027 and reader.verified27 is reader.verified26
    totals={}
    if group=='merge':
        reports=[json.loads((HERE/(k+'.json')).read_bytes()) for k in SCORES]
        assert all(r['player']==player.name for r in reports)
        totals={k:v for r in reports for k,v in r['groups'].items()}
        rows=[v for r in reports for v in r['comparisons']]
        group='fresh'
    else:
        rows=list(standard() if group=='standard' else fresh(totals,group))
    save(group,rows,player,totals)


if __name__=='__main__':
    assert sys.argv[2] in ('standard','fresh','merge',*SCORES)
    main(Path(sys.argv[1]).resolve(),sys.argv[2])
