"""Observe sealed keyboard readers through the normal worker with the existing native call recorder."""
from hashlib import sha256
from pathlib import Path
import json,sys,time,gzip
D=Path(__file__).resolve().parent
STUDY=D.parent
ROOT=STUDY.parents[1]
L=ROOT/'local'/STUDY.name/D.name
sys.path.insert(0,str(STUDY))
from play168 import mount,play
from corpus168 import rows,identity
from holds168 import EXERCISES
from mixed168 import MIXED
from study168 import digest

SEALED={
    '167':'bafd476796cacc2271b9540b4e5d3b2cd185413ad2664d59e2ea288ba94f56d3',
    '172':'17930332b76222bc6fa1cf438285b03e1521faa91eb090478ff212122af8c747',
}
PANELS=('fresh','controls','matched','mixed','holds','dev')


def inputs(panel):
    if panel in ('fresh','dev','controls'):
        pin=json.loads((STUDY/'evidence.json').read_bytes())['methods'][panel]['input']
        assert identity(panel)==pin
        yield from rows(panel)
        return
    if panel=='matched':
        # Match each written 5/3 control with its 6 variant on the very same performance seed.
        controls={tag:cfg for tag,cfg,i in rows('controls')}
        for tag,cfg,i in rows('controls'):
            if tag.endswith('-53'):
                name=tag[:-3]
                yield name+'-6S',dict(cfg,text=controls[name+'-6']['text']),i
        return
    if panel=='holds':
        for i,(name,key,text) in enumerate(EXERCISES):
            for j in range(16):
                cfg=dict(text=text,key=key,meter='4/4',passes=1,
                    instrument='harpsichord'if j%3 else 'organ',bpm=(72,86,102,64)[j%4],style='air',
                    timing='micro',school='couperin',seed=1379100+i*16+j,florid=(1.,.5,1.,.75)[j//4],
                    closing='key',tries=1)
                yield name+'-'+str(j),cfg,1
        return
    assert panel=='mixed'
    for q,(name,key,text) in enumerate(MIXED):
        for i in range(8):
            cfg=dict(text=text,key=key,meter='3/4'if q in (1,2) else '4/4',passes=1,
                instrument='harpsichord',bpm=(80,100)[i%2],style='air',timing='micro',
                school='couperin',seed=1379300+q*8+i,florid=1.,closing='key',tries=1)
            yield name+'-'+str(i),cfg,(1,1,3,2)[q]


def witness(p,r,i):
    import keyaudit,reader,acoustics11,figcheck,substitution15,figures
    from r029 import join29
    from r029.contact import contact29
    raw=reader.verified24(p)
    notes,tempo,q=keyaudit.decode(raw)
    assert sha256(raw).hexdigest()==r['sha256']
    assert q==960 and keyaudit.scan(notes,tempo,q)['passed']
    fingers=p['fingering']['assignments']
    assert substitution15.verify(notes,tempo,q,fingers)
    assert len(r['notes'])==len(fingers)==len(notes)
    fi=figcheck.check(p['expanded'],p['sig'],p['events'],.01)
    cp=p['counterpoint']
    checks=[len(cp['parallels']),len(cp['unprepared']),sum(x[-1] is None for x in cp['required_motion']),
         len(fi['misses']),int(not fi['bass']['pitches_and_onsets_match'])]
    keep=r.get('join29',{}).get('keep')
    phys,last,owed=join29.portion(p,raw,keep)
    # The cut can require an incoming hand reassignment. Check the accepted
    # contact witness after native contact29.solve, not the raw cropped input.
    valid_before_join=contact29._valid(phys)
    if keep is not None:
        # Original continuation exercises have no incoming hand.
        j=r['join29']
        assert j['before'] is None and j['after']['body']['starts']==[0]
        assert j['after']['body']['last']==last and j['after']['body']['owed']==owed
        actual=j['after']['body']['physical']
        assert sorted(map(contact29._note,phys['rows']))==sorted(map(contact29._note,actual['rows']))
        assert contact29._valid(actual)
        phys=actual
    else:
        assert valid_before_join,(p['seed'],'standalone contact check')
    retained=join29.sevenths(p,keep)
    join29.complete(p,retained,phys['rows'])
    clk=keyaudit.clock(tempo)
    def sec(t):return clk(t)/(q*1e6)
    tcut=phys['cut']; limit=sec(tcut)
    reg=list(map(int,acoustics11.registered(p)))
    assert reg==[n[3]for n in r['notes']]
    schedule=sorted([int(m),t,min(limit,u),reg]for m,t,u,reg in r['notes']
                    if keep is None or t<limit-.01)
    hand=sorted([n['tick'],n['end'],n['pitch'],n['track'],n['finger']]for n in phys['rows'])
    paper=sorted([m,sec(a),sec(b)]for a,b,m,_,_ in hand)
    played=sorted(row[:3]for row in schedule)
    discrepancy=max(abs(a-b)for u,v in zip(paper,played,strict=True)for a,b in zip(u,v))
    assert discrepancy<1e-9,(p['seed'],discrepancy)
    slots=[s for s in p['structure']if keep is None or s['event']<keep]
    assert all(s['event']<len(p['bass'])for s in slots)
    home=figures.keyinfo(p['key'])[1]
    return dict(midi=r['sha256'],accepted=r['seed'],proof=checks,hits=fi['hits'],fingers=digest(fingers),
                discrepancy=discrepancy,rawCutNeededSolve=not valid_before_join,
                hand=hand,contacts=digest(phys['rows']),holds=sorted([
                   (round(s['t']*q),m,a,b,f)for s in slots for a,b,m,k,f in hand
                     if k==2 and a<round(s['t']*q)<b]),last=last,owed=owed,
                audible=digest(schedule),registered=sum(n[-1]for n in schedule),rank=p['registration'],
                lead=home,slots=slots,tempo=phys['tempo'],keep=keep,cut=tcut,
                send=sorted([s['event']for s in p['structure']if keep is not None and s['event']>=keep]),
                target=i,protected=len(retained),seed=p['seed'],
                issues=[j for j,s in enumerate(slots)if s['role']=='_'and (s['b']-home)%12 in (3,4)
                        and s['degrees'].get(5)==(s['b']+7)%12 and
                        any(m%12 not in s['pcs']for m in s['voicing'])],
                written=digest([{k:v for k,v in s.items()if k!='voicing'}for s in slots]),
                route=digest(p['bass']),guides=digest([s['voicing']for s in slots]),
                pickup=digest(r['bass']),duration=round(limit*1000,4),handTotal=len(fingers))


def capture(v,panels):
    L.mkdir(exist_ok=True)
    spec,fn=mount(v)
    assert spec['after_sha256']==SEALED[v]
    start=time.monotonic()
    for panel in panels or PANELS:
        data=[]
        for tag,c,i in inputs(panel):
            key=dict(id=tag,requested=c['seed'],request=digest(c))
            r,p=play(fn,c)
            if p is None:
                data.append(dict(**key,**r))
                continue
            evidence=witness(p,r,i)
            data.append(dict(**key,**evidence))
        file=L/f'{panel}-{v}.json.gz'
        file.write_bytes(gzip.compress(json.dumps(data,separators=(',',':')).encode(),mtime=0))
        print(v,panel,len(data),sum('error'in z for z in data),sum(len(z.get('issues',[]))for z in data),round(time.monotonic()-start,1),flush=True)

if __name__=='__main__':capture(sys.argv[1],sys.argv[2:])
