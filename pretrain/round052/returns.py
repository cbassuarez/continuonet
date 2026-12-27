"""Re-issue both halves of the R030 positive returns and interrupt the treatment history."""
from pathlib import Path
import json,os,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from actual import compare
D=Path(__file__).resolve().parent
ROOT=D.parents[1]

def load(p):return json.loads(p.read_bytes())

def main(player):
    cases=load(D.parent/'round030/takes.json')['cases']
    src=load(ROOT/'local/round030/takes-player-aaf652a923e2/source.json')['takes']
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader
    from r030 import measured30
    from r024.ledger24 import fingerprint
    result=dict(checkpoint=load(player/'r052/manifest.json')['sha256'],pairs={})
    def issue(cfg,token):
        req=dict(cfg['continuation'],after=token)
        p=reader.chains(**dict(cfg,continuation=req))
        reader.verified52(p)
        j=p['round024']['join29']
        assert j['source']==p['round024']['sha256']
        assert j['before']==(token['digest'] if token else None)
        if p.get('strokes24',{}).get('automatic52'):
            original=reader.chains(**dict(cfg,continuation=req,stroke=dict(mode='off')))
            older=original['round024']['join29']
            change=compare(original,p)
            change.update(old_digest=older['after']['digest'])
            row['timing'][len(row['played'])]=change
        return j, p.get('strokes24',{}).get('status')
    for name,r in src.items():
        if not name.startswith('earlier-') or not name.endswith('-stroke'):continue
        a,b=name[:-6]+'plain',name
        plain,stroke=src[a]['requests'],r['requests']
        row=dict(timing={},played=[],matched=[],token=[],history=[])
        prev=[None,None]
        lag=stroke[-1]['continuation']['recall']['lag']
        for i,(base,test) in enumerate(zip(plain,stroke,strict=True)):
            js=[]
            for k,(tag,cfg) in enumerate([(a,base),(b,test)]):
                j,log=issue(cfg,prev[k])
                old=cases[tag]['parts'][i]
                row['played'].append(j['source'])
                row['matched'].append(j['source']==old['source'] and j['pause_ms']==old['pause'])
                row['token'].append(j['after']['digest']==old['hand'])
                pos=len(row['played'])-1
                if not row['matched'][-1] or not row['token'][-1]:
                    delta=row['timing'][pos]
                    assert delta['source']==old['source'] and delta['old_digest']==old['hand']
                if log:row['status']=log
                js.append(j)
            if i==len(stroke)-1:
                row['changed']=js[0]['source']!=js[1]['source']
                inputs=[measured30.checked(x['body']) for x in prev]
                assert len(inputs[0])==len(inputs[1])==lag
                row['old_difference']=[k for k,(u,v) in enumerate(zip(*inputs)) if u!=v]
                for t in prev:
                    assert t['digest']==fingerprint(t['body'])
                row['same_hand']=dict(prev[0]['body'],history30=[])==dict(prev[1]['body'],history30=[])
                assert base==test
                ablated=dict(base,continuation=dict(base['continuation'],recall=dict(base['continuation']['recall'],mode='cue-muted')))
                row['ablated']=[issue(ablated,p)[0]['source'] for p in prev]
            else:
                row['history'].append(js[0]['after']['body']['physical']==js[1]['after']['body']['physical'])
            prev=[j['after'] for j in js]
        result['pairs'][name]=row
        print(name,row['status'],row['changed'],sum(row['matched']),len(row['matched']),row['old_difference'],row['ablated'][0]==row['ablated'][1],flush=True)
    assert len(result['pairs'])==6
    (D/'returns.json').write_text(json.dumps(result,indent=1)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
