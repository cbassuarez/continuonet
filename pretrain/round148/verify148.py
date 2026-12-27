"""Rebuild R139–148, compare both hands and verify fresh Play and saved playback."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,sys
D=Path(__file__).resolve().parent
P=D.parent
L=P.parent/'local'
sys.path[:0]=[str(P/('round'+v))for v in ('148','146','143','142','139','125','119','104')]
from verify125 import folder,check,matches,ordinary,read
from verify119 import sequence,SOURCE
import compare148,context148,study142

def browser(v,prior,expected):
    d,old=folder(v),folder(prior)
    routes=read('routes',d)
    info=routes['info']
    m,fresh,takes,before,replay,sound=[read(s,d)for s in ('candidate','fresh','takes','before','replay','sound')]
    assert not fresh['errors']and before['checkpoint']==read('candidate',old)['checkpoint']
    assert all(x['checkpoint']==m['checkpoint']for x in (info,fresh,takes,replay,sound))
    assert all(x['session']==info['session']for x in (fresh,replay,sound))
    assert info['entry']=='reader.chains' and info['model']==m['after_sha256']
    assert info['transportBridge']==sha256(sequence.bridge(SOURCE.read_bytes())).hexdigest()
    assert routes['count']==read('routes',old)['count']+expected
    for k in ('ui','bridge','transportBridge','entry','wholeScoreLimit','release'):
        assert info[k]==read('routes',old)['info'][k]
    assert takes['cases'].keys()==before['cases'].keys()==replay['cases'].keys()
    assert len(takes['cases'])==len(fresh['observed'])==len(sound['windows'])==expected
    for name,f in sound['files'].items():
        assert sha256((L/d.name/(name+'.wav')).read_bytes()).hexdigest()==f['sha256']
    totals=Counter(routes=routes['count'],files=len(sound['files']))
    for ident,t in takes['cases'].items():
        label=t['label']
        w,=[row for row in sound['windows']if row['label']==label]
        s=replay['cases'][ident]
        x=fresh['observed'][label]
        assert w['arrival']==t['arrival'] and w['start']<=w['arrival']<w['stop']
        assert s['contacts']==t['contacts'] and s['bass']==t['events'] and s['maxMs']<=2.501
        assert x['identical'] and x['hit']['midi']==t['sha256']and x['hit']['notes']==t['contacts']
        assert x['maxSeconds']<1.e-8 and len(x.get('struck',()))==len(t['witness'])
        prev=before['cases'][ident]
        changed=label.startswith(('held-','sixth-'))
        assert changed==(w['change']['rms']>.001)==(t['sha256']!=prev['sha256'])
        if v=='148':
            assert w['earlier']['rms']<1.e-5
            assert len(w['returns'])==len(t['returns'])==4 and min(w['returns'])>3.8
            assert not prev['returns']and t['held']['pitch']==55
            assert t['held']['tick']==prev['held']['tick'] and t['held']['end']<prev['held']['end']
            assert [n[1]for n in t['witness']]==[n[1]for n in prev['witness']]
        elif label.startswith('held-'):
            assert len(t['obligation'])==1 and t['obligation'][0]['pitch']==55
        elif t['ending']:
            assert len(t['witness'])==dict(spread=2,neighbor=4,flourish=12)[t['ending']]
        totals.update(played=s['contacts'],witness=len(t['witness']),cases=1,changed=changed)
    return totals

def main():
    result=dict(early=study142.result(),cadences=compare148.result(),elsewhere=context148.compare(),
                live={v:browser(v,old,n)for v,old,n in [('146','138',13),('148','146',2)]})
    assert read('study',folder('142'))==result['early']
    print(result['live'],flush=True)
    if '--panels'in sys.argv:return
    for i in range(139,149):
        v,prior=str(i),str(i-1)
        if i in (146,148):
            check(v,prior)
            assert not any(matches('146','148').values())
            assert matches('138',v)==Counter(midi=5)
            assert read('hands',folder(v))==read('hands',folder('138'))
        else:ordinary(folder(v),folder(prior))
        print('verified',v,flush=True)
    path=D/'proof.json'
    if '--write'in sys.argv:path.write_text(json.dumps(result,indent=1,sort_keys=True)+'\n')
    assert json.loads(path.read_bytes())==result
if __name__=='__main__':main()
