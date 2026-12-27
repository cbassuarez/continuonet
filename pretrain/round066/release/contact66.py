"""Only relative geometry over an actual verified undivided bass. Preserve no note sequences."""
from pathlib import Path
from collections import Counter,defaultdict
from bisect import bisect_left
from hashlib import sha256
import gzip,json,sys
import numpy as np
D=Path(__file__).resolve().parent;PRE=D.parents[1];L=PRE.parent/'local/round066/release'
def sha(p):return sha256(p.read_bytes()).hexdigest()
def check():
    assert __debug__ and sys.dont_write_bytecode
    assert sha(D/'PLAN.md')=='85925facc5fcf3fd3ccb8aa9c7cc2f73df3a5431cb13103af5c9f721ed1776e3'
    assert sha(PRE/'round062/contacts/collect.py')=='80c10a3e08dc3e7c5135223324f45db1c16d57127857b2a8ea5962316a46482d'

def binning(clear):
    return 0 if clear>=24000 else 2 if clear<=-12000 else 1

def rows(parts,width,skips):
    import collect
    for tag,score,cells,notes in parts:
        w,player,take=tag
        on=[x[1] for x in notes]
        assert on==sorted(on)
        for i,r in sorted(cells.items()):
            skips['spans']+=1
            if r['multi']:
                skips['divided']+=1;continue
            a,b=collect.us(r['on']),collect.us(r['end'])
            cut=max(48,r['bass']+3)
            ix=bisect_left(on,a);stop=bisect_left(on,b)
            prev=[q for q in notes[:ix] if q[0]>=cut and (q[2]>a or q[1]>a-48000)]
            lead=any(t>=a-48000 for _,t,u in prev)
            keys=[q for q in notes[ix:stop]if q[0]>=cut]
            series=list(collect.group(keys,width))
            valid=[collect.label(g,a,b,lead)in ('one','two','three')for g in series]
            last=max([a-10000000]+[q[2]for q in prev])
            run=[]
            for j,(g,h)in enumerate(zip(series,series[1:])):
                earlier=last
                last=max(earlier,max(q[2]for q in g))
                t,q=g[0][1],h[0][1]
                m=sorted(c[0]for c in g)
                n=sorted(c[0]for c in h)
                if not valid[j] or not valid[j+1]:reason='contact'
                elif q-t<63000:reason='fast'
                elif q-t>236000:reason='slow'
                elif set(m)&set(n):reason='repeat'
                else:reason=None
                if reason:
                    skips[reason]+=1;run=[]
                    continue
                skips['used']+=1
                group=q-max(z[2]for z in g)
                all_keys=q-last
                assert all_keys<=group
                offsets=lambda v: [x-m[0] for x in v]
                old=run[-1]if run else []
                first=j==0 and t-a<=120000
                record=[int(first),int(j==0),round((q-t)/1000),offsets(m),offsets(n),offsets(old),
                    min(8,len(run)),binning(group),binning(all_keys),int(group>=50000),int(all_keys>=50000)]
                yield tag,i,record,(group/1000,all_keys/1000)
                run.append(m)

def quant(seq):
    return [round(float(x),3)for x in np.percentile(seq,[0,10,25,50,75,90,100])]if seq else []
def describe(rows,skips):
    marks=defaultdict(list);sites=defaultdict(set);players=defaultdict(set)
    words=defaultdict(set)
    who=sorted(set(tag[1]for tag,i,x,z in rows))
    assert len(who)==7
    codes=defaultdict(Counter)
    for (w,p,take),i,x,duration in rows:
        first,initial,ms,m,n,o,past,y,h,f,g=x
        grp=str(w)+'|'+str(who.index(p))
        codes[grp][json.dumps(x,separators=(',',':'))]+=1
        classes=['all','entry'if first else 'other','single' if len(m)==1 else 'join',
                 'nextSingle' if len(n)==1 else 'nextJoin','brisk' if ms<=120 else 'later']
        if past>=2:classes+=['third']
        if past>=3:classes+=['fourth']
        if past>=1 and len(m)==len(n)==len(o)==1:
            classes+=['reverse'if o[0]*n[0]>0 else'through']
        for c in classes:
            group=str(w)+'|'+c
            marks[group].append((y,h,f,g,*duration))
            sites[group].add(i);players[group].add(p);words[group].add((i,take,p))
    summary={}
    for g,data in marks.items():
        y,h,f,c,u,v=zip(*data)
        summary[g]=dict(n=len(data),sites=len(sites[g]),players=len(players[g]),spans=len(words[g]),
                    group=[y.count(i)for i in range(3)],whole=[h.count(i)for i in range(3)],clear50=sum(f),
                    whole50=sum(c),groupMs=quant(u),wholeMs=quant(v),positiveMs=quant([t for t in u if t>=24]),
                    overlapMs=quant([t for t in u if t<=-12]))
    return codes,dict(omissions=skips,summary=summary)
def dump(p,res):
    text=json.dumps(res,sort_keys=True,indent=1,allow_nan=False)+'\n'
    if p.exists():assert p.read_text()==text,p
    else:p.write_text(text)
def collect_all():
    check()
    sys.path.insert(0,str(PRE/'round062/contacts'))
    import collect
    parts=collect.read()
    L.mkdir(parents=True,exist_ok=True)
    inventory={}
    for w in [12,24,36]:
        skipped=Counter()
        sample=list(rows(parts,w*1000,skipped))
        assert skipped['spans']==16122
        counts,report=describe(sample,skipped)
        raw=json.dumps(counts,sort_keys=True,separators=(',',':')).encode()
        report['sha256']=sha256(raw).hexdigest()
        path=L/(str(w)+'.json.gz')
        if path.exists():assert gzip.decompress(path.read_bytes())==raw
        else:path.write_bytes(gzip.compress(raw,mtime=0))
        inventory[str(w)]=report
        print(w,skipped,flush=True)
        if w==24:
            for g,r in sorted(report['summary'].items()):
                if g.split('|')[1]in ('all','join','third','brisk'):
                    print(g,r['n'],r['group'],r['whole'],r['whole50'],r['players'])
    dump(D/'inventory.json',dict(method=sha(Path(__file__)),widths=inventory))
if __name__=='__main__':collect_all()
