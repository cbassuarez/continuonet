"""Extend the existing calibration using recorded long single-key releases."""
from hashlib import sha256
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
STORE = HERE.parents[1]/'local/instrument_practice/low_fifth'


def read(name):
    payload = (STORE/(name+'keys.json')).read_bytes()
    audit = json.loads((STORE/(name+'keys_audit.json')).read_bytes())
    assert sha256(payload).hexdigest()==audit['keysSHA256']
    data = json.loads(payload)
    for k,v in dict(sr=44100,windowMs=100,hopMs=25,startCenterMs=50,tailMs=1000).items():
        assert data[k]==v==audit[k]
    return data['keys'],audit


if __name__=='__main__':
    first,old = read('')
    long,audit = read('long_')
    assert first.keys()==long.keys() and len(long)==51
    assert old['session']==audit['session'] and old['files']==audit['files']
    error = max(abs(x-y) for m in first for x,y in
                zip(first[m]['5000']['dB'][:197],long[m]['12000']['dB'][:197],strict=True))
    assert error<.001
    model = json.loads((HERE/'exchange_levels.json').read_bytes())
    assert all(old['files'][p]==h for p,h in model['sources'].items())
    keys = {}
    for m,data in long.items():
        def value(d,t):
            row = data[str(d)]
            i = (t-50)//25
            assert row['ms'][i]==t
            return round(100*max(-80,row['dB'][i]))
        keys[m] = dict({str(d):[value(d,d+t) for t in range(0,701,25)]
                        for d in (7500,10000,12000)},
                       down=[value(12000,t) for t in range(4975,11951,25)])
    result = dict(keys=keys,input=audit['keysSHA256'],original=old['keysSHA256'],
                  parent=sha256((HERE/'exchange_levels.json').read_bytes()).hexdigest())
    payload = json.dumps(result,sort_keys=True,separators=(',',':'))+'\n'
    (HERE/'forecast.json').write_text(payload)
    print('Maximum dB discrepancy',error,sha256(payload.encode()).hexdigest())
