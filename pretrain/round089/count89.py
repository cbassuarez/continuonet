"""Extend the R053 inventory to the R089 reader, counting stored fit slots."""
from pathlib import Path
from hashlib import sha256
import csv,json,zipfile,sys
D=Path(__file__).resolve().parent
ROOT=D.parents[1]
def digest(x):return sha256(x).hexdigest()
def count(x):
    if isinstance(x,list):return sum(map(count,x))
    assert type(x)in(int,float)
    return 1

def inventory(folder=D):
    version=folder.name[5:]
    info=json.loads((folder/'candidate.json').read_bytes())
    p=ROOT/'local'/folder.name/info['source']
    source=p.with_suffix('.zip')
    assert digest(source.read_bytes())==info['after_sha256']
    first=D.parent/'round053/scale/inventory.tsv'
    assert digest(first.read_bytes())=='2c2e8fd74fc8ef95bef729862f22bb7afedb4ff98d5d25d24adad91b520e16cb'
    base=[r for r in csv.DictReader(first.read_text().splitlines(),delimiter='\t')if r['R052']=='1']
    subtotal=sum(int(r['fit'])for r in base)
    assert len(base)==87 and subtotal==35259
    added={}
    with zipfile.ZipFile(source) as z:
        files=json.loads(z.read('r'+version+'/manifest.json'))['files']
        for r in base:assert files[r['asset']]==r['sha256']==digest(z.read(r['asset']))
        def add(path,keys):
            raw=z.read(path)
            assert files[path]==digest(raw)
            data=json.loads(raw)
            counts={}
            for key in keys.split():
                a=data
                for sub in key.split('.'):a=a[sub]
                counts[key]=count(a)
            added[path]=dict(sha256=files[path],fields=counts,fit=sum(counts.values()))
        add('r056/pulse56.json','matrix')
        add('r060/motor.json','pooledByte paceByte')
        add('r062/group62.json','codes')
        add('r064/line64.json','params.U.q params.V.q params.W.q params.a.q params.b.q')
        add('r065/onset65.json','join.codes triple.codes')
        add('r066/ring66.json','q')
        add('r071/phrase70.json','weights')
        add('r071/recent71.json','weights')
        if int(version)>=92:
            add('r092/bite92.json','log_ms')
            keys=json.loads(z.read('r092/bite92.json')).keys()
            assert set(keys)==({'log_ms','capMs'}if int(version)>=95 else{'log_ms'})
        empirical={'r054/rhythm54.json':['rates','contour'],'r054/closing54.json':['prior']}
        extra=0
        for path,fields in empirical.items():
            data=json.loads(z.read(path))
            extra+=sum(len(data[k])for k in fields)
        assert extra==24
        # Bind all later archived data too. A new estimator needs a named field.
        other=sorted(f for f in files if f.startswith('r')and f[1:4].isdigit()and int(f[1:4])>=53
            and not f.endswith(('.py','.md'))and f not in added)
        assert other==['r053/editions.json','r053/pulses.json','r054/closing54.json',
            'r054/credits54.json','r054/rhythm54.json','r059/pace59.json','r063/pace63.json','r066/duration66.json'],other
    inc=sum(r['fit']for r in added.values())
    return dict(reader=version,archive=info['after_sha256'],baseline=digest(first.read_bytes()),
        earlier=subtotal,assets=added,additional=inc,slots=subtotal+inc,additionalEmpiricalProbabilities=extra,
        definition='Stored predictor coefficients, biases and policy arrays including alternate fits. Quantization codes count once. Excludes scales, explicit lookup distributions, exemplars, sample data and constants in code.')
if __name__=='__main__':
    for version in sys.argv[1:]or ['089']:
        folder=D.parent/('round'+version)
        r=inventory(folder)
        if int(version)>=95:r['additionalEmpiricalCaps']=1
        (folder/'parameters.json').write_text(json.dumps(r,indent=1)+'\n')
        print(version,r['slots'],r['additional'])
