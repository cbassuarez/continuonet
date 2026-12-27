"""Written statements, sectional returns and compact memory of what actually sounded."""
from collections import Counter
from r024.ledger24 import fingerprint,evidence
from r029.join29 import require

LIMIT=8
def statements(p,keep=None):
    """Repeated text only. The finish may share the last cycle number."""
    n=len(p['bass'])
    end=keep if keep is not None else n
    starts=[s['event']for s in p['structure']if s['part']==0 and s['local']==0]
    edges=starts+[n]
    return [(a,b)for a,b in list(zip(starts,edges[1:]))[:len(p['plans'])] if b<=end and b>a]

def ticks(t):
    return round(960*t)

def at(p,j):
    return ticks(p['bass'][j][1] if j<len(p['bass'])else p['length'])

def words(p):
    """Relative bass and written parts, without player, spelling, seed or duration in seconds."""
    seq=[[] for _ in p['bass']]
    for s in p['structure']:
        seq[s['event']].append([ticks(s['d']),s['role'],sorted((x-s['b'])%12 for x in s['pcs'])])
    return seq

def identity(p,a,b,seq):
    root=p['bass'][a][0]
    return fingerprint([p['time_signature'],[[m-root,ticks(d),seq[j]]for j,(m,t,d,_)in
        enumerate(p['bass'][a:b],a)]])

def bounds(p,a,b,seq):
    """Look for a recovered head across a medial close, or an interior half close."""
    bar=ticks(p['meter'])
    first=at(p,a);stop=at(p,b)
    cuts=[a]
    if stop-first<6*bar:return [a,b]
    goals={}
    for row in p['cadential']['cadences']:
        j=p['structure'][row['arrival']]['event']
        if a<j<b:goals[j]=row['kind']
    def same(i,j):
        m,_,d,_=p['bass'][i]
        n,_,e,_=p['bass'][j]
        return (m-n)%12==0 and ticks(d)==ticks(e) and seq[i]==seq[j]
    for j in range(a+1,b):
        x=at(p,j)
        if (x-first)%bar or x-at(p,cuts[-1])<3*bar or stop-x<3*bar:continue
        # A literal arrival on the restarted head can belong to both phrases.
        if j not in goals and j-1 not in goals:continue
        k=0
        while j+k<b and a+k<j and same(a+k,j+k):k+=1
        if k>=2 and at(p,a+k)-first>=2*bar:
            cuts.append(j)
        elif (j-1 in goals and goals[j-1]in ('half','phrygian')
            and min(x-first,stop-x)>=4*bar and abs((x-first)-(stop-x))<=2*bar):
            cuts.append(j)
    return cuts+[b]

def validate(body):
    if not body or 'form106'not in body:return {}
    log=body['form106']
    require(type(log)is dict and set(log)=={'score','past'}and type(log['score'])is str
        and len(log['score'])==64 and all(x in '0123456789abcdef'for x in log['score'])
        and type(log['past'])is list and 1<=len(log['past'])<=LIMIT,'Invalid variation history')
    for r in log['past']:
        require(type(r)is list and len(r)==5 and all(type(q)is int for q in r)
            and 0<=r[0]<=4 and 0<=r[1]<=1000 and bool(r[0])==bool(r[1])
            and 0<=r[2]<=1000 and 0<=r[3]<=127 and r[4]in (0,1),'Invalid variation observation')
    return log

def past(request):
    prior=(request or {}).get('after')
    return validate(prior.get('body')if prior else None)

def describe(p,a,b):
    """Only issued contacts, including actual division and register exposure."""
    from r054.flow54 import MODES
    t=p['round024']
    join=t.get('join29')
    rows=p['fingering']['assignments']
    origin=0
    if join:
        body=join['after']['body']
        rows=body['physical']['rows'];origin=body['starts'][-1]
    keys={(r['tick']-origin,r['pitch'])for r in rows if r['track']==2 and
          at(p,a)<=r['tick']-origin<at(p,b)}
    division=set()
    span=Counter()
    for s,v in zip(p['structure'],p['voicelines'],strict=True):
        if not a<=s['event']<b:continue
        part=v.get('flow54')
        if part and all((x,key)in keys for x,key in zip(part['times'],part['pitches'],strict=True)):
            span[part['mode']]+=ticks(s['d'])
        if v.get('type')=='diminution':division.add(v['slot'])
    played=Counter(n['i']for n in p['actions'] if n['i']in division and n['hand']=='R'
            and n['kind']=='division'and (ticks(n['on']),n['m'])in keys)
    divided=sum(ticks(p['structure'][i]['d']) for i,n in played.items()if n>=2)
    kind,width=span.most_common(1)[0]if span else(None,0)
    duration=at(p,b)-at(p,a)
    move=int(any(a<=r['event']<b for r in t.get('bass104',())))
    return [MODES.index(kind)+1 if kind else 0,max(int(bool(width)),round(1000*width/duration)),
        round(1000*divided/duration),round(sum(m for _,m in keys)/len(keys))if keys else 0,move]

def commit(p,kw):
    t=p['round024']
    join=t.get('join29')
    keep=join.get('keep')if join else None
    spans=statements(p,keep)
    if not spans or max(b-a for a,b in spans)<3:return p
    seq=words(p)
    log=past(kw.get('continuation'))
    summary=[]
    for a,b in spans:
        score=identity(p,a,b,seq)
        history=log['past'] if log.get('score')==score else []
        observed=describe(p,a,b)
        summary.append(dict(first=a,stop=b,bounds=bounds(p,a,b,seq),previous=len(history),played=observed))
        log=dict(score=score,past=(history+[observed])[-LIMIT:])
    t['variation106']=summary
    if keep and spans[-1][1]==keep:
        after=join['after']
        body=after['body']
        body['form106']=log
        validate(body)
        after['digest']=fingerprint(body)
    t['evidence']=evidence(p)
    return p
