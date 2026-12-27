"""Independent checks and paired source replays, always through the native player."""
from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import native as n


def load(name):
    return json.loads((HERE/name).read_bytes())


def verify():
    s=load('written.json')
    f=load('entry.json')
    r=load('native.json')
    for file,slug in ((s,'PLAN'),(f,'ENTRY'),(r,'PLAY')):
        assert file['plan']==sha256((HERE/(slug+'.md')).read_bytes()).hexdigest()
    assert all(v['license'].startswith('https://creativecommons.org/publicdomain/') for v in s['sources'].values())
    d=s['3/4-keyboard']['roles']
    for k,row in d.items():
        v=f['keyboard'][k]['all']
        assert v['both']+v['first']==row['attacks']['together']
        assert sum(v.values())<=row['attacks']['lower']
        shape=row['returning']['shape']
        assert shape==[sum(row['lag'][j][i] for j in ('4','8')) for i in (0,1)]
    # Reconstruct the title distribution from other artists in the same role.
    for k,v in f['matched']['all']['by_work'].items():
        pred=[]
        a,_,g,*_=s['sources'][k]['groups']
        for j,w in f['keyboard'].items():
            artist,_,genre,*_=s['sources'][j]['groups']
            if artist==a or genre!=g:continue
            t=w['all']
            pred.append(Q(t['first'],t['first']+t['second']))
        assert abs(v['p']['title']-float((Q(1,2)+sum(pred))/(len(pred)+1)))<1.e-12
    samples=json.loads((n.OUT/'runs.json').read_bytes())
    assert n.digest(samples)==r['digest'] and n.summarize(samples)==r['comparisons']
    assert r['attempts']==sum(map(len,samples.values()))==216 and not r['failures']
    assert all(len({v['midi'] for v in rows.values()})==1 and not any(x['sweeps'] for x in rows.values())
                for case,rows in samples.items() if case.endswith('control'))
    assert all(len({v['midi'] for k,v in rows.items() if len(k)==1})==1 for rows in samples.values())
    return samples


def entry(rows,grace):
    result=Counter()
    # First four and second four bars. All exercise bass downbeats are explicit.
    for v in rows:
        for j in range(8):
            starts=[q for q,t in v['onsets'] if j*2880<=q<(j+1)*2880]
            if not starts:continue
            a,b=[any(0<=q-p<=grace for q in starts) for p in (j*2880,j*2880+960)]
            result[{(1,1):'both',(1,0):'first',(0,1):'second',(0,0):'neither'}[(a,b)]]+=1
    return result


def examine(samples,x,y,seed):
    import reader,keyaudit
    original=[]
    meta={}
    for code in (x,y):
        cfg=n.config(code,'harpsichord',seed)
        sample=samples[f"harpsichord {cfg['meter']} {seed}"][code]
        p=reader.chains(**cfg)
        data=reader.verified27(p)
        assert sha256(data).hexdigest()==sample['midi']
        notes,tempo,ppq=keyaudit.decode(data)
        assert ppq==960 and keyaudit.scan(notes,tempo,ppq)['passed']
        original.append((notes,tempo))
        swap=('passacaille' if code=='KC' else 'chaconne') if cfg['meter']=='3/4' else 'gigue'
        alternate=reader.verified27(reader.chains(**dict(cfg,style=swap)))
        assert alternate==data
        meta[code]=dict(midi=sample['midi'],swapped_label=swap,source=cfg['upper'],
                        sweeps=sample['sweeps'])
    (a,ta),(b,tb)=original
    assert [t for t,_ in ta]==[t for t,_ in tb]
    diff=[(t,s,r) for (t,s),(_,r) in zip(ta,tb) if s!=r]
    # Identify the first moved note in the final decoded MIDI. Later clock
    # variation is retained and quantified instead of being suppressed.
    ma=sorted((Counter(a)-Counter(b)).elements())
    mb=sorted((Counter(b)-Counter(a)).elements())
    if x=='KC':
        assert len(ma)==len(mb)==(2 if seed==28038 else 1)
        assert [v[1:] for v in ma]==[v[1:] for v in mb]
        assert all(h==2 for u,v,m,h in ma)
        assert ma[0][0]-mb[0][0]==240
        assert ma[0][1]<diff[0][0] and ma[0][2]==(77 if seed==28038 else 84)
        if len(ma)>1:assert abs(ma[1][0]-mb[1][0])==1
    else:
        assert meta['BS']['sweeps'][0]['offsets']==[0,720,960]
    scale=1000000*960
    ca,cb=map(keyaudit.clock,(ta,tb))
    end=max(q[1] for q in a+b)
    return dict(requests=meta,first_tempo_difference=diff[0][0],
                largest_period_delta_us=max(abs(x-y) for t,x,y in diff),
                largest_clock_drift_ms=round(max(abs(ca(t)-cb(t)) for t in [v[0] for v in ta]+[end])/scale*1000,5),
                first_contact_ticks=[ma[0][0],mb[0][0]],
                first_contact_seconds=[round(ca(ma[0][0])/scale,6),round(cb(mb[0][0])/scale,6)],
                changed_notes=[len(ma),len(mb)],same_left=all(v[3]==2 for v in ma+mb),
                same_pitch_release=sorted(v[1:] for v in ma)==sorted(v[1:] for v in mb))


def main():
    assert __debug__
    samples=verify()
    n.init()
    hits={u:{code:entry([rows[code] for name,rows in samples.items()
                            if ' 3/4 ' in name and 'control' not in name],i)
            for code in n.GROUPS['3/4']} for u,i in [('literal',0),('first_1_16_quarter',60)]}
    probes={x+'-'+str(seed):examine(samples,x,y,seed)
            for x,y,seed in [('KC','KP',28038),('KC','KP',28031),('BS','MS',28031)]}
    out=dict(entry=hits,probes=probes)
    (HERE/'audit.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
    print(hits)
    print({k:{name:value for name,value in v.items() if name!='requests'} for k,v in probes.items()})


if __name__=='__main__':
    main()
