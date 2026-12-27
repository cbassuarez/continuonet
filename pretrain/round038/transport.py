"""Check decisions on either side of an emitted cut and its open hand memory."""
from pathlib import Path
from copy import deepcopy
import os,sys,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from round036.continuity.check import projection

def check(cfg):
    import reader,keyaudit
    from r024.ledger24 import fingerprint
    from r030 import measured30
    from r029 import join29
    from r029.contact import contact29
    from r038 import answer38
    def solve(request=None,render=None,answer=None):
        prior=deepcopy(request)
        p=reader.chains(**cfg,continuation=request,projection=render,answer=answer)
        assert request==prior and not answer38._RESTORE.get()
        raw=reader.verified38(p)
        t=p['round024']
        if request is None:return p
        j=t['join29']
        token=j['after']
        body=token['body']
        assert fingerprint(body)==token['digest']
        assert j['before']==(request.get('after') or {}).get('digest')
        assert body['closed']==(request.get('keep') is None)
        assert contact29._valid(body['physical'])
        assert j['source']==t['sha256']
        inc,_,_=join29.portion(p,raw,request.get('keep'),render)
        offset=body['starts'][-1]
        rows=[contact29._shift(f,-offset) for f in body['physical']['rows'] if f['tick']>=offset]
        key=lambda seq:sorted((r['tick'],r['end'],r['pitch'],r['track']) for r in seq)
        assert key(inc['rows'])==key(rows) and j['notes']==len(rows)
        assert body['physical']['cut']-offset==inc['cut']
        old=measured30.checked(join29.state_of(request.get('after')))
        obs=(old+measured30.remember(p))[-measured30.WINDOW:]
        assert len(obs)==len(body['history30'])
        for a,b in zip(obs,body['history30'],strict=True):
            if a is None:assert b is None
            else:
                assert a['written']==b['written']
                assert all(abs(float(x)-float(y))<1e-9 for x,y in zip(a['x'],b['x'],strict=True))
        return p
    def run(request,render,played):
        a=solve(request,render)['round024']
        b=solve(request,render,15)['round024']
        assert b['answer38']['reference']==a['sha256']
        assert b['answer38']['status']==('played' if played else 'declined'), b['answer38']
        assert (b['sha256']!=a['sha256'])==played
        assert (b['join29']['after']!=a['join29']['after'])==played
        if not played:assert a['join29']==b['join29']
        else:
            assert a['join29']['notes']+2==b['join29']['notes']
            assert a['join29']['after']['body']['history30']!=b['join29']['after']['body']['history30']
        return b
    def bare(p):
        import bridge,record
        clock=record.clock(p)[1]
        starts=[clock(r[1]) for r in p['bass']]
        return bridge.bare(projection(p),[a['hand']=='R' for a in p['actions']],
                           starts,starts[1:]+[clock(p['length'])],[(15,0,1,'alone')],len(starts),False)
    standalone=solve(answer=15)
    native=standalone['round024']['sha256']
    assert run({},None,True)['sha256']==native
    assert run({},projection,True)['sha256']==native
    run(dict(keep=8),projection,False)
    run({},bare,False)
    result=run(dict(keep=16),projection,True)
    token=result['join29']['after']
    after=solve(dict(after=json.loads(json.dumps(token))),projection)
    bad=deepcopy(token)
    bad['body']['history30'][-1]['x'][0]=199
    try:solve(dict(after=bad),projection)
    except ValueError:pass
    else:raise AssertionError('modified past accepted')
    for mode in ('byte','float','fixed'):
        p=solve(answer={'slot':15,'rank':mode})
        assert p['round024']['answer38']['status']=='played'
        if mode!='fixed':assert p['round024']['sha256']==native
    for wrong in [dict(answer=15,study={}),dict(answer=True),dict(answer=-1),
                  dict(answer={'slot':15,'rank':'x'}),dict(answer=15,breath=True),
                  dict(answer=15,continuation={'recall':dict(event=1,lag=8,mode='recent')})]:
        try:reader.chains(**cfg,**wrong)
        except ValueError:pass
        else:raise AssertionError('unexpected combination accepted')
    altered=deepcopy(standalone)
    altered['round024']['answer38']['route']['role']=3
    try:reader.verified38(altered)
    except ValueError:pass
    else:raise AssertionError('corrupt gesture accepted')
    return dict(standalone=native,committed=token['digest'],next=after['round024']['sha256'],
                contacts=result['join29']['notes'],history=len(token['body']['history30']))

def main(player):
    os.chdir(player)
    sys.path.insert(0,str(player))
    sys.path.insert(1,str(HERE.parents[2]/"cbassuarez.github.io/public/labs/continuonet"))
    panel=json.loads((HERE/'transfer/panel.json').read_bytes())
    report=dict(player=player.name,cases={})
    for j in (10,11,14,15):
        report['cases'][j]=check(panel[j]['cfg'])
        print(j,report['cases'][j],flush=True)
    (HERE/'transport.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
