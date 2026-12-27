"""Where can a path rejoin the original positions after a promised note?"""
from pathlib import Path
from unittest.mock import patch
import json,gzip,sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'round129'))
from check129 import run,L,generate

def reach(e,prior):
    import voices
    from r029 import join29
    layers,edges,_=e.graph
    prefix={(a,):[u] for a,u in enumerate(layers[0]) if join29.exact(prior,e.sl[0],u)}
    start=list(prefix.values())
    counts=[]
    for i in range(1,min(7,len(layers))):
        partial={}
        for key,path in prefix.items():
            for j,v in enumerate(layers[i]):
                if edges[i-1][key[-1],j]<=0:continue
                extension=path+[v]
                cp=voices.audit(e.sl[:i+1],extension)
                if cp['parallels']or cp['unprepared']or any(r[-1]is None for r in cp['required_motion']):continue
                partial[key[-1],j]=extension
        matches=[]
        for path in partial.values():
            if path[-1]!=e.path[i]:continue
            cp=voices.audit(e.sl,path+e.path[i+1:])
            if not cp['parallels']and not cp['unprepared']and all(r[-1]is not None for r in cp['required_motion']):
                matches.append(path)
        counts.append([i,len(partial),len(matches)])
        prefix=partial
    return dict(old=prior['last']['grip'],owed=prior['owed'],start=start,positions=e.path[:6],paths=counts)

def main():
    spec=run.init('134')
    import reader
    from r129 import entrance129
    native=entrance129.through
    out={}
    for tag in ('fresh','later','reserve','minor'):
        old=json.loads(gzip.decompress((L/f'134-{tag}.json.gz').read_bytes()))['jobs']
        for id,a,b in generate(tag):
            if 'failed'not in old[id]:continue
            p=reader.chains(**a)
            request=dict(b,continuation=dict(after=p['round024']['join29']['after'],keep=None))
            paths=[]
            def through(player,prior,protect,layout):
                if not paths:paths.append(reach(player.env,prior))
                return native(player,prior,protect,layout)
            with patch.object(entrance129,'through',through):
                try:reader.chains(**request)
                except ValueError:pass
                else:raise AssertionError(id)
            out[tag+'-'+id]=paths
            if paths:print(tag,id,paths[0]['owed'],paths[0]['paths'],flush=True)
    (D/'reach.json').write_text(json.dumps(dict(checkpoint=spec['checkpoint'],rows=out),indent=1)+'\n')
if __name__=='__main__':main()
