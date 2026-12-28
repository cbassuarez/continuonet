"""Balance two recorded courses in the dry sampler. No composition labels."""
from hashlib import sha256
import json
from math import log10, sqrt
from pathlib import Path
from statistics import fmean

HERE=Path(__file__).resolve().parent
DATA=HERE.parents[1]/'local/instrument_practice/unisson/levels'
CONTROL='9e694d52ba34e1373d568c99e270f1c17ee79d7222d9a5e110f80a610a0d0a5f'


def read(group):
    raw=(DATA/(group+'.json')).read_bytes()
    x=json.loads(raw)
    assert x['session']==CONTROL and x['group']==group
    rows={}
    for r in x['rows']:
        if r['sharedLayer']:
            assert r['linearError']<1.e-6
            k=str(r['m'])+'/'+str(['p','mf','f'].index(r['layer']))
            rows.setdefault(k,[]).append(r)
    return rows,x['bank'],sha256(raw).hexdigest()


def energy(r,window):
    # The cross term can be substantial. Infer it from the actual sum
    # recorded in this window, without assuming independent strings.
    m=r['measurements'][window]
    def power(part):
        return 10**((m[part]['rmsDb']-m['open']['rmsDb'])/10)
    b=power('stopped')
    return b,power('pair')-1-b


def estimates(rows):
    return {window:[energy(r,window) for r in rows] for window in ('attack','body')}


def db(pair,energy):
    a,b=pair
    return [10*log10(a*a+b*b*s+a*b*c) for s,c in energy]


def fit(rows):
    data=estimates(rows)
    def loss(pair):
        def mse(window):
            return fmean((x-1)**2 for x in db(pair,data[window]))
        a,b=pair
        return mse('body')+.4*mse('attack')+.1*(a-b)**2
    # An unusually strong stopped course can dominate the entire note at
    # 40 percent gain, even as the attacks partially cancel. Keep a floor
    # on both courses and reject excessive body levels before the search.
    grid=((a/200,b/200) for a in range(130,201) for b in range(40,201)
          if max(db((a/200,b/200),data['body']))<4)
    pair=min(grid,key=loss)
    assert max(db(pair,data['body']))<4
    # Conservative triangle bound. Measure the actual peak again in Web Audio.
    for r in rows:
        full=r['measurements']['complete']
        assert pair[0]*full['open']['peak']+pair[1]*full['stopped']['peak']<1
    return pair


def report(rows,chosen):
    out={}
    for name,pair in [('raw',(1,1)),('equalPower',(sqrt(.5),)*2),('selected',chosen)]:
        out[name]={}
        for window,data in estimates(rows).items():
            values=db(pair,data)
            out[name][window]=dict(low=min(values),mean=fmean(values),high=max(values),
                                   rmse=sqrt(fmean((v-1)**2 for v in values)))
    return out


def run():
    rows,bank,cal=read('calibration')
    pairs={}
    for key,group in rows.items():
        hashes,={tuple(r[t]['sha256'] for t in ('stopped','open')) for r in group}
        assert len(group)==6 and len(set(hashes))==2
        opened,stopped=fit(group)
        pairs[key]=dict(opened=opened,stopped=stopped,hashes=hashes)
    held,other,digest=read('held')
    assert bank==other and rows.keys()==held.keys()
    metrics={}
    for key,p in pairs.items():
        assert all(tuple(r[t]['sha256'] for t in ('stopped','open'))==p['hashes'] for r in held[key])
        metrics[key]={g:report(batch[key],(p['opened'],p['stopped']))
                      for g,batch in [('calibration',rows),('diagnostic',held)]}
        print(key,p['opened'],p['stopped'],metrics[key]['diagnostic']['selected'])
    weights=dict(bank=bank,control=CONTROL,calibration=cal,pairs=pairs)
    (HERE/'unisson_levels.json').write_text(json.dumps(weights,indent=2)+'\n')
    (DATA/'fit.json').write_text(json.dumps(dict(**weights,diagnostic=digest,metrics=metrics),indent=2)+'\n')


if __name__=='__main__':
    run()
