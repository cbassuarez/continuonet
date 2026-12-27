"""Conditional keyboard timing. No event or pitch sequence leaves the process."""
from bisect import bisect_left as left,bisect_right as right
from collections import Counter,defaultdict
import json,os
from pathlib import Path
from statistics import median
import sys

for k in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS']:
    os.environ[k]='1'
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'pretrain/microrhythm'))
import pair_scan as ps
import corpus


def data():
    sources=json.loads((ROOT/'pretrain/round022/gesture/results.json').read_bytes())['sources']
    assert all(ps.digest(ROOT/k)==v for k,v in sources.items())
    path=ROOT/'local/work/acord.zip'
    takes=json.loads((ROOT/'local/work/aligned.json').read_bytes())
    raw=ps.align.readzip(path)[1]
    scores={i:corpus.prepare(s,corpus.SIG[i]) for i,s in ps.scores(path).items()}
    bars=ps.bar_map(path)
    assert len(takes)==len(raw)==175
    return takes,raw,scores,bars,sources


def one(line,on,off,m,v):
    """Walk consecutive key attacks in a two-semitone band. Refuse a continuation."""
    path=[v]
    for j in line:
        if j==v or on[j]<on[v] or abs(m[j]-m[v])>2:continue
        prev=path[-1]
        ok=(m[j]!=m[v] if len(path)==1 else m[j]==m[path[len(path)%2]])
        if not ok or on[j]-on[prev]<.045 or min(off[j]-on[j],off[prev]-on[prev])<.018:
            return 'continued' if len(path)>=3 else 'shape'
        if not -.075<=on[j]-off[prev]<=.160:
            return 'continued' if len(path)>=3 else 'gap'
        path.append(j)
    if len(path)<3:return 'plain' if len(path)==1 else 'incomplete'
    if not len(path)%2:return 'unfinished'
    # Refuse a possible competing source or destination on either side of each edge.
    for a,b in zip(path,path[1:]):
        for k in line:
            if k in path:continue
            if (0<abs(m[k]-m[b])<=2 and on[k]<=on[b]-.045 and -.075<=on[b]-off[k]<=.160 or
                0<abs(m[k]-m[a])<=2 and on[k]>=on[a]+.045 and -.075<=on[k]-off[a]<=.160):
                return 'competing'
    return path


def loose(hosts,line,active,on,m,stop):
    """Any qualifying subsequence, including false crosses. No voice attribution."""
    found=set()
    if len(active)<2:return found
    for h in hosts:
        if h not in active:continue
        for step in (-2,-1,1,2):
            last=on[h]
            count=0
            for j in line:
                if on[j]<=last or on[j]+.032>stop:continue
                if m[j]==m[h]+(step if count%2==0 else 0):
                    last=on[j]
                    count+=1
                    if count==2:found.add('loose_one_or_more')
                    if count==4:
                        found.add('loose_two_or_more')
                        break
    return found


def repeated_bound(hosts,line,active,on,off,m,stop):
    """Classify the strongest first two cycles in each loose repeated window."""
    found=set()
    candidates=[]
    for h in hosts:
        if h not in active:continue
        following=[j for j in line if on[j]>on[h] and abs(m[j]-m[h])<=2]
        if len(following)<4:continue
        path=[h]+following[:4]
        if on[path[-1]]+.032>stop:continue
        if m[path[1]]==m[h] or any(m[j]!=m[path[t%2]] for t,j in enumerate(path)):continue
        found.add('two_contiguous')
        if min(off[j]-on[j] for j in path)<.018 or min(on[y]-on[x] for x,y in zip(path,path[1:]))<.045:
            continue
        found.add('two_spaced')
        if any(not -.075<=on[y]-off[x]<=.160 for x,y in zip(path,path[1:])):continue
        found.add('two_releases')
        only_prefix=[j for j in line if j in path or not (on[j]>=on[h] and abs(m[j]-m[h])<=2)]
        if one(only_prefix,on,off,m,h)!=path:continue
        found.add('two_unambiguous')
        if len(following)>4:
            found.add('two_followed')
            candidates.append(path)
        else:found.add('two_no_more')
    return found,candidates


def intervals(tag,take,raw,seq,bars,audit,fragments):
    work=tag[0]
    ids,times=ps.verified(seq,take['groups'],raw)
    anchors=set(ids)-{None}
    m,on,dur=zip(*raw)
    off=[t+d for t,d in zip(on,dur)]
    assert on==tuple(sorted(on))
    used=set()
    for i,(a,z,q,quarters) in ps.spans(seq,times):
        audit['windows']+=1
        B=z-a
        b=seq[i]['b']
        stop=off[ids[i]]
        edge=a+.20*B
        def high(j):
            return j not in anchors and m[j]>=max(48,b+3)
        first=left(on,a-.060)
        end=left(on,z)
        line=[j for j in range(first,end) if high(j)]
        active=[j for j in range(0,right(on,edge)) if high(j) and off[j]>edge]
        hosts=[j for j in line if on[j]<=min(a+.240,edge)]
        relaxed=loose(hosts,line,active,on,m,stop)
        audit.update(relaxed)
        fragments_here=[]
        if 'loose_two_or_more' in relaxed:
            flags,fragments_here=repeated_bound(hosts,line,active,on,off,m,stop)
            audit.update(flags)
        if any(m[j]<=b+2 for j in range(right(on,a+.045),left(on,z-.045))):
            audit['competing_low']+=1
            continue
        if len(fragments_here)==1:
            prefix,=fragments_here
            host,aux,again,v2,r2=prefix
            fragments.append(dict(tag=tag,site=(work,i),B=B,lift=off[host]-a,
                                  enter=on[aux]-a,aux=dur[aux],aux2=dur[v2],first=on[again]-a,
                                  second=on[r2]-a,aux_to_host=on[again]-on[aux],
                                  cycle2=on[r2]-on[again],supplied=sum(off[j]>on[r2] for j in active if j!=host)))
        audit['hosts']+=len(hosts)
        if hosts:audit['host_windows']+=1
        if len(active)>=2 and any(h in active for h in hosts) and stop>edge:
            audit['chord_at_one_fifth']+=1
        occupied=set()
        options=[]
        for h in hosts:
            candidate=one(line,on,off,m,h)
            if isinstance(candidate,str):
                audit['host_'+candidate]+=1
                continue
            if occupied.intersection(candidate):
                audit['host_shared']+=1
                continue
            occupied.update(candidate)
            options.append(candidate)
        if len(options)>1:
            audit['multi_line']+=1
            continue
        if not options:continue
        path,=options
        if used.intersection(path):
            audit['shared_window']+=1
            continue
        used.update(path)
        h,v,r=path[0],path[1],path[-1]
        sounding=stop>=on[r]+.032
        delayed=h in active
        settled=delayed and len(active)>=2
        if settled and sounding:
            assert 'loose_one_or_more' in relaxed
            if len(path)>=5:assert 'loose_two_or_more' in relaxed
        audit['isolated']+=1
        audit['released' if not sounding else 'early' if not delayed else 'solo' if not settled else 'settled']+=1
        _,pos,bar=ps.metric(bars,q)
        joint=max([on[h],a]+[on[j] for j in active])
        supports=[j for j in active if j!=h and off[j]>on[r]]
        root=any(on[j]<a and (m[j]-b)%12==0 for j in supports)
        fresh=[j for j in active if on[j]>=a]
        chord=(len(active)==3 and len(supports)==2 and root and h in fresh
               and len(fresh)==2 and {(m[j]-b)%12 for j in fresh} in ({3,7},{4,7}))
        top=all(not any(m[k]>m[j] and on[k]<=on[j]+.035<off[k] and high(k)
                        for k in range(right(on,on[j]+.035))) for j in path)
        gaps=[on[y]-off[x] for x,y in zip(path,path[1:])]
        others=[j for j in line if j not in path and on[j]>edge]
        cycle=len(path)//2
        yield dict(tag=tag,site=(work,i),manual=take['source']!='auto',B=B,quarters=quarters,
            down=pos==0,bar=bar,last=i==len(seq)-2,bass=stop-a,host=m[h]-b,step=m[v]-m[h],
            onset=on[h]-a,lift=off[h]-a,enter=on[v]-a,aux=dur[v],again=on[r]-a,
            ret=min(off[r],z)-on[r],host_sounding=dur[h],host_until=min(off[r],z)-a,
            gap1=gaps[0],gap2=gaps[1],tail_gap=gaps[-1],overlaps=sum(t<0 for t in gaps)/len(gaps),
            tight=all(-.050<=t<=.100 for t in gaps),cycle=cycle,top=top,
            density=sum(on[k]>=a for k in line)/B,others=len(others),joint=joint-a,
            supports=len(supports),early_count=len(active),root=root,chord=chord,
            role=(m[h]-b)%12 in (3,4,7),anticipatory=on[h]<a,
            sustained=sounding,delayed=delayed,settled=settled,
            aux_typical=median(dur[j] for j in path[1::2]),inter=on[path[2]]-on[v],
            aux_total=sum(dur[j] for j in path[1::2]),operable=off[h]>=joint+.180,
            late_support=min([off[j] for j in active if j!=h]+[stop])-a,
            first_auxiliary_overlap=gaps[0]<0 or gaps[1]<0,
            into_fifth=(seq[i-1]['b']==b+1 and b%12==(dict(F=5,B=11,G=7,Dm=2,Bm=11)[corpus.KEY[work]]+7)%12) if i else False)


def extract():
    takes,raw,scores,bars,sources=data()
    audits=defaultdict(Counter)
    rows=[]
    fragments=[]
    for take in takes:
        tag=tuple(take[k] for k in ('piece','player','take'))
        w=tag[0]
        rows.extend(intervals(tag,take,raw[tag],scores[w],bars[w],audits[w],fragments))
    assert sum(c['windows'] for c in audits.values())==16122
    return rows,audits,sources,fragments


def settled(row):
    return row['sustained'] and row['settled']


def support(rows):
    count=lambda k:len({r[k] for r in rows})
    return dict(n=len(rows),sites=count('site'),takes=count('tag'),
                players=len({r['tag'][1] for r in rows}),works=len({r['tag'][0] for r in rows}))


if __name__=='__main__':
    rows,audits,sources,fragments=extract()
    for w,c in audits.items():
        here=[r for r in rows if r['tag'][0]==w]
        print(w,c)
        for n in (True,False):
            print('single' if n else 'repeat',support([r for r in here if settled(r) and (r['cycle']==1)==n]))
