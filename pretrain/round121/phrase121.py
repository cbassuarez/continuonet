"""Long divisions belong to sections. On a return, consult the last hand performance."""
from r083 import intent83
from r106 import form106
from r110 import divide110
from r113 import passage113

def moving(p,i,amount):
    """Only lengthen an already invited diminution, in a moving part of the bass."""
    e=p.env;s=e.sl[i]
    if (amount<.75 or s.d<max(3,e.meter) or p.kb.sec(p.b-p.a)<2.3 or
        not p.log[-1].get('passage113') or i in p.kb.cad.land or i in p.kb.cad.starts or
        getattr(s,'approach',None) or getattr(s,'arrival',None)):return False
    for neighbor in e.sl[max(0,i-1):i]+e.sl[i+1:i+2]:
        if neighbor.b==s.b:return False
    return True

def earlier(p,i):
    """Actual earlier statement. Do not read the preview bass or proposed notes."""
    request=passage113._request.get()
    if not request:return
    _,cont=request
    e=p.env
    if e.cycles<2 and not cont.get('after'):return
    t=passage113.shape(e)
    seq=form106.words(t)
    pairs=form106.statements(t,cont.get('keep'))
    for n,(a,b)in enumerate(pairs):
        if not a<=e.sl[i].event<b or b-a<3:continue
        ident=form106.identity(t,a,b,seq)
        offset=p.a-form106.at(t,a)
        width=p.b-p.a
        if n:
            x,y=pairs[n-1]
            if form106.identity(t,x,y,seq)!=ident:return
            left=form106.at(t,x)+offset
            contacts=[(q['a']-left,q['m'])for q in p.kb.notes if q['hand']=='R'and left<=q['a']<left+width]
            kind='within'
        else:
            previous=form106.past(cont)
            if previous.get('score')!=ident:return
            body=cont['after']['body'];hand=body['physical']
            start=body['starts'][-1]
            if hand['cut']-start!=form106.at(t,b)-form106.at(t,a):return
            left=start+offset
            contacts=[(q['tick']-left,q['pitch'])for q in hand['rows']
                      if q['track']==2 and left<=q['tick']<left+width]
            kind='across'
        if len(contacts)>=3:return kind,sorted(contacts)
        return

def near(p,c,contacts):
    """The initial chord can be carried, spread or placed. Compare the new keys."""
    notes=[(x-p.a,m)for x,m in zip(c['attack'][1:],c['keys'][1:],strict=True)if p.a<=x<p.b]
    if len(notes)<3 or len(set(c['keys']))<3:return 0.
    rest=list(contacts);close=0
    tolerance=min(134,max(36,p.kb.ticks(.088)))
    for t,m in notes:
        available=[(abs(a-t),j)for j,(a,k)in enumerate(rest)if m==k and abs(a-t)<=tolerance]
        if not available:continue
        _,j=min(available)
        rest.pop(j);close+=1
    return close/len(notes)if close>=3 else 0.

def worth(p,i):
    if not passage113._request.get() or i in p.kb.cad.starts or i in p.kb.cad.land:return False
    e=p.env;s=e.sl[i]
    return (not s.part and not e.score[s.event]['multi']and not e.carry[i]and not p.log[-1].get('prior')
        and not getattr(s,'sixth19',None)and not getattr(s,'to_end',False)and not intent83.prior(i)
        and not getattr(s,'hemi',0)and i not in p.hide_rhythm and i not in p.meter_mask and p.depth
        and i not in p.block_scale and i not in p.deny15 and i not in p.omit)

def alternative(p,i,cands,idx,draw):
    if len(cands)<2 or not worth(p,i):return idx
    c=cands[idx]
    if len(c['keys'])<4 or c.get('twice')or c.get('revive'):return idx
    data=earlier(p,i)
    if not data:return idx
    kind,old=data
    same=near(p,c,old)
    if same<.72:return idx
    best=idx;top=0.
    for j,q in enumerate(cands):
        if (j==idx or draw[j]<draw[idx]-2.65 or not divide110.preserve(c,q)
            or q.get('twice')or q.get('revive')or len(q['keys'])<3
            or abs(len(q['keys'])-len(c['keys']))>max(2,len(c['keys'])//3)):continue
        new=near(p,q,old)
        if new>=.55:continue
        score=2.65*(same-new)+float(draw[j]-draw[idx])-.22*abs(len(c['keys'])-len(q['keys']))
        if score>top:best=j;top=score
    if best!=idx:
        q=cands[best]
        p.log[-1]['answer121']=dict(history=kind,former=list(c['keys']),proposed=list(q['keys']),
            earlier=len(old),shared=round(same,4),overlap=round(near(p,q,old),4))
    return best

def try_answer(p,i,idx,cands,events):
    """Try another member of the very same draw, then defer to the original if denied."""
    draw=getattr(p,'pending110',None)
    if draw is None or len(draw)!=len(cands) or int(draw.argmax())!=idx:return False
    new=alternative(p,i,cands,idx,draw)
    if new==idx:return False
    if p.perform_choice(i,cands[new],events):return True
    row=p.log[-1]
    row['answer121']['withdrawn']=row.pop('rejection','refused')
    return False

def score(p,i,scored):
    """Avoid turning in place for a whole bar. Retain the playable fallback set."""
    def value(pair):
        merit,c=pair
        q=c['keys']
        quick=sum(x==z for x,z in zip(q,q[2:]))
        loops=sum(q[j:j+4]==q[j+4:j+8]for j in range(len(q)-7))
        return merit-.52*quick-1.7*loops-.07*max(0,len(q)-10)
    rank=[value(pair)for pair in scored]
    if not rank:return []
    choices=[c for _,c in scored]
    first=max(range(len(rank)),key=rank.__getitem__)
    new=alternative(p,i,choices,first,rank)
    if new!=first:rank[new]=rank[first]+.01
    return list(zip(rank,choices))
