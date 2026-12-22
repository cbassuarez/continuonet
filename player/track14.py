from statistics import median
def detect(raw):
    """Follow nearby key attacks rather than globally adjacent events.
    Pitches in the immediate neighborhood interrupt a run. A chord there
    within 34 ms is ambiguous and excludes the attack from the line."""
    n=len(raw);after=[-1]*n;before=[-1]*n;amb=set();pairs={}
    for i,(m,t,d) in enumerate(raw):
        j=i+1
        while j<n:
            p,a,b=raw[j];dt=a-t
            if dt>.37:break
            if abs(m-p)<=3:
                if dt<.034:amb.update((i,j))
                if after[i]<0:after[i]=j
                before[j]=i
                break
            j+=1
    for i,(m,t,d) in enumerate(raw):
        j=after[i]
        if j<0 or i in amb or j in amb or before[j]!=i:continue
        p,a,b=raw[j];dt=a-t
        if abs(m-p) not in (1,2) or not .045<=dt<=.267 or d<.018 or b<.018:continue
        if -.075<=dt-d<=min(.125,.75*dt):pairs[i]=j
    claimed=set()
    for i,j in pairs.items():
        if i in claimed or j in claimed or raw[i][0]<46:continue
        ids=[i,j]
        while ids[-1] in pairs:
            k=pairs[ids[-1]]
            if k in claimed or raw[k][0]!=raw[ids[-2]][0]:break
            ids.append(k)
        if len(ids)<3:continue
        gaps=[round(raw[v][1]-raw[u][1],6) for u,v in zip(ids,ids[1:])]
        if median(gaps)>.214 or max(gaps)>3.4*min(gaps):continue
        claimed.update(ids)
        m,t,d=raw[i];p=raw[j][0];last=ids[-1];q,stop,gate=raw[last]
        end=after[last];following=[]
        for _ in range(4):
            if end<0 or end in amb:break
            y,x,u=raw[end];following.append([y,round(x-stop,6)])
            end=after[end]
        # Space requires a locally sustained or released ending with no
        # nearby new attack and enough recording left to observe it.
        label='unknown'
        if raw[-1][1]>stop+.32 and (after[last]<0 or raw[after[last]][1]-stop>=.315):
            label='space'
        elif last in pairs:
            r=pairs[last]
            if r in pairs:
                k=pairs[r];a,b=raw[r][0],raw[k][0]
                if (a-q)*(q-raw[ids[-2]][0])>0:
                    if (b-a)*(a-q)>0:label='through'
                    if b==q:label='back'
        left=before[i];prev=[]
        while left>=0 and t-raw[left][1]<=1.25 and len(prev)<5:
            prev.append(raw[left]);left=before[left]
        prior=[t-x[1] for x in prev]
        dg=[v-u for u,v in zip([0.]+prior,prior) if .055<v-u<.32]
        recent=median(dg) if dg else None
        def context(pos):
            l=pos-1;h=raw[pos][1];other=[]
            while l>=0 and h-raw[l][1]<.67:
                if l not in ids:other.append(raw[l])
                l-=1
            return [len(other),sum(k>q+2 and a+b>h for k,a,b in other),sum(k<q-2 and a+b>h for k,a,b in other)]
        yield dict(ids=ids,m=m,p=p,start=round(t,6),gaps=gaps,exit=label,tail=following,
             previous=round(recent,6) if recent else None,lead=prev[0][0]-m if prev else 0,
             entry=context(i),context=context(last),duration=round(gate,6))
