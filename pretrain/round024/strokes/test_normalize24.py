"""Replay native R022 rolls, then exercise the pre-seal R024 normalization hook."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
PLAYER = HERE.parents[2]/'local/round024'/json.loads((HERE.parent/'checks.json').read_bytes())['model']


def cases():
    control = dict(text='C3*4 | F3*4 | G3*4 | C3*4',meter=4,key='C',bpm=78,seed=71104)
    for instrument in ('harpsichord','organ'):
        yield dict(control,instrument=instrument)
        yield dict(control,instrument=instrument,florid=0)
        yield dict(control,instrument=instrument,seed=24816,
                   text='C3*4 | A2*4 | F3*4 | D3*4 | G3*4 | E3*4 | F3*4 | G3*4 | C3*4')
        yield dict(control,instrument=instrument,school='couperin',meter='6/8',seed=24932,
                   text='C3*1.5 A2*1.5 | F3*1.5 D3*1.5 | G3*1.5 E3*1.5 | F3*1.5 G3*1.5 | C3*3')
        yield dict(control,instrument=instrument,school='diruta',seed=24933,
                   text='C3*2 D3*2 | E3*2 F3*2 | G3*2 A3*2 | G3*2 C3*2')
        yield dict(control,instrument=instrument,school='santamaria',seed=24936,
                   text='C3 D3 E3 F3 | G3 A3 G3*2 | C3*4')


def run():
    import assess10, keyaudit, legacy06, reader, validate06
    from r024 import ledger24
    from r024.voices import voices24
    from r024.strokes.normalize24 import normalize
    from r024 import arrival24
    counts=Counter()
    original_handle=arrival24.handle
    def before_seal(*args,**kw):
        p=original_handle(*args,**kw)
        old=deepcopy(p)
        trace=old['round022']
        data=assess10.encode(old)
        assert normalize(p) is p
        assert legacy06.encode(p)==data and p['fingering']==old['fingering']
        assert p['events']==old['events'] and p['registration']==old['registration']
        assert p['mr06']['midi']==trace['sha256']==sha256(data).hexdigest()
        if trace['mode']=='reference' or not trace['details']['applied']:
            assert ledger24.fingerprint(p)==ledger24.fingerprint(old)
            counts['unchanged']+=1
            return p
        details=p['round022']['details']
        prior=details['prior_hearing']
        i=prior['slot']
        row=p['voicelines'][i]
        assert details['reference']==details['prior_mr06']['sha256']==old['mr06']['sha256']
        assert details['prior_mr06']['checks']==old['mr06']['checks']
        assert all(old['voicelines'][i][k]==v for k,v in prior['fields'].items())
        expected=6 if trace['mode']=='rasgueado' else 3
        assert len([n for group in row['voices'] for n in group])==expected
        assert len([n for group in row['strikes'] for n in group])==expected
        assert row['heard20']['attacks']==expected
        assert not voices24.audit(p)['warnings'].get('unmatched-hearing')
        for n in p['actions']:
            if n['i']==i and n['hand']=='R' and n['kind']!='return22' and expected==6:
                assert n['through']==n['event']
        audit=validate06.validate(p['mr06']['exercise'],p,data,{})
        assert all(audit[k]==v for k,v in p['mr06']['checks'].items())
        legacy06._check(p,data,p['mr06']['exercise'],{})
        unchanged=ledger24.fingerprint(p)
        assert ledger24.fingerprint(normalize(p))==unchanged
        broken=deepcopy(old)
        broken['round022']['details']['sha256']='stale'
        try:
            normalize(broken)
        except ValueError:
            pass
        else:
            raise AssertionError('stale worker accepted')
        counts[trace['mode']]+=1
        counts['noninitial']+=int(i>0)
        counts['through_fixed']+=len(prior['through'])
        return p
    with patch.object(arrival24,'handle',before_seal):
        for config in cases():
            for mode in ('reference','up','down','rasgueado'):
                try:
                    p=reader.chains(**config,study=dict(mode=mode))
                except reader.NoReading:
                    counts['native_declines']+=1
                    continue
                record=reader.performance(p)
                assert reader.verified24(p)==legacy06.encode(p)
                assert reader.verified24(json.loads(ledger24.canonical(p)))==reader.verified24(p)
                assert record['midi']==p['mr06']['sha256']
                if config['seed']==71104 and config.get('florid',1) and config['instrument']=='harpsichord':
                    if mode!='reference':
                        assert p['round024']['details']['applied']
    assert all(counts[k]>0 for k in ('noninitial','up','down','rasgueado','through_fixed','unchanged'))
    print(dict(counts))


def test_normalize24():
    from subprocess import check_call
    check_call([sys.executable,'-IB',str(HERE/'test_normalize24.py'),'--inside'],cwd=PLAYER)


if __name__=='__main__':
    if sys.argv[1:]==['--inside']:
        sys.path[:0]=[str(Path.cwd()),str(HERE)]
        run()
    else:
        test_normalize24()
