"""Verify actual committed and paused hands, independent of the reader's turn report."""
from pathlib import Path
from unittest.mock import patch
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
cfg,slot=cases['small']
turn=[(2880,2964,50,0),(2977,3045,48,1),(3064,3598,50,1)]


def selected(p,kind):
    rows=p['fingering']['assignments']
    out=[]
    for n in rows:
        a,b,m,t=note(n)
        if kind=='target-rest' and 2880<=a<3840:continue
        if kind=='earlier-rest' and 1920<=a<2880:continue
        if kind=='solo' and 2880<=a<3840 and t==2:continue
        if kind=='drop-aux' and (a,b,m,t)==turn[1]:continue
        if kind=='drop-return' and (a,b,m,t)==turn[2]:continue
        if kind=='short' and (a,b,m,t)==turn[2]:b-=1
        out.append((a,b,m,t))
    return out


def project(p,kind):
    _,tempo,_=keyaudit.decode(reader.verified24(p))
    clock=keyaudit.clock(tempo)
    return [[m,clock(a)/960000000,clock(b)/960000000,84] for a,b,m,t in selected(p,kind)]


def check(p,kind,keep,prior):
    tr=p['round024']
    packet=token(p)
    b=packet['body']
    j=tr['join29']
    assert j['before']==(prior and prior['digest']) and j['keep']==keep
    assert b['closed']==(keep is None) and b['stages']==1+bool(prior)
    assert b['starts']==[0]
    part=b['physical']
    cut=round(960*(p['length'] if keep is None else p['bass'][keep][1]))
    assert part['cut']==cut
    rows=part['rows']
    assert len(rows)==j['notes']
    tempo=keyaudit.decode(reader.verified24(p))[1]
    clock=keyaudit.clock(tempo)
    assert part['tempo']==[[a,u] for a,u in tempo if a<cut]
    expected=[(a,min(stop,cut),m,t) for a,stop,m,t in selected(p,kind)
              if not keep or clock(cut)-clock(a)>9600000]
    assert sorted(expected)==sorted(map(note,rows))
    actual={note(n):n for n in rows}
    status=tr.get('pince',{}).get('status','plain')
    if status=='explicit':
        assert all(x in actual for x in turn)
        assert [actual[x]['finger'] for x in turn]==[3,4,3]
    else:assert not any(x in actual for x in turn)
    if prior:
        old=prior['body']['physical']
        pause=j['pause_ms']
        start=old['cut']+pause
        t=old['tempo']+([[old['cut'],960000]] if pause else [])+[[a+start,u] for a,u in part['tempo']]
        def shift(n):
            q=copy.deepcopy(n)
            q['tick']+=start
            q['end']+=start
            if 'transfer' in q:
                q['transfer']['start']+=start
                q['transfer']['end']+=start
            return q
        verify(old['rows']+[shift(n) for n in rows],t)
        assert b['history30'][:1]==prior['body']['history30']
    assert len(b['history30'])==(keep or len(p['bass']))+bool(prior)
    if kind=='target-rest':assert b['history30'][2+int(bool(prior))] is None
    return b


def main(path):
    global reader,keyaudit
    pin=init(path)
    import reader,keyaudit
    from r024.bank import turn24
    from r031 import commit31
    from r043 import rehearse43
    from r042 import memory42
    from r044 import back44
    from r046 import lead46
    from r024.ledger24 import fingerprint
    def clean():
        assert commit31._window.get()==(None,None) and not rehearse43.fresh()
        assert memory42._active.get() is None and back44._active.get() is None and not lead46._retry.get()
    rows=[]
    stage=reader.chains(**cfg,continuation={'keep':1})
    prior=copy.deepcopy(token(stage))
    frozen=copy.deepcopy(prior)
    def pair(kind,keep,expect,after=False,ranked=False):
        args=dict(cfg,continuation=dict(keep=keep,after=prior if after else None))
        if kind!='raw':args['projection']=lambda p:project(p,kind)
        a=reader.chains(**args)
        clean()
        b=reader.chains(**args,pince={} if ranked else dict(event=slot))
        clean()
        va,vb=describe(a),describe(b)
        isolate(a,b)
        left,right=[check(z,kind,keep,prior if after else None) for z in (a,b)]
        log=b['round024']['pince']
        assert vb['status']==expect,(kind,vb,log)
        assert all(left[k]==right[k] for k in left if k!='physical')
        if expect=='declined':assert token(a)==token(b)
        ja,jb=(z['round024']['join29'] for z in (a,b))
        assert all(ja[k]==jb[k] for k in ('edits','resolved','pause_ms','keep','before'))
        assert prior==frozen
        row=dict(kind=kind,keep=keep,after=after,ranked=ranked,pause=jb['pause_ms'],status=vb['status'],
                 history=fingerprint(right['history30']),token=token(b)['digest'],notes=jb['notes'])
        print(kind,keep,after,ranked,expect,jb['pause_ms'],flush=True)
        rows.append(row)
        return b
    for kind in ['raw','identity','solo','earlier-rest','target-rest','drop-aux','drop-return','short']:
        pair(kind,3,'explicit' if kind in ('raw','identity','solo','earlier-rest') else 'declined')
    pair('raw',2,'declined')
    pair('raw',2,'declined',ranked=True)
    pair('raw',3,'explicit',ranked=True)
    pair('target-rest',None,'declined')
    pair('raw',2,'declined',after=True)
    pair('target-rest',3,'declined',after=True)
    q=pair('raw',3,'explicit',after=True)
    assert q['round024']['join29']['pause_ms']>0
    bad=[]
    def reject(name,fn):
        try:fn()
        except ValueError:bad.append(name)
        else:raise AssertionError(name)
        clean()
    for k in ('finger','turn','token','history','time'):
        x=copy.deepcopy(q)
        tr=x['round024']
        if k=='finger':tr['pince']['fingers'][1]=1
        elif k=='turn':tr['pince']['status']='declined'
        elif k=='token':tr['join29']['after']['body']['physical']['rows'][0]['end']-=1
        elif k=='history':tr['join29']['after']['body']['history30']=[]
        else:tr['join29']['pause_ms']+=1
        reject(k,lambda:reader.verified24(x))
    forged=copy.deepcopy(prior)
    forged['body']['physical']['rows'][0]['end']-=1
    reject('stale token',lambda:reader.chains(**cfg,pince=dict(event=slot),continuation=dict(after=forged)))
    reject('invalid cut',lambda:reader.chains(**cfg,pince=dict(event=slot),continuation=dict(keep=True)))
    class Cancel(Exception):pass
    def stop(p,log):
        assert commit31._window.get()[0]==3 and log['status']=='explicit'
        raise Cancel
    args=dict(cfg,pince=dict(event=slot),continuation=dict(keep=3,after=prior))
    with patch.object(commit31,'projected',stop):
        try:reader.chains(**args)
        except Cancel:pass
        else:raise AssertionError('cancel')
    clean()
    z=reader.chains(**args)
    assert token(z)==token(q) and describe(z)==describe(q) and prior==frozen
    clean()
    out=dict(seal=pin,script=sha(Path(__file__).read_bytes()),common=sha((D/'common.py').read_bytes()),
             rows=rows,rejections=bad,cancelled_and_reentered=True)
    (D/(pin[:12]+'-stream.json')).write_text(json.dumps(out,indent=1)+'\n')
if __name__=='__main__':main(sys.argv[1])
