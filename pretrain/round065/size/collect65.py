"""Common label and causal predictors for two collections. Keep relative size counts only."""
from pathlib import Path
from collections import defaultdict,Counter
from fractions import Fraction as Q
from hashlib import sha256
import gzip,json,sys,xml.etree.ElementTree as ET
D=Path(__file__).resolve().parent
PRE=D.parents[1];ROOT=PRE.parent;L=ROOT/'local/round065/size'
def sha(p):return sha256(p.read_bytes()).hexdigest()
def pin(p,h):
    assert sha(p)==h,p
    return p
def frozen():
    assert __debug__ and sys.dont_write_bytecode
    pin(D/'PLAN.md','1188499efcd325b4abae09d48d9c292c6da18e1202b1dbfb59539b2607129a85')
    pin(PRE/'round062/contacts/collect.py','80c10a3e08dc3e7c5135223324f45db1c16d57127857b2a8ea5962316a46482d')
    pin(PRE/'round062/written/extract.py','328f5d9428dbaf9fe1ec101139c49ccedd4f0567bb557706885524c2625134e9')
    return json.loads(pin(PRE/'round062/written/inventory.json','f944fa429a037181f8d35111d798ae9df769eb9966a985ad05ed38f9f8a73938').read_bytes())

def item(earlier,now,entry,brisk):
    assert 1<=len(earlier)<=8 and set(earlier+[now])<={1,2,3}
    x=''.join(map(str,earlier))
    return x+':'+str(int(entry))+str(int(brisk))+str(now)
def unpack(code):
    x,h=code.split(':')
    return x,*map(int,h)

def written(credit):
    sys.path.insert(0,str(ROOT))
    from pretrain.round062.written import extract as old
    for name,digest in old.PINS.items():pin(ROOT/name,digest)
    data={r['member']:(r,k)for r,k in old.scan.selection()if r['group']!='BWV988'}
    seen=set()
    rows=defaultdict(Counter)
    reasons=Counter()
    for (r,k),raw in old.sources.members(old.sources.MXL,data):
        fid=str(r['file']);proof=credit['credits'][fid]
        assert fid not in seen and proof['group']==k and 'BWV988'not in k
        assert proof['license']in {'cc-zero','publicdomain'} and proof['sha256']==sha256(raw).hexdigest()
        seen.add(fid)
        if fid in credit['dropped']:continue
        notes,staff=old.read_mxl(raw,Counter());assert staff==2
        bars=ET.fromstring(old.sources.xml_bytes(raw)).findall('part/measure')
        bad={z for z,m in enumerate(bars,1) if any(n.findtext('staff')=='1' and
              n.find('notations/arpeggiate') is not None for n in m.findall('note'))}
        low=defaultdict(list)
        for n in notes:
            if n.staff==2:low[n.on].append(n)
        prev=None
        hist=[]
        for x in old.collect(notes,bad,reasons):
            fresh=low.get(x['t'],[])
            if not x['ok'] or not x['bass'] or any(n.reject or n.grace or n.end<=n.on for n in fresh):
                if x['ok']:reasons['unclear_lower']+=1
                prev=None;hist=[]
                continue
            if prev:
                gap=x['t']-prev['t']
                if (0<gap<=2 and prev['end']==x['t'] and x['seg']==prev['seg'] and x['meter']==prev['meter']):
                    rows[k][item(hist,x['size'],bool(fresh),gap<=Q(1,4))]+=1
                else:hist=[]
            hist=(hist+[x['size']])[-8:]
            prev=x
        if len(seen)%40==0:print('scores',len(seen),flush=True)
    assert seen==set(credit['credits']) and len(seen)-len(credit['dropped'])==153
    return dict(rows),reasons

def live():
    sys.path.insert(0,str(PRE/'round062/contacts'))
    import collect
    parts=collect.read()
    musicians=sorted({p for (w,p,r),*rest in parts})
    assert len(musicians)==7
    data={}
    dist={}
    for width in [12,24,36]:
        xs,stat=collect.collect(parts,width*1000)
        assert sum(v['intervals']for v in stat.values())==16122
        rows=defaultdict(Counter)
        places=defaultdict(set)
        prev=None;hist=[]
        reasons=Counter()
        for r in xs:
            w,p,_=r['tag']
            grp=str(w)+'|'+str(musicians.index(p))
            if not r['valid']or r['first']and r['elapsed']>120000:
                reasons[r['kind']if not r['valid']else 'delay']+=1
                hist=[];prev=None
                continue
            if prev is not None:
                gap=r['t']-prev['t']
                if (r['tag']==prev['tag']and 77000<=gap<=1200000 and
                    r['position']==prev['position']+int(r['first'])):
                    assert r['first'] or r['gap']==gap
                    fast=gap<=236000
                    rows[grp][item(hist,r['size'],r['first'],fast)]+=1
                    if fast:
                        name='entry' if r['first']else 'inside'
                        for target in ['all',str(r['size'])]:
                            places[str(w)+'|'+name+'|'+target].add(r['position'])
                else:
                    hist=[]
                    reasons['break']+=1
            prev=r;hist=(hist+[r['size']])[-8:]
        data[str(width)]=dict(rows)
        dist[str(width)]=dict(positions={k:len(v)for k,v in places.items()},omitted=reasons)
        print(width,len(rows),sum(v.total()for v in rows.values()),flush=True)
    return data,dist
def describe(rows):
    info=defaultdict(Counter)
    for group,c in rows.items():
        cat=group.split('|')[0]
        touches=Counter()
        for code,n in c.items():
            x,entry,fast,y=unpack(code)
            for label in (['all','entry'if entry else'inside']+
                         (['fast','fastEntry'if entry else'fastInside'] if fast else [])+
                         (['eight'] if len(x)==8 else[])):
                k=cat+'|'+label
                info[k]['n']+=n
                info[k][str(y)]+=n
                touches[k]+=1;touches[k+'|'+str(y)]+=1
        for key in touches:
            parts=key.split('|')
            info['|'.join(parts[:2])]['groups'+(''if len(parts)==2 else parts[2])]+=1
    return info
def dump(name,rows):
    raw=json.dumps(rows,separators=(',',':'),sort_keys=True).encode()
    path=L/(name+'.json.gz')
    if path.exists():assert gzip.decompress(path.read_bytes())==raw
    else:path.write_bytes(gzip.compress(raw,mtime=0))
    return sha256(raw).hexdigest()
if __name__=='__main__':
    credit=frozen()
    L.mkdir(parents=True,exist_ok=True)
    name=sys.argv[1]
    if name=='written':
        rows,status=written(credit)
        result=dict(counts=dump(name,rows),summary=describe(rows),screen=status)
    elif name=='live':
        data,status=live()
        result=dict(counts=dump(name,data),summary={k:describe(v)for k,v in data.items()},screen=status)
    else:raise ValueError(name)
    result.update(plan=sha(D/'PLAN.md'),method=sha(Path(__file__)))
    (D/(name+'.json')).write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
