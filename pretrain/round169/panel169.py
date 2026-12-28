"""Compare native R165 to one isolated insertion before the real hand commit."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from collections import Counter
from contextlib import contextmanager
from unittest.mock import patch
import inspect,json,gzip
from hashlib import sha256
from compound169 import case
from diagnose169 import L,run,PIN,D
from capture163 import verify
import placement169 as bar169

def fp(o):return sha256(json.dumps(o,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def write(label,data):
    (L/(label+'.json.gz')).write_bytes(gzip.compress(json.dumps(data,separators=(',',':')).encode(),mtime=0))
def read(label):return json.loads(gzip.decompress((L/(label+'.json.gz')).read_bytes()))

@contextmanager
def prefer(mode):
    from r119 import dance119
    if mode.startswith('proof'):
        from fixture169 import rehearsal
        with rehearsal(mode):yield
        return
    if mode=='control':
        yield
        return
    trigger="        p.log[-1]['dance119']=dict("
    inner=inspect.getsource(dance119.play)
    assert inner.count(trigger)==1
    code=inner.replace(trigger,"        net,trial,edits,family,after,gain=bar169.choose(p,i,options,count,hist,j,w,sig,(net,trial,edits,family,after,gain))\n"+trigger)
    import admit169
    if mode in ('admit','full','admit-rotate','admit-withdraw'):
        if mode=='full':code=inner
        gate="    for net,trial,edits,family,after,gain in sorted(best,"
        assert code.count(gate)==1
        code=code.replace(gate,"    best,added=admit169.review(p,i,options,count,hist,j,w,sig,stay,f,before,best,"+str(mode=='full')+")\n"+gate)
        code=code.replace("        if not accepted:continue\n","        if not accepted:continue\n        if id(trial)in added:p.log[-1]['new169']=True\n")
    env=dict(dance119.__dict__,bar169=bar169,admit169=admit169)
    exec(code,env)
    prior=bar169.earlier
    def previous(p,j,w,n):
        row=prior(p,j,w,n)
        if mode.endswith('rotate')and row:
            # Wrong phase of the actual previous complete bar.
            old=prior(p,0,w,3)if j==0 else None
            if old:return (old[1:]+old[:1])[:n]
            return row[1:]+row[:1]
        return row
    def no(*a):return 0.
    with patch.object(dance119,'play',env['play']),patch.object(bar169,'earlier',previous),patch.object(bar169,'adjustment',no if mode.endswith('withdraw')else bar169.adjustment):
        yield

def plans(label):
    if label.startswith("pin-"):label=label[4:]
    if label=='develop':
        for i,(key,bass)in enumerate((
            ('D','D3 B2 G2 A2 E3 G2 F#2:6 A2 D3'),
            ('Am','A2 D3 C3 F3 E3:# A2 G2 B2:6 E3:# A2'),
            ('F','F2 Bb2 G2 A2:6 D3 E3:6 F2 C3 F2'))):
            for rep in range(8):
                for sig,name in [('3/4','chaconne'),('3/4','passacaille'),('6/8','sicilienne')]:
                    yield f'{key}-{rep}-{name}',case(1390100+i*10+rep,key=key,bass=bass,meter=sig,style=name,
                        bpm=(82,98,115,130)[rep%4],timing='inegal'if rep%3 else 'micro',f=1 if rep%4!=2 else .5,
                        school=('couperin','continuo','diruta')[rep%3])
    else:
        from transfer169 import examples
        yield from examples(label)
def report(c):
    import reader,keyaudit,figcheck
    p=reader.chains(**c);v=verify(p,c)
    ns,tempo,ppq=keyaudit.decode(reader.verified24(p))
    clock=keyaudit.clock(tempo)
    audit=figcheck.check(c['text'],p['structure'][0]['sig'],[(m,a/960,(u-a)/960,int(h==0))for a,u,m,h in ns],.01)
    assert audit['hits']==audit['total'],(c,audit)
    assert audit['bass']['pitches_and_onsets_match']
    ads=[];flow=[];maps=[];contacts=[]
    end=round((p['structure'][-1]['t']+p['structure'][-1]['d'])*960)
    hand={(a['tick'],a['pitch']):a for a in p['fingering']['assignments']if a['track']==2}
    for idx,(s,r)in enumerate(zip(p['structure'],p['voicelines'],strict=True)):
        t,u=round(s['t']*960),round((s['t']+s['d'])*960)
        if r.get('flow54'):flow.append([idx,[q for q in ns if t<=q[0]<u]])
        d=r.get('dance119')
        if not d:continue
        changed=r.get('bar169')
        ads.append([idx,d['family'],d['keys'],changed])
        for m,a,lift,on,off in d['keys']:
            # The final keybed can legitimately extend a release through a later grip.
            contacts.append((idx,m,on,on in range(t,u)and (on,m)in hand,round(clock(on)/960000,3)))
        if changed and 'edits'in changed:maps.append([idx,changed['original'],d['keys']])
        elif r.get('new169'):maps.append([idx,[],d['keys']])
        elif changed:maps.append([idx,changed['original'],d['keys']])
    return dict(midi=v['midi'],n=len(ns),notes=ns,clock=tempo,flow=flow,entries=ads,changes=maps,contacts=contacts,
        total=audit['hits'],hands=p['fingering']['assignments'],duration=clock(end)/960000000,
        structure=fp(p['structure']),bass=fp([z for z in ns if z[-1]!=2]),exit=fp(p['cadential']['cadences']))
def comparison(old,new):
    if 'error'in old or 'error'in new:return {'error':True,'same':old==new}
    a,b=list(map(tuple,old['notes'])),list(map(tuple,new['notes']))
    allow=[]
    for i,es,fs in new['changes']:
        if not es:
            for m,t,w,y,end in fs:
                q=next((z for z in b if z[0]==y and z[2:]==(m,2)),None)
                if (t,w,m,2)in b and q:
                    b.remove((t,w,m,2));b.remove(q);b.append((t,q[1],m,2))
                allow.extend([(t,m),(y,m)])
            continue
        if len(es)!=len(fs)or bar169.variant(es)!=bar169.variant(fs):
            for r,ed in ((a,es),(b,fs)):
                for m,t,w,y,end in ed:
                    q=next((z for z in r if z[0]==y and z[2:]==(m,2)),None)
                    if (t,w,m,2)in r and q:
                        r.remove((t,w,m,2));r.remove(q);r.append((t,q[1],m,2))
                    allow.extend([(t,m),(y,m)])
            continue
        for (m,t,v,x,end),(_,_,w,y,_)in zip(es,fs,strict=True):
            for u,r in ((a,(t,v,m,2)),(b,(t,w,m,2))):
                if r in u:u.remove(r)
            for u,k in ((a,x),(b,y)):
                if any(a==k and key==m and track==2 for a,e,key,track in u):
                    z=next(z for z in u if z[0]==k and z[2:]==(m,2))
                    u.remove(z);u.append(('grip'+str(t),z[1],m,2))
            allow.extend([(t,m),(x,m),(y,m)])
    def outside(h):return [v for v in h if (v['tick'],v['pitch'])not in allow]
    return dict(same=old['midi']==new['midi'],exact=Counter(a)==Counter(b),changed=len(new['changes']),
        hands=outside(old['hands'])==outside(new['hands']),issued=all(z[3]for z in new['contacts']),
        **{k:old[k]==new[k]for k in ('n','bass','structure','clock','flow','exit','total')})
def capture(label,mode):
    jobs=list(plans(label));data={}
    v='167'if label.startswith('pin')else'165'
    spec=run.init(v)
    assert spec['checkpoint']==(PIN if v=='165'else json.loads((D.parent/'round167/candidate.json').read_bytes())['checkpoint'])
    with prefer(mode):
        for name,c in jobs:
            try:row=report(c)
            except ValueError as e:row=dict(error=str(e))
            data[name]=row
            if len(data)%24==0:print(label,mode,len(data),flush=True)
    out=dict(mode=mode,label=label,seed=spec['checkpoint'],code=sha256((D/'bar169.py').read_bytes()).hexdigest(),plans=fp(jobs),rows=data)
    write(label+'-'+mode,out)
    return out
def compare(label,modes):
    base=None
    out=[]
    for mode in modes:
        data=capture(label,mode)
        if mode=='control':base=data
        else:
            if base is None:base=read(label+'-control')
            assert base['plans']==data['plans']
            base=json.loads(json.dumps(base));data=json.loads(json.dumps(data))
            # Deserialize in-memory and saved lists identically.
            table={k:comparison(v,data['rows'][k])for k,v in base['rows'].items()}
            counts=Counter(key for row in table.values()for key,value in row.items()if value is False)
            print(mode,counts,'changed',sum(row.get('changed',0)for row in table.values()),'fail',sum('error'in row for row in table.values()))
            print('outside',[(k,v)for k,v in table.items()if not v['same'] and not v.get('exact')][:5])
            out.append([mode,table])
    if out:write(label+'-summary',out)
if __name__=='__main__':compare(sys.argv[1],sys.argv[2:])
