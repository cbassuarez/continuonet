"""Explain each departure from the strict R043 replay with physical evidence."""
from pathlib import Path
from unittest.mock import patch
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import inputs as f
from audit import marks,reset

def material(p):
    import reader
    from r024.ledger24 import fingerprint
    trace=p['round024']
    v=f.prior.proof.verify(p)
    return dict(midi=trace['sha256'],hands=fingerprint(v['assignments']),tempo=fingerprint(v['tempo']),
                lower=fingerprint([n for n in v['assignments'] if n['track']!=2]),omit=trace['omit'],
                marks=marks(p['structure'],p['cadential']['cadences'],v['assignments']),
                attacks=len(v['assignments']),pairs=f.prior.independence(p,v))


def compare(name):
    from r043 import rehearse43
    old=f.GUARDS[name]['rows'][0]
    seed=int(name.split('-')[1])
    original=f.prior.FAULTS[seed]['original']
    native=rehearse43.compare
    captured={}
    def observe(first,value,*args,**kw):
        flags=native(first,value,*args,**kw)
        assert first['round024']['sha256']==original
        if not captured:captured['original']=material(first)
        if value['round024']['sha256']==old['midi']:captured['prior']=material(value)
        return flags
    reset()
    with patch.object(rehearse43,'compare',observe):
        p,v=f.prior.proof.request(f.prior.CASES[seed],None)
    reset()
    assert rehearse43.compare is native
    a=captured['original']
    b=captured['prior']
    now=material(p)
    log=p['round024']['back44']
    miss=set(a['marks'])-set(b['marks'])
    assert old['midi'] in log['discarded'] and miss and miss==set(map(tuple,log['directions']))
    assert now['midi']!=b['midi'] and not f.prior.snap(p,v)['failures']
    assert all(r['ok'] for r in now['pairs'].values()) and len(now['pairs'])==2
    assert b['midi']==old['midi'] and b['hands']==old['hands']
    for k in ('tempo','lower'):assert b[k]==old[k]==now[k]
    assert set(a['marks'])<=set(now['marks'])
    assert all(now['marks'][k][:2]==z[:2] for k,z in a['marks'].items())
    return dict(seed=seed,source=a['midi'],prior=b['midi'],midi=now['midi'],
                old_marks=sorted(a['marks']),restored=sorted(miss),prior_substitutions=sorted(set(b['marks'])-set(now['marks'])),
                count=[b['attacks'],now['attacks']],same_clock_and_lower=True,omits=[b['omit'],now['omit']],
                seventh_pairs=len(now['pairs']),mode=p['round024']['rehearsal43']['mode'])


def main(player):
    seal=f.enter(player)
    replay=f.HERE/(seal[:12]+'-replay.json')
    check=f.load(replay)
    assert check['seal']==seal and check['script']==f.sha((f.HERE/'replay.py').read_bytes())
    assert check['jobs']==49 and set(check['errors'])=={'fault-420113','fault-420130'}
    assert all("assert 'back44' not in p['round024']" in s for s in check['errors'].values())
    results=[compare(name) for name in check['errors']]
    summary=dict(seal=seal,script=f.sha(Path(__file__).read_bytes()),strict=f.sha(replay.read_bytes()),
                 exact=check['jobs'],changed=results,total=check['jobs']+len(results))
    (f.HERE/(seal[:12]+'-changes.json')).write_text(json.dumps(summary,indent=1)+'\n')
    print(summary)


if __name__=='__main__':main(sys.argv[1])
