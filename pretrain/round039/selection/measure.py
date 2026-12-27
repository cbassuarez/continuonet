"""Try smaller sets of future reservations on previously exposed examples only."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from unittest.mock import patch
from collections import Counter
from hashlib import sha256
import json,os,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from round039.replay import init,PLAYERS,WORK,read,digest

def compare(job):
    import reader,keyaudit,substitution15
    from r028 import ground28
    from r029 import join29
    from r024.ledger24 import fingerprint
    name,index,cfg=job
    base=reader.chains(**cfg)
    raw=keyaudit.decode(reader.verified39(base))
    native=ground28.schedule
    label=base['round024']['ground28']
    hold=label['continued39']
    first=hold['approach']
    required=set(label['held'])
    faulty={x['slot'] for x in label['faults']}
    assert min(required)==min(faulty)==first
    def observe(p):
        beats=[0]*len(p['structure'])
        ornament=beats.copy()
        for a in p['actions']:
            if a['hand']!='R':continue
            beats[a['i']]+=1
            if a['kind'] not in ('resolution','place','spread'):ornament[a['i']]+=1
        return dict(midi=p['round024']['sha256'],fingers=fingerprint(p['fingering']['assignments']),
                    omitted=p['round024']['omit'],attacks=beats,activity=ornament,
                    after=sum(beats[first+2:]),right=sum(beats))
    prior=observe(base)
    def run(selected):
        if selected==required:return dict(played=True,**prior)
        def schedule(source,all_rows):
            assert set(all_rows)==required
            return native(source,{i:r for i,r in all_rows.items() if i in selected})
        with patch.object(ground28,'schedule',schedule):
            p=reader.chains(**cfg)
        t=p['round024']
        actual=keyaudit.decode(reader.verified39(p))
        record=t['ground28']
        if not record['selected']:
            assert t['sha256']==label['source']
            return dict(played=False,refusals=record['refusals'])
        assert record['continued39']==hold
        assert raw[1:]==actual[1:]
        assert [r for r in p['actions'] if r['hand']=='L' or r['i']<=first+1]==[
            r for r in base['actions'] if r['hand']=='L' or r['i']<=first+1]
        assert (p['bass'],p['registration'],p['seed'])==(base['bass'],base['registration'],base['seed'])
        rows=p['fingering']['assignments']
        assert keyaudit.scan(*actual)['passed'] and substitution15.verify(*actual,rows)
        assert all(x in rows for x in base['fingering']['assignments'] if x['hand']=='L' or x['tick']<label['start'])
        join29.complete(p,join29.sevenths(p,None),rows)
        return dict(played=True,**observe(p))
    only=run({first})
    all_faults=run(faulty) if faulty!={first} else only
    return dict(panel=name,index=index,held=sorted(required),faulty=sorted(faulty),
                ordinary=prior,first=only,faults=all_faults)

def main():
    tasks=[]
    for f,pairs in [(HERE.parent/'replay.json',False),(HERE.parent/'transfer/results.json',True)]:
        for r in read(f)['changed']:
            name='round039' if pairs else r['panel']
            i=r['index']
            src=HERE.parents[1]/name
            item=(read(src/'frozen.json')['test'] if name=='round028' else read(src/'transfer/panel.json'))[i]
            tasks.append((name,i,item['cfg']))
    assert len(tasks)==17
    with ProcessPoolExecutor(max_workers=2,initializer=init,initargs=(PLAYERS[1],)) as pool:
        rows=[]
        for row in pool.map(compare,tasks):
            rows.append(row)
            print(row['panel'],row['index'],row['held'],row['faulty'],
                  *[row[k].get('right') for k in ('ordinary','first','faults')],flush=True)
    stats={}
    for mode in ('first','faults'):
        count=Counter()
        for row in rows:
            prior,new=row['ordinary'],row[mode]
            count['plans']+=1
            if not new['played']:
                count['lost']+=1
                continue
            if prior['midi']==new['midi']:
                count['identical']+=1
                continue
            count['changed']+=1
            count['extra_right']+=new['right']-prior['right']
            count['extra_after']+=new['after']-prior['after']
            count['extra_ornament']+=sum(new['activity'])-sum(prior['activity'])
        stats[mode]=count
    data=json.dumps(rows,separators=(',',':')).encode()
    (WORK/'selection').mkdir(exist_ok=True)
    (WORK/'selection/observations.json').write_bytes(data)
    report=dict(summary=stats,model=digest(PLAYERS[1].with_suffix('.zip')),script=digest(Path(__file__)),
                hash=sha256(data).hexdigest(),results=rows)
    (HERE/'results.json').write_text(json.dumps(report,indent=1)+'\n')
    print(stats)
if __name__=='__main__':main()
