"""Test a requested lower turn against the exact schedule retained by the streaming job."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
import argparse,json,os,re,sys
from unittest.mock import patch
for key in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
    os.environ[key]='1'
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
INCUMBENT=ROOT/'local/round030/player-aaf652a923e2'
ARCHIVE='88711d30e072f45de4ebb057dc7f3d199b6528ba010cf86442014eb683911e06'
SITE=Path(os.environ.get('CONTINUONET_SITE',ROOT.parent/'cbassuarez.github.io'))
CONFIG=dict(text='C3:53*2 E3:6 D3:53 | G2:53*2 C3:53*2',key='C',meter=4,bpm=70,seed=813,
            school='continuo',instrument='harpsichord')
SLOT=2
# Reference performance at the third bass. Tuple components are tick, end, key and track.
TURN=((2880,2964,50,0),(2977,3045,48,1),(3064,3598,50,1))
PLAIN=(2880,3598,50,0)
KNOWN_PLAIN='c8217b5f7225b9874bee61c4cb5b72ab51427ab65228de08d6e2b86d7bc886f1'
KNOWN_TURN='ef56ba43e592f682dddff7b90425df421e2cf2eb87647e6b5dfe93bbc5a5a611'
FINGERS=[3,4,3]
EXPECTED={'event-2','ranked-2','prior-2','rest','principal-only','drop-start','drop-aux','drop-return',
          'short-return','late-aux','closed-rest','prior-rest','bridge-raw-2','bridge-rest-3'}
def digest(data):return sha256(data).hexdigest()

def setup(player):
    global reader,keyaudit,substitution15,acoustics11,record,fingerprint,bridge
    if not __debug__:raise RuntimeError('Assertions required')
    manifest,=player.glob('r0*/manifest.json')
    meta=json.loads(manifest.read_bytes())
    assert meta['sha256']==digest(json.dumps(meta['files'],sort_keys=True).encode())
    assert all(digest((player/key).read_bytes())==v for key,v in meta['files'].items())
    if player==INCUMBENT:assert digest(player.with_suffix('.zip').read_bytes())==ARCHIVE
    os.chdir(player)
    sys.path[:0]=[str(player),str(ROOT/'dev')]
    import reader,keyaudit,substitution15,acoustics11,record,sequence
    from r024.ledger24 import fingerprint
    assert Path(reader.__file__).resolve().parent==player
    src=(SITE/'public/labs/continuonet/bridge.py').read_bytes()
    script=sequence.bridge(src)
    bridge={}
    exec(compile(script,'bridge.py','exec'),bridge)
    return dict(checkpoint=meta['sha256'],site=digest(src),adapter=digest(script),
                probe=digest(Path(__file__).read_bytes()),plan=digest((HERE/'PLAN.md').read_bytes()))

def note(n):
    return n['tick'],n['end'],n['pitch'],n['track']

def view(p,kind):
    """Project without any access to the reader's interpretation of its success."""
    sec=record.clock(p)[1]
    at=lambda q:sec(round(q*960)/960)
    actions=p['actions']
    notes=[[r['m'],at(r['on']),at(r['end']),int(v)] for r,v in zip(actions,acoustics11.registered(p),strict=True)]
    bass=[at(b[1]) for b in p['bass']]
    length=at(p['length'])
    if kind in ('raw','identity'):return notes
    if kind in ('rest','other-rest'):
        return bridge['silence'](notes,bass,length,{SLOT if kind=='rest' else 3},len(bass),False)
    if kind=='solo':
        return bridge['bare'](notes,[r['hand']=='R' for r in actions],bass,bass[1:]+[length],
                              [[SLOT,0,1,'solo']],len(bass),False)
    out=[]
    for n,r in zip(notes,actions,strict=True):
        if r['event']==SLOT:
            if kind=='principal-only' and not r['bass']:continue
            if kind=='drop-start' and r['bass']:continue
            if kind=='drop-aux' and r['kind']=='lower':continue
            if kind=='drop-return' and r['kind']=='ornament' and r['hand']=='L':continue
            if kind=='short-return' and r['kind']=='ornament' and r['hand']=='L':
                n[2]=sec((round(r['end']*960)-1)/960)
            if kind=='late-aux' and r['kind']=='lower':
                n[1]=sec((round(r['on']*960)+1)/960)
        out.append(n)
    return out

def check_midi(p):
    data=reader.verified24(p)
    notes,tempo,q=keyaudit.decode(data)
    rows=p['fingering']['assignments']
    assert q==960 and keyaudit.scan(notes,tempo,q)['passed'] and substitution15.verify(notes,tempo,q,rows)
    assert sorted(note(n) for n in rows)==sorted(notes)
    return digest(data),rows

def check_schedule(p,kind,keep,prior,actual=None):
    """Independent emitted-contact oracle, counting a reused pitch only at its own times."""
    midi,full=check_midi(p)
    j=p['round024']['join29']
    assert j['source']==midi and j['keep']==keep
    assert j['before']==(prior and prior['digest'])
    state=j['after']['body']
    assert fingerprint(state)==j['after']['digest']
    assert state['closed']==(keep is None) and state['stages']==1+int(bool(prior))
    assert state['starts']==[0]
    part=state['physical']
    cut=part['cut']
    expected_cut=round((p['bass'][keep][1] if keep else p['length'])*960)
    assert cut==expected_cut
    rows=part['rows']
    assert j['notes']==len(rows)
    raw=sorted(note(n) for n in rows),part['tempo'],960
    assert keyaudit.scan(*raw)['passed'] and substitution15.verify(*raw,rows)
    time=keyaudit.clock(part['tempo'])
    sec=lambda t:time(t)/960000000
    emitted=sorted((m,sec(a),sec(b)) for a,b,m,h in raw[0])
    projected=actual if actual is not None else view(p,kind)
    delivered=sorted((m,t,min(u,sec(cut))) for m,t,u,o in projected if not keep or t<sec(cut)-.01)
    assert len(delivered)==len(emitted)
    err=max((max(abs(t-a),abs(u-b)) if m==k else float('inf')
             for (m,t,u),(k,a,b) in zip(delivered,emitted,strict=True)),default=0)
    assert err<1.e-8
    present={note(n):n for n in rows}
    matching=[n in present for n in TURN]
    claimed=p['round024'].get('pince',{})
    active=claimed.get('status')=='explicit'
    if active:
        assert claimed['event']==SLOT and claimed['fingers']==FINGERS
        assert midi==KNOWN_TURN
        assert all(n in set(map(note,full)) for n in TURN)
    if all(matching):
        assert [present[n]['finger'] for n in TURN]==FINGERS
        assert all(present[n]['hand']=='L' for n in TURN)
    return dict(status=claimed.get('status','plain'),full=midi,retained=j['after']['digest'],
                count=len(rows),contacts=matching,heard=all(matching),claim=active,
                last_left=[list(n) for n in raw[0] if n[3]!=2 and n[0]>=2880 and n[0]<3840],
                complete_source=all(n in set(map(note,full)) for n in TURN),cut=cut,
                pause_ms=j['pause_ms'],error_seconds=err)

def through_bridge(cfg,kind):
    edits={'rest':dict(silent=[SLOT]),'solo':dict(hands=[[SLOT,0,1,'solo']]),'raw':{}}[kind]
    calls=[]
    native=reader.chains
    def observe(**options):
        p=native(**options)
        calls.append(p)
        return p
    with patch.object(reader,'chains',observe):
        result=json.loads(bridge['realize'](json.dumps(dict(cfg,tries=1,**edits))))
    if 'error' in result:
        assert not calls
        raise RuntimeError(result['error'])
    p,=calls
    assert result['seed']==CONFIG['seed'] and result['sha256']==p['round024']['sha256']
    assert result['join29']==json.loads(json.dumps(p['round024']['join29']))
    return p,result['notes']

def play(cfg,kind,adapter):
    if adapter:return through_bridge(cfg,kind)
    if kind=='raw':return reader.chains(**cfg),None
    return reader.chains(**cfg,projection=lambda p:view(p,kind)),None

def test(name,keep,expect,*,kind='raw',prior=None,request='event',adapter=False,instrument='harpsichord'):
    cfg=dict(CONFIG,instrument=instrument,continuation=dict(keep=keep,after=prior))
    ref,actual=play(cfg,kind,adapter)
    plain=check_schedule(ref,kind,keep,prior,actual)
    plain_projected=actual if actual is not None else view(ref,kind)
    assert not plain['claim'] and not plain['heard']
    if instrument=='harpsichord':assert plain['full']==KNOWN_PLAIN
    cfg.update(pince={'event':SLOT} if request=='event' else {})
    row=dict(name=name,keep=keep,expect=expect,kind=kind,prior=bool(prior),request=request,adapter=adapter,
             plain_digest=plain['retained'])
    try:
        p,actual=play(cfg,kind,adapter)
    except (reader.NoReading,ValueError,RuntimeError) as exc:
        assert expect=='remove' and re.search('pinc|turn|ornament|project|schedul|contact',str(exc),re.I),str(exc)
        return dict(row,status='refused',reason=str(exc)[:300])
    r=check_schedule(p,kind,keep,prior,actual)
    row.update(r)
    row['unchanged']=r['retained']==plain['retained']
    row['same_plain']=all(ref[k]==p[k] for k in ('fingering','actions','registration')) and (
        ref['round024']['join29']['after']==p['round024']['join29']['after'] and
        r['full']==plain['full'] and (actual if actual is not None else view(p,kind))==plain_projected)
    row['leak']=r['claim'] and not r['heard']
    if expect=='sound':
        assert r['claim'] and r['heard'] and not row['unchanged']
    elif row['leak']:
        assert expect in ('remove','cut')
    else:
        assert r['status']=='declined' and not r['claim'] and not r['heard']
        assert r['full']==plain['full'] and row['unchanged'] and not r['complete_source']
        assert row['same_plain']
        log=p['round024']['pince']
        row['reason']=[d.get('reason') for d in log.get('decisions',[]) if d.get('event')==SLOT]
        assert any(row['reason']),log
    return row

def controls():
    base=reader.chains(**CONFIG)
    turned=reader.chains(**CONFIG,pince=dict(event=SLOT))
    assert check_midi(base)[0]==KNOWN_PLAIN and check_midi(turned)[0]==KNOWN_TURN
    a={note(r):r for r in check_midi(base)[1]}
    b={note(r):r for r in check_midi(turned)[1]}
    assert [b.pop(n)['finger'] for n in TURN]==FINGERS and a.pop(PLAIN)['finger']==FINGERS[0]
    assert a==b
    assert keyaudit.decode(reader.verified24(base))[1:]==keyaudit.decode(reader.verified24(turned))[1:]
    assert turned['registration']==base['registration']
    return dict(plain=KNOWN_PLAIN,turn=KNOWN_TURN,unchanged_assignments=len(a))

def execute():
    prior=reader.chains(**CONFIG,continuation=dict(keep=1))['round024']['join29']['after']
    for req in ('event','ranked'):
        for keep in (2,3,None):
            yield test(req+'-'+str(keep),keep,'cut' if keep==2 else 'sound',request=req)
    yield test('prior-2',2,'cut',prior=prior)
    yield test('prior-3',3,'sound',prior=prior)
    yield test('organ',3,'guard',instrument='organ')
    for kind in ('identity','solo','other-rest'):
        yield test(kind,3,'sound',kind=kind)
    for kind in ('rest','principal-only','drop-start','drop-aux','drop-return','short-return','late-aux'):
        yield test(kind,3,'remove',kind=kind)
    yield test('closed-rest',None,'remove',kind='rest')
    yield test('prior-rest',3,'remove',kind='rest',prior=prior)
    for kind,keep,expect in [('raw',2,'cut'),('raw',3,'sound'),('solo',3,'sound'),('rest',3,'remove')]:
        yield test('bridge-'+kind+'-'+str(keep),keep,expect,kind=kind,adapter=True)

def main():
    args=argparse.ArgumentParser()
    args.add_argument('player',nargs='?',type=Path,default=INCUMBENT)
    args.add_argument('--strict',action='store_true',help='Require zero leaks even on R030')
    args=args.parse_args()
    path=args.player.resolve()
    pins=setup(path)
    uncontinued=controls()
    rows=[]
    for row in execute():
        rows.append(row)
        print(row['name'],row['status'],row.get('contacts'),row.get('unchanged'),flush=True)
    leaks=[r['name'] for r in rows if r.get('leak')]
    out=dict(pins=pins,config=CONFIG,uncontinued=uncontinued,status=Counter(r['status'] for r in rows),leaks=leaks,rows=rows)
    target=HERE/(pins['checkpoint'][:12]+'.json')
    target.write_text(json.dumps(out,indent=1,sort_keys=True)+'\n')
    print(len(rows),'checks,',len(leaks),'false applications',target,flush=True)
    if args.strict or path!=INCUMBENT:assert not leaks,leaks
    else:assert set(leaks)==EXPECTED,leaks

if __name__=='__main__':main()
