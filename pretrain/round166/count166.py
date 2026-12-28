"""Account separately for coefficients, conditional frequency cells, and actual key samples."""
import ast,base64,os,sys,json,zipfile,csv
from collections import Counter,defaultdict
from pathlib import Path
from hashlib import sha256
import numpy as np
D=Path(__file__).resolve().parent
P=D.parent;ROOT=P.parent
SITE=Path(os.environ.get('CONTINUONET_SITE',ROOT.parent/'cbassuarez.github.io'))/'public/labs/continuonet'
sys.path[:0]=[str(D),str(P/'round089')]
from count89 import inventory
from issued166 import issued,digest

def sha(raw):return sha256(raw).hexdigest()
def archive(v):
    folder=P/('round'+v)
    spec=json.loads((folder/'candidate.json').read_bytes())
    path=ROOT/'local'/folder.name/spec['source']
    zip_path=path.with_suffix('.zip')
    assert sha(zip_path.read_bytes())==spec['after_sha256']
    with zipfile.ZipFile(zip_path)as z:
        manifest=json.loads(z.read('r'+v+'/manifest.json'))
        assert manifest['sha256']==spec['checkpoint']
        files=manifest['files']
        assert sha(json.dumps(files,sort_keys=True,allow_nan=False).encode())==spec['checkpoint']
        for name,h in files.items():assert sha(z.read(name))==h==sha((path/name).read_bytes()),name
    return spec,files,path

def inventory166():
    before=P/'round104'
    baseline=json.loads((before/'parameters.json').read_bytes())
    assert dict(inventory(before),additionalEmpiricalCaps=1)==baseline
    early,first,_=archive('104')
    pin,files,folder=archive('165')
    assert early['after_sha256']==baseline['archive']
    assert all(files[name]==val for name,val in first.items()if not name.endswith(('.py','.md')))
    changes={name:h for name,h in files.items()if first.get(name)!=h and not name.endswith(('.py','.md'))}
    assert set(changes)=={'r110/pulse108.json','r117/ring.json','r119/pulse118.json',
                         'r120/cell_timing.json','r120/passaggio_model.json'}
    # Encoded coefficients, including both biases. Scales are counted separately.
    sys.path.insert(0,str(folder/'r110'))
    import codec99
    data=json.loads((folder/'r110/pulse108.json').read_bytes())
    assert data['bits']==8 and sha((P/'round108/pulse108.json').read_bytes())==files['r110/pulse108.json']
    arrays=codec99.unpack(data)
    matrix=sum(a.size for a in arrays.values()if a.ndim==2)
    biases=sum(a.size for a in arrays.values()if a.ndim==1)
    packed=sum(len(base64.b64decode(v))for row in data['weights'].values()for k,v in row.items()if k!='shape')
    assert matrix+biases==8320 and packed==9200
    source=(folder/'r113/activity112.py').read_bytes()
    assert source==(P/'round112/activity112.py').read_bytes()
    a,=[node for node in ast.parse(source).body if isinstance(node,ast.Assign)and node.targets[0].id=='A']
    activity=ast.literal_eval(a.value)
    assert len(activity)==57 and np.isfinite(activity).all()
    pulses=json.loads((folder/'r119/pulse118.json').read_bytes())
    pulseRows=pulseCells=0
    for table in pulses.values():
        for r in table.values():
            m=np.array(r)
            assert m.min()>=0 and np.max(abs(m.sum(axis=-1)-65535))<=2
            pulseRows+=m.shape[0]*m.shape[1]
            pulseCells+=m.size
    def distribution(name,key):
        d=json.loads((folder/name).read_bytes())
        rows=list(d['weights'].values())if key=='weights'else [list(r[key].values())for r in d.values()]
        assert all(min(row)>=0 and abs(sum(row)-1)<1e-5 for row in rows)
        return dict(rows=len(rows),cells=sum(map(len,rows)))
    ring=json.loads((folder/'r117/ring.json').read_bytes())
    empirical=dict(pulse118=dict(rows=pulseRows,cells=pulseCells),
                  times=distribution('r120/cell_timing.json','p'),
                  intervals=distribution('r120/passaggio_model.json','weights'))
    assert len(ring)==51 and (pulseRows,pulseCells)==(60,310)
    total=baseline['slots']+matrix+biases+len(activity)
    assert total==44621
    earlier=json.loads((P/'round053/scale/results.json').read_bytes())['packs']
    assert earlier['R008']['fit']==22436 and earlier['site']['fit']==26677
    relatives={k:dict(stored=row['fit'],multiple=round(total/row['fit'],4))for k,row in earlier.items()}
    return dict(comparisons=relatives,checkpoint=pin['checkpoint'],archive=pin['after_sha256'],files=len(files),extraData=changes,
                activity112=files['r113/activity112.py'],r104=baseline['slots'],
                pulse108=dict(matrix=matrix,biases=biases,packedBytes=packed),activity=len(activity),
                stored=total,definition=baseline['definition'],empiricalAdded=empirical,
                existingR053=sha((P/'round053/scale/results.json').read_bytes()),
                decayKeys=len(ring))

def samples():
    source=json.loads((P/'round024/samples/results.json').read_bytes())
    raw=(ROOT/'player/instrument/samples.json').read_bytes()
    folder=ROOT/'local/round165'/json.loads((P/'round165/candidate.json').read_bytes())['source']
    assert raw==(folder/'instrument/samples.json').read_bytes()
    assert sha(raw)==source['sha256']['samples.json']
    keys={Path(s['file']).stem:s for s in json.loads(raw)['items']}
    bank=SITE/'samples'
    for file in (SITE/'audio.js',SITE/'instrument.json',bank/'room.flac'):
        assert sha(file.read_bytes())==source['sha256'][file.name]
    files={f.stem:sha(f.read_bytes())for f in bank.glob('*.mp3')}
    assert files.keys()==keys.keys()and len(set(files.values()))==len(keys)==100
    assert sha(json.dumps(files,sort_keys=True).encode())==source['inventory']['mp3_fingerprint']
    table=json.loads((SITE/'instrument.json').read_bytes())
    layers='harpsichord release organ8 organ4'.split()
    roots={}
    for layer in layers:
        available=sorted(x['m']for x in keys.values()if x['label']==layer)
        assert len(available)==25
        for k,row in table['keys'].items():
            name,rate,db=row[layer];m=int(k)
            assert keys[name]['label']==layer and 0<rate<2 and np.isfinite(db)
            root=keys[name]['m']
            assert abs(m-root)==min(abs(m-r)for r in available)<=1
            roots[layer,m]=root
    return roots

def audit(tag):
    rows=issued(tag)
    roots=samples()
    count=Counter();ranks=Counter();line=Counter();hops=Counter();trace=Counter()
    roles=Counter();attribution=Counter();motions=defaultdict(Counter);demand=defaultdict(Counter)
    for d in rows.values():
        rank=d['rank'];name=d['instrument']
        assert rank['rank']in ('8','8+4') and rank['from_event']==0
        ranks[name+' '+rank['rank']]+=1
        for event,m,tr in d['contacts']:
            extra=rank['rank']=='8+4'and tr==2
            if name=='organ':
                demand['organ8'][m]+=1
                if extra:demand['organ4'][m]+=1
            else:
                demand['harpsichord'][m]+=1;demand['release'][m]+=1
                count['extraHarpsichordPlaybackRates']+=int(extra)
        line.update(d['hands']);roles.update(d['roles']);attribution.update(d['attribution'])
        cnt=sum(d['calls'].values());count['movementForwards']+=cnt
        for k,n in d['calls'].items():trace[k]+=n
        count['readings']+=1;count['joins']+=len(d['joins'])
        count['contacts']+=len(d['contacts']);count['transfers']+=d['summary']['physical']['transfers']
        for j in d['joins']:
            for h in ('L','R'):
                a=j[h]
                hops[h+'held']+=bool(a['held'])
                hops[h+'changingOverInner']+=bool(a['continuing_inner'])
                hops[h+'breath']+=a['breath']
                hops[h+'reduced']+=a['reduced']
                hops[h+'lateFill']+=a['late_fill']
            choice=(j['motion']or{}).get('choice','unsupported')
            z=motions[choice];r=j['R']
            z['n']+=1
            z['statement']+=int(j['boundary']=='statement')
            z['held']+=bool(r['held'])
            z['gap']+=int(r['breath'])
            z['reduced']+=int(r['reduced'])
            z['fill']+=int(r['late_fill'])
            z['sameKey']+=bool(r['reattacked'])
    assert sum(roles.values())==sum(line.values())==sum(attribution.values())==count['contacts']
    layers={}
    for key,usage in demand.items():
        source={m:roots[key,m]for m in usage}
        countByRoot=Counter()
        for m,n in usage.items():countByRoot[source[m]]+=n
        direct=sum(usage[m]for m in usage if source[m]==m)
        layers[key]=dict(total=sum(usage.values()),direct=direct,atStep=sum(usage.values())-direct,
          pitches=len(usage),roots=len(countByRoot),pitchCalls=sorted(usage.items()),rootCalls=sorted(countByRoot.items()))
    return dict(counts=count,notes=line,roles=roles,attribution=attribution,ranks=ranks,
          movement=motions,physical=hops,usage=trace,samples=layers,readings=digest(rows))

def save(name,out):
    path=D/(name+'.json')
    if '--write'in sys.argv:path.write_text(json.dumps(out,indent=1,sort_keys=True)+'\n')
    assert json.loads(path.read_bytes())==json.loads(json.dumps(out))
if __name__=='__main__':
    model=inventory166()
    save('parameters',model)
    print(model['comparisons'],model['stored'])
    for tag in ('natural','style'):
        out=audit(tag)
        save(tag,out)
        print(tag,out['counts'],out['ranks'])
