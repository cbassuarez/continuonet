"""Play C-sharp minor through the sampler and F minor through both score and sampler."""
import sys,json,subprocess
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
import horizon as h
from horizon import replay
OUT=ROOT/'local/round035'

def main():
    tasks=list(replay.requests())
    pins=replay.setup(h.PLAYER,tasks)
    import reader,keyaudit,record,acoustics11
    from r028 import ground28
    def reading(p):
        sec=record.clock(p)[1]
        return dict(rounds=2,bass=[sec(t) for m,t,*_ in p['bass']],length=sec(p['length']),
            notes=[[n['m'],sec(n['on']),sec(n['end']),int(rank)]
            for n,rank in zip(p['actions'],acoustics11.registered(p),strict=True)])
    original=ground28.prove
    def prove(base,trial,start,omit):
        cut,n,whole=h.bound(base,start,1)
        assert n==1 and not whole
        original(base,trial,cut,omit)
    path=OUT/'takes-study'
    path.mkdir(exist_ok=True,parents=True)
    src=dict(checkpoint=pins['checkpoint'],takes={})
    book=dict(checkpoint=pins['checkpoint'],studyOnly=True,probes=[],cases={},comparisons={})
    seen=set()
    for r in json.loads((HERE/'results.json').read_bytes())['cases']:
        if r['first']!=1 or r['baseline'] in seen:continue
        seen.add(r['baseline'])
        q=tasks[r['index']]['config']
        names=[]
        pair=[reader.chains(**q)]
        with patch.object(ground28,'prove',prove):
            pair.append(reader.chains(**q))
        paid=h.physical(*pair,2880,3840)
        assert all(r['results'][1][k]==v for k,v in json.loads(replay.encode(paid)).items())
        for arm,p,steps in zip(('ordinary','prepare'),pair,(0,1),strict=True):
            tag=q['school']+'-'+arm
            names.append(tag)
            blob=reader.verified34(p)
            assert replay.hash_bytes(blob)==r['results'][steps]['sha256']
            take=reading(p)
            src['takes'][tag]=dict(config=q,take=take,diagnostic=bool(steps))
            book['cases'][tag]=dict(seed=q['seed'],events=len(take['bass']),contacts=len(take['notes']),
                sha256=replay.hash_bytes(blob),instrument='organ',scope=steps,school=q['school'])
            (path/(tag+'.mid')).write_bytes(blob)
        book['probes'].append([*names,3,-.08,2.45,'organ'])
    assert len(seen)==2
    # This key is outside the site's address vocabulary. Keep exact notes and
    # the written key for direct sampler checks. Never substitute the default.
    (path/'keyboard.json').write_text(json.dumps(dict(src,probes=book['probes']))+'\n')
    import panel
    src['takes']={}
    book.update(probes=[],cases={},earlier={})
    carrier=json.loads((HERE.parent/'round028/frozen.json').read_bytes())['test']
    report=json.loads((HERE/'panel.json').read_bytes())['results']
    for index in (24,25,36,37):
        request=carrier[index]
        q=request['cfg']
        last=report[index]
        assert last['earlier']['selected'] and not last['earlier']['added'] and not last['earlier']['removed']
        pair=[reader.chains(**q)]
        with patch.object(ground28,'prove',prove):
            pair.append(reader.chains(**q))
        check={}
        panel.compare(*pair,2880,1440,check)
        assert all(last['earlier'][k]==v for k,v in json.loads(replay.encode(check)).items())
        names=[]
        for p,arm in zip(pair,('base','earlier'),strict=True):
            tag=q['instrument']+'-'+('major' if request['degree']=='V' else 'minor')+'-'+arm
            names.append(tag)
            blob=reader.verified34(p)
            assert replay.hash_bytes(blob)==last[arm]['midi']
            take=reading(p)
            take['rounds']=q['passes']
            src['takes'][tag]=dict(config=q,take=take,diagnostic=arm=='earlier')
            book['cases'][tag]=dict(seed=q['seed'],events=len(take['bass']),contacts=len(take['notes']),
                 sha256=replay.hash_bytes(blob),instrument=q['instrument'],school=q['school'],index=index)
            (path/(tag+'.mid')).write_bytes(blob)
        book['earlier'][names[1]]=[[
            [a for a in v['fingering']['assignments'] if (a['tick'],a['track'],a['pitch'])==tuple(key)]
            for v in pair] for key in check['earlier_changed']]
        book['probes'].append([*names,2,0,2.4,q['instrument']])
    (path/'source.json').write_text(json.dumps(src)+'\n')
    subprocess.run(['node',str(HERE.parent/'round024/pack.mjs'),str(OUT/'study')],check=True)
    packed=json.loads((path/'links.json').read_bytes())
    book['fragments']=packed['takes']
    book['rounding_ms']=packed['maxErrorMs']
    (HERE/'takes.json').write_text(json.dumps(book,indent=1)+'\n')
    links=['# R035 F minor comparisons','',
        'These saved performances use the R034 player on port 8783. The preparation option is an offline diagnostic. Listen from the first bass change in bar two through the return.','']
    for a,b,*_ in book['probes']:
        url='http://127.0.0.1:8783/labs/continuonet/#'
        links.append(f"* {a.rsplit('-',1)[0]} · [ordinary]({url+packed['takes'][a]}) · [one chord earlier]({url+packed['takes'][b]})")
    (HERE/'listen.md').write_text('\n'.join(links)+'\n')
    print(book['probes'])
if __name__=='__main__':main()
