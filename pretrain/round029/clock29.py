"""Rebuild cumulative fingering and MIDI from the hand records actually sent."""
from pathlib import Path
from hashlib import sha256
import json,sys,os
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from timeline29 import append,test
import keyaudit,record,substitution15
from r024.ledger24 import fingerprint


def verify(seq,events,length):
    assert test(seq)
    clock=keyaudit.clock(seq['tempo'])
    sec=lambda k:clock(k)/960000000
    assert abs(sec(seq['cut'])-length)<1e-8
    played=sorted((r['pitch'],sec(r['tick']),sec(r['end'])) for r in seq['rows'])
    scheduled=sorted((m,a,b) for m,a,b,_ in events)
    drift=max(max(abs(a-b) for a,b in zip(s,r,strict=True)) for s,r in zip(played,scheduled,strict=True))
    assert drift<1e-8
    return dict(events=len(played),transfers=sum('transfer' in r for r in seq['rows']),
                duration=length,max_error_s=drift,witness=fingerprint(seq))


def export(path,p,seq):
    # This is the complete performed stream. Never include discarded previews.
    notes=[(r['pitch'],r['tick'],r['end'],r['track']) for r in seq['rows']]
    record.midi(dict(p,plans=[]),path,[(a,None,u) for a,u in seq['tempo']],notes)
    data=path.read_bytes()
    raw=keyaudit.decode(data)
    assert raw[2]==960 and sorted(raw[0])==sorted((a,b,m,t) for m,a,b,t in notes)
    assert [list(t) for t in raw[1]]==[list(t) for t in seq['tempo']]
    assert keyaudit.scan(*raw)['passed'] and substitution15.verify(*raw,seq['rows'])
    return sha256(data).hexdigest()


def check_browser(player):
    from sequence import bridge
    from unittest.mock import patch
    import reader
    folder=player.parent
    capture=folder/((sys.argv[2] if len(sys.argv)>2 else 'live')+'.json')
    data=json.loads(capture.read_bytes())
    info=data['checkpoint']
    release=Path(os.environ.get('CONTINUONET_SITE',HERE.parents[2]/'cbassuarez.github.io'))
    site=(release/'public/labs/continuonet/bridge.py').read_bytes()
    assert sha256(site).hexdigest()==info['bridge']
    src=bridge(site)
    assert sha256(src).hexdigest()==info['transportBridge']
    assert sha256(player.with_suffix('.zip').read_bytes()).hexdigest()==info['model'] and data['passed']
    scope={}
    exec(compile(src,'bridge.py','exec'),scope)
    result=dict(checkpoint=info['checkpoint'],session=info['session'],capture=sha256(capture.read_bytes()).hexdigest(),cases={})
    for name,row in data['checks'].items():
        seq=prior=None
        takes=[]
        for j,joined in enumerate(row['joins']):
            request=next(a['config'] for a in row['sent'] if a['id']==joined['id'])
            winning=next(a['result'] for a in row['completed'] if a['id']==joined['id'])
            kw=request['continuation']
            assert kw['after']==prior
            assert kw['keep']==(None if joined['last'] else row['test']['count']*joined['rounds'])
            original=reader.chains
            found=[]
            def capture_call(**args):
                p=original(**args)
                found.append(p)
                return p
            with patch.object(reader,'chains',capture_call):
                answer=json.loads(scope['realize'](json.dumps(request)))
            p,=found
            assert reader.performance(p)['midi']==answer['sha256']==winning['sha256']
            assert answer['seed']==winning['seed'] and answer['join29']==winning['join29']
            log=winning['join29']
            prior=log['after']
            phys=prior['body']['physical']
            assert len(phys['rows'])==log['notes'] and prior['body']['starts']==[0]
            seq=append(seq,phys,log['pause_ms'])
            assert test(seq)
            approaches=[r for r in p['round024']['details']['approaches'] if not log['keep'] or r['event']<log['keep']]
            assert len(approaches)==joined['rounds'] and not any(r['faults'] for r in approaches)
            takes.append(dict(joined,arrivals=[dict(event=r['event'],degree=r['degree'],source=p['structure'][r['slot']]['voicing'],
                arrival=p['structure'][r['slot']+1]['voicing']) for r in approaches],resolved=log['resolved'],support=log.get('support')))
        result['cases'][name]=dict(verify(seq,row['scheduled'],row['length']),stages=takes,url=row['url'],
                 midi=export(folder/(name+'-worker.mid'),p,seq),bass=len(row['bass']),
                 rms_floor=min(f['rms'] for f in row['follow']),max_lag=max(f['lag'] for f in row['follow']))
        print(name,len(row['scheduled']),len(row['bass']),[x['pause_ms'] for x in takes])
    (HERE.parent/folder.name/(capture.stem+'.json')).write_text(json.dumps(result,indent=1,default=lambda x:x.item())+'\n')


if __name__=='__main__':
    os.chdir(Path(sys.argv[1]).resolve())
    sys.path.insert(0,str(HERE.parents[1]/'dev'))
    check_browser(Path.cwd())
