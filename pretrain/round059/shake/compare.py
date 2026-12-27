"""Describe whole free alternations confirmed from delivered attacks. No fitted decision."""
from pathlib import Path
from statistics import median
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture import D,OUT,jobs,digest,PRE
from extra import cases
PLAYERS={'player-19c3d6059941':'03d361d45d47daa63d533d953294c09a55bb45fe5ce20baef46850a7a48433eb',
         'player-eb77261b36e2':'165370a8911a3060c3e9a500154317c185edb877d565ed173841fb3798d4f515'}
FEATURED=[('fresh-09',4),('fresh-21',0)]

def read(name):
    rows={}
    for suffix in ('','-extra'):
        data=json.loads((OUT/(name+suffix+'.json')).read_bytes())
        assert data['player']==name and data['zip']==PLAYERS[name]
        rows.update(data['rows'])
    assert {k:r['config'] for k,r in rows.items()}==dict([*jobs(),*cases()])
    return rows

def selected(data):
    for k,r in data.items():
        if r['config']['school'] not in ('continuo','couperin'):continue
        for site in r.get('sites',[]):
            v=site['line']
            if site['end'] or v.get('type') not in ('trill','practice'):continue
            keys=v.get('keys',[])
            if len(keys)<5 or not all(m==keys[j%2] for j,m in enumerate(keys)) or abs(keys[0]-keys[1]) not in (1,2):continue
            timing=v.get('timing',{})
            pulse=timing.get('feather',{}).get('body_source')=='pulse20'
            prefix=len(timing.get('prefix_gaps',[]))==len(keys)-1
            if not (pulse or prefix):continue
            assert v.get('family') in ('trill','alternation','shake','tremblement')
            assert not any(t in v for t in ('flow54','ending54','clausula09'))
            assert v.get('close07',{}).get('result')!='played'
            seq=list(zip(v['onsets'],keys,strict=True))
            assert seq==[(a,m) for m,a,b in v['strikes'][v['rank']]]
            heard={ (t,m):(u,f,x,y) for (t,u,m,f),(x,y) in zip(site['hits'],site['ms'],strict=True) }
            notes=[heard[item] for item in seq]
            times=[x for u,f,x,y in notes]
            gaps=[b-a for a,b in zip(times,times[1:])]
            assert all(a<b and b<=c for (_,_,a,b),(_,_,c,d) in zip(notes,notes[1:]))
            yield (k,site['i']),dict(event=site['event'],rank=v['rank'],family=v['family'],keys=keys,
                        fingers=[f for u,f,x,y in notes],site=site,
                        first=round(times[0],3),gap=[round(g,3) for g in gaps],
                        body=round(median(gaps[1:]),3),extent=round(times[-1]-times[0],3),
                        last_up=round(notes[-1][-1],3),onset=seq[0][0],through=notes[-1][0],
                        cutoff=r['tempo'][site['event']][0])

def pair(a,b,r,s):
    assert a['event']==b['event'] and a['cutoff']==b['cutoff']
    def other(x):
        remove=set(zip(x['site']['line']['onsets'],x['keys']))
        return [h for h in x['site']['hits'] if (h[0],h[2]) not in remove]
    j=a['event']
    cutoff=a['cutoff']
    def earlier(row):return [x for x in row['all_fingers'] if x[1]<cutoff]
    def left(row):return [x for x in row['all_fingers'] if x[0]!=2 and x[1]==cutoff]
    return dict(same_keys=a['keys']==b['keys'],same_rank=a['rank']==b['rank'],
                same_fingers=a['fingers']==b['fingers'],same_entry_tick=a['onset']==b['onset'],
                same_release_tick=a['through']==b['through'],same_other_RH_ticks_fingers=other(a)==other(b),
                same_bass_slot=left(r)==left(s),same_registration=r['registration']==s['registration'],
                same_local_tempo=r['tempo'][j]==s['tempo'][j],same_clock=r['tempo']==s['tempo'],
                same_earlier_contacts=earlier(r)==earlier(s),same_all_lower_ticks=r['bass']==s['bass'])

def run():
    assert __debug__
    a,b=map(read,PLAYERS)
    obs=[dict(selected(data)) for data in (a,b)]
    result=dict(players=PLAYERS,requests=len(a),configs_sha256=digest(json.dumps(dict([*jobs(),*cases()]),sort_keys=True).encode()),
         refusals=[{k:r['error'] for k,r in data.items() if 'error' in r} for data in (a,b)],
         played=[sum('midi' in r for r in data.values())for data in (a,b)],
         rows=[],featured={})
    for k,i in sorted(set(obs[0])|set(obs[1])):
        samples=[d.get((k,i)) for d in obs]
        row=dict(case=k,slot=i,instrument=a[k]['config']['instrument'],school=a[k]['config']['school'])
        if all(samples):row.update(pair(*samples,a[k],b[k]))
        for arm,r in zip(('r058','r059'),samples):
            if r:row[arm]={x:y for x,y in r.items() if x!='site'}
        if (k,i) in FEATURED:
            assert all(row[k] for k in ('same_keys','same_rank','same_fingers','same_entry_tick','same_release_tick',
                      'same_other_RH_ticks_fingers','same_bass_slot','same_registration'))
            result['featured'][k]=dict(slot=i,config=a[k]['config'],midi=[d[k]['midi']for d in (a,b)],
                          local_us_per_quarter=[data[k]['tempo'][r['event']][1] for data,r in zip((a,b),samples)])
        result['rows'].append(row)
        print(k,i,row['instrument'],row.get('same_keys'),[r['body'] if r else None for r in samples])
    for inst in ('harpsichord','organ'):
        subset=[r for r in result['rows'] if r['instrument']==inst and r.get('same_keys') and r.get('same_rank')]
        result[inst]=dict(matched=len(subset),same_fingers=sum(r['same_fingers'] for r in subset),
                faster=sum(r['r059']['body']<r['r058']['body'] for r in subset),
                medians=[round(median(r[arm]['body']for r in subset),3)for arm in ('r058','r059')])
        print(inst,result[inst])
    (D/'results.json').write_text(json.dumps(result,indent=1,allow_nan=False)+'\n')
if __name__=='__main__':run()
