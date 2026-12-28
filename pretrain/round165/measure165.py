"""Verify each key against actual MIDI and physical finger assignments, independent of proposal search."""
from collections import Counter
from statistics import median
from pathlib import Path
from numpy.random import default_rng
import json,sys
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D),str(D.parent/'round163')]
from capture163 import load,sources,run,digest
from transfer165 import sources as fresh

def samples(version,tag):
    if tag=='previous':
        from other165 import records
        return records(version)
    return load(version,tag,sources if tag=='first'else fresh)

def stats(x):
    return [round(f(x),3)for f in (min,median,max)]if x else []

def compare(v,tag):
    from r062 import law62
    old,new=[samples(t,tag)for t in ('161',v)]
    assert old.keys()==new.keys()
    count=Counter()
    updated={}
    overlap=[];silent=[];inner=[];wait=[];firsts=set()
    for label,o in old.items():
        p=new[label]
        count['requests']+=1
        if 'failed'in p or 'failed'in o:
            assert p==o
            count['failed']+=1
            continue
        count['contacts']+=p['count']
        count['wave']+=p['mode']=='wave'
        # outside covers complete fingers outside any section, outerNotes
        # covers their issued MIDI, lower includes both bass and left supports.
        for k in p:
            if k not in ('attempts','flow','slots','midi'):assert o[k]==p[k],(label,k)
        declines=[s for s in p['attempts']if s.startswith('upper return declined')]
        count['vetoes']+=len(declines)
        count['afterVeto']+=bool(declines and o['midi']==p['midi'])
        changed=p['midi']!=o['midi']
        if not changed:
            assert p['slots']==o['slots'] and p['flow']==o['flow']
            continue
        assert p['mode']=='wave'
        if tag=='controls':assert label.endswith('-section')
        firsts.add(label.split('-')[0])
        count['changed']+=1
        strokes=[]
        sweep=[]
        for x,y in zip(o['slots'],p['slots'],strict=True):
            f=y['flow'];before=x['flow']
            count['preservedBrush']+=int('brush69'in before)
            if 'brush69'in f:sweep.append(y['s'])
            if 'reply164'not in f:
                # An earlier long bass can overlap this slot. Keep every
                # detail of the unaffected grip and its own right hand.
                assert x==y,(label,x['i'])
                continue
            for k in y:
                if k not in ('flow','all','keys'):assert x[k]==y[k],(label,k)
            mark=f['reply164']
            j,n,side=mark['window'];k=7 if n==9 else 6
            t0,t1=mark['before'][0],mark['before'][-1]
            assert before['times'][j:j+n]==mark['before']
            assert before['pitches'][j:j+n]==mark['original']
            assert f['tail64']==f['pitches'][-17:]
            for key in ('pitches','times'):
                assert f[key][:j]==before[key][:j]and f[key][j+k:]==before[key][j+n:]
            assert before['times'][-8:]==f['times'][-8:]and before['pitches'][-8:]==f['pitches'][-8:]
            def exterior(s):
                return ([z for z in s['all']if z[-1]!=2 or not t0<=z[0]<=t1],
                        [r for r in s['keys']if not t0<=r['tick']<=t1])
            assert exterior(x)==exterior(y)
            def inside(s):return sorted((t,u,m)for t,u,m,h in s['all']if h==2 and t0<=t<=t1)
            oldkeys=inside(x);newkeys=inside(y)
            assert len(oldkeys)==len(newkeys)==n and len({a for a,b,m in oldkeys})==n
            actual={}
            held={}
            for t,u,m,h in y['all']:
                if h==2 and y['a']<=t<y['b']:
                    actual.setdefault(t,[]).append(m)
                    held[t,m]=u
            assert sorted(actual)==f['times']
            assert all(held[r['tick'],r['pitch']]==r['end']for r in y['keys'])
            times=f['times'][j:j+k]
            assert times[0]==t0 and times[-1]==t1
            order=y['grip'][::-1]if side else y['grip']
            assert f['pitches'][j:j+3]==order and f['pitches'][j+k-3:j+k]==order[::-1]
            assert all(len(actual[t])==1 for t in times[:3]+times[-3:])
            assert n==6 or sorted(actual[times[3]])==y['grip']
            fingers={z['pitch']:z['finger']for z in y['keys']if z['tick']==times[3]}
            if n==9:assert len(set(fingers.values()))==3
            ms=lambda d:d*y['mpb']/960000
            for t in (times[:3],times[-3:]):
                inner.extend(ms(b-a)for a,b in zip(t,t[1:]))
            for h in range(0,n,3):
                rows=newkeys[h:h+3]
                assert sorted(m for t,u,m in rows)==y['grip']
                ring=ms(min(u for t,u,m in rows)-rows[-1][0])
                assert ring>=32
                overlap.append(ring)
                if h+3<n:
                    wait.append(ms(newkeys[h+3][0]-rows[-1][0]))
                    reset=ms(newkeys[h+3][0]-max(u for t,u,m in rows))
                    assert reset>=55
                    silent.append(reset)
            forecasts=[]
            if n==9:
                random=default_rng([p['seed'],y['s'],62236]).random(len(before['times']))
                for b in range(j+k,j+k+5):
                    prior=[actual[t]for t in f['times'][b-8:b]]
                    bits=''.join('1'if len(group)>1 else '0'for group in prior)
                    assert bits=='0'*(j+11-b)+'1'+'0'*(b-j-4)
                    moved=int(max(prior[-1])!=max(prior[-2]))
                    prob=law62.forecast(bits,moved)
                    draw=float(random[b+2])
                    forecasts.append([f['times'][b],bits,moved,prob,draw])
                    count['laterInvitations']+=draw<prob
                if v=='165':
                    assert forecasts==mark['history']
                    assert not count['laterInvitations']
            count['blocks'if n==9 else 'reversals']+=1
            count['descending'if side else 'ascending']+=1
            count['inside']+=n
            count['forecasts']+=len(forecasts)
            strokes.append(dict(slot=x['i'],event=y['s'],original=n,direction=side,
                           onset=t0,last=t1,widthMs=round(ms(t1-t0),2)))
        assert 1<=len(strokes)<=2
        points=sorted(sweep+[s['event']for s in strokes])
        assert all(b-a>=2 for a,b in zip(points,points[1:]))
        if len(strokes)>1:count['twice']+=1
        for key in o['flow']:
            if key not in ('gaps','groups','joined'):assert p['flow'][key]==o['flow'][key]
        delta=2*sum(s['original']==9 for s in strokes)
        assert p['flow']['groups']==o['flow']['groups']-delta
        assert p['flow']['joined']==o['flow']['joined']+delta
        updated[label]=dict(seed=p['seed'],strokes=strokes,previous=sweep)
    if tag!='previous':count['groundsChanged']=len(firsts)
    return dict(summary=count,widths=dict(insideStroke=stats(inner),toReturn=stats(wait),
        ringingTogether=stats(overlap),clear=stats(silent)),changed=updated,inputs=digest(old),delivered=digest(new))

def report():
    run.init('165')
    study={'trial':compare('164','first')}
    for tag in ('first','balanced','natural','controls','previous'):study[tag]=compare('165',tag)
    return study
if __name__=='__main__':
    out=report()
    for k,t in out.items():print(k,dict(t['summary']),t['widths'])
    target=D/'measurements.json'
    if '--write'in sys.argv:target.write_text(json.dumps(out,indent=1,sort_keys=True)+'\n')
    assert json.loads(target.read_bytes())==out
