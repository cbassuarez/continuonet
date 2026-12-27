"""Compare both actual generations of the R030 handoff experiment."""
import json,sys,os,subprocess
from pathlib import Path
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'
def load(f):return json.loads(f.read_bytes())
def save(f,v):f.write_text(json.dumps(v,indent=1)+'\n')
def capture(player):
    os.chdir(player)
    sys.path.insert(0,str(player))
    import reader
    from r024.ledger24 import fingerprint
    source=load(L/'round030/takes-player-aaf652a923e2/source.json')['takes']
    rows={}
    for name,r in source.items():
        if not name.startswith('earlier-'):continue
        stages=[]
        token=None
        for cfg in r['requests']:
            def play(c):
                p=reader.chains(**dict(cfg,continuation=dict(c,after=token)))
                reader.verified52(p)
                hand=p['round024']['join29']
                assert hand['before']==(token['digest'] if token else None)
                assert hand['after']['digest']==fingerprint(hand['after']['body'])
                return hand
            cont=cfg['continuation']
            j=play(cont)
            out=dict(midi=j['source'],pause=j['pause_ms'],hand=j['after'])
            if 'recall' in cont:
                out['silenced']=play(dict(cont,recall=dict(cont['recall'],mode='cue-muted')))['source']
            stages.append(out)
            token=j['after']
        rows[name]=stages
    save(L/'round053'/(player.name+'-hands.json'),rows)
def main(player):
    old=L/'round052/player-1b2a8b9c5ff3'
    for path in (old,player):
        subprocess.run([sys.executable,'-IB',__file__,str(path),'capture'],check=True)
    a,b=[load(L/'round053'/(p.name+'-hands.json')) for p in (old,player)]
    assert a.keys()==b.keys() and len(a)==12
    result=dict(archive=load(player/'r053/manifest.json')['sha256'],rows=0,changed_digest=0,
                observations=0,max_error=0.,pairs={})
    for name,stages in a.items():
        for before,after in zip(stages,b[name],strict=True):
            assert before['midi']==after['midi'] and before['pause']==after['pause']
            assert before.get('silenced')==after.get('silenced')
            l,r=before['hand'],after['hand']
            result['rows']+=1
            result['changed_digest']+=int(l['digest']!=r['digest'])
            x,y=l['body'],r['body']
            assert dict(x,history30=[])==dict(y,history30=[])
            for u,v in zip(x['history30'],y['history30'],strict=True):
                if not u:assert v is None;continue
                assert u['written']==v['written']
                result['observations']+=1
                xs,ys=u['x'],v['x']
                for i in (0,2,3):assert xs[i]==ys[i]
                for i in (1,4):
                    error=abs(float(xs[i])-float(ys[i]))
                    result['max_error']=max(result['max_error'],error)
                    assert error<2**-37+1e-14
        if name.endswith('-stroke'):
            t=b[name];s=b[name[:-6]+'plain']
            aa,bb=s[-2]['hand']['body'],t[-2]['hand']['body']
            assert dict(aa,history30=None)==dict(bb,history30=None)
            assert [i for i,(u,v) in enumerate(zip(aa['history30'],bb['history30'],strict=True)) if u!=v]==[1]
            assert s[-1]['midi']!=t[-1]['midi'] and s[-1]['silenced']==t[-1]['silenced']
            result['pairs'][name]=dict(plain=s[-1]['midi'],stroke=t[-1]['midi'],silenced=s[-1]['silenced'])
    assert result['rows']==44 and len(result['pairs'])==6
    save(D/'returns.json',result)
    print(result['rows'],result['changed_digest'],result['max_error'])
if __name__=='__main__':
    player=Path(sys.argv[1]).resolve()
    if len(sys.argv)>2:capture(player)
    else:main(player)
