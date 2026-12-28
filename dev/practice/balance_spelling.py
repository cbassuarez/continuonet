"""Replace only the C minor dominant spelling in the sealed transfer panel.

.venv/bin/python -IB dev/practice/balance_spelling.py
Runs three native practice arms sequentially. The original inputs and
observations are immutable. No ranking, selection or training takes place.
"""
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import balance_returns as original
from balance_returns import inputs as sealed_inputs

OUT = original.OUT.parent/'spelling'
PANELS = ('c89b96f4ce99','0a1a9fce3b81','cb08837e124b')


def corrected():
    rows = [r for r in sealed_inputs() if r['cfg']['key']=='Cm']
    assert len(rows)==40
    for row in rows:
        c = row['cfg']
        assert c['text'].count('G2:#3*')==1
        c['text'] = c['text'].replace('G2:#3*','G2:n3*')
    return rows


def issue(prefix):
    import preview
    files,meta = preview.snapshot()
    old, rows = original.load(prefix)
    fingerprints = {k:original.sha256(v).hexdigest() for k,v in files.items() if k!='checkpoint.json'}
    assert original.digest(fingerprints)==old['resources']
    assert meta['session']==old['session']
    # Keep the original reader environment and exact capture path.
    with patch.object(preview,'snapshot',return_value=(files,meta)), \
         patch.multiple(original,OUT=OUT,inputs=corrected):
        original.issue(prefix)
        _, updated = original.load(prefix)
    import figures
    readings = {}
    for octave in (2,3):
        for mark,pc in (('#3',0),('#',11),('n3',11)):
            name = f'G{octave}:{mark}'
            slot, = figures.read(name,'Cm',4)['slots']
            assert slot.degrees[3]==pc and set(slot.pcs)=={7,2,pc}
            readings[name] = dict(third=pc,pcs=slot.pcs)
    if prefix==PANELS[0]:
        original.store(OUT/'pitch-classes.json',readings)
    assert not any('error' in row for row in updated.values())
    assert set(updated)=={name for name,r in rows.items() if r['cfg']['key']=='Cm'}


def affected(prefix):
    _, rows = original.load(prefix)
    with patch.multiple(original,OUT=OUT,inputs=corrected):
        _, updated = original.load(prefix)
    checks = {}
    for key, right in updated.items():
        left = rows[key]
        assert left['cfg']['text'].replace('G2:#3*','G2:n3*')==right['cfg']['text']
        assert left['score']==right['score'] and left['roles']==right['roles']
        def on_host(r, fields):
            return [tuple(n[k] for k in fields) for n in r['contacts']
                    if n['on']<r['end'] and n['off']>r['begin']]
        def dominant(r, pc):
            start,stop = r['bass'][-2:]
            return any(x['hand']=='R' and x['m']%12==pc and x['on']<stop
                       and x['off']>start and min(x['off'],stop)-max(x['on'],start)>.01
                       for x in r['contacts'])
        assert dominant(left,0) and dominant(right,11)
        checks[key] = dict(schedule=left['wireSHA256']!=right['wireSHA256'],
                           hostContacts=on_host(left,('m','on','off','tag'))!=on_host(right,('m','on','off','tag')),
                           hostAttacks=on_host(left,('m','tick'))!=on_host(right,('m','tick')),
                           hostStart=left['begin']!=right['begin'],
                           hostDuration=left['end']-left['begin']!=right['end']-right['begin'],
                           tempo=left['tempoSHA256']!=right['tempoSHA256'])
    return dict(changes={k:sum(v[k] for v in checks.values()) for k in next(iter(checks.values()))},
                rows=checks)


def aggregate(prefix):
    import balance_compare as common
    def read(folder):
        report = json.loads((folder/'compare'/(prefix+'.json')).read_bytes())
        assert not report['errors'] and not report['unavailable']
        for r in report['rows']:
            r['timings'] = {int(k):v for k,v in r['timings'].items()}
        return {r['name']:r for r in report['rows']}
    old, update = read(original.OUT), read(OUT)
    def summarize(by):
        rows = list(by.values())
        active = [r for r in rows if r['group'] in ('repeated','non-tonic')]
        result = dict(all=common.summarize(rows),active=common.summarize(active),
                      roles=dict(Counter(s['kind'] for r in active for s in r['splits']
                                         if s['place']=='principal')))
        result['groups'] = {g:common.summarize([r for r in rows if r['group']==g])
                            for g in sorted({r['group'] for r in rows})}
        result['levels'] = {str(x):common.summarize([r for r in active if r['amount']==x])
                            for x in original.AMOUNTS}
        return result
    assert len(old)==240 and len(update)==40 and update.keys()<=old.keys()
    return dict(original=summarize(old), combined=summarize(old|update),
                originalCm=summarize({k:old[k] for k in update}), correctedCm=summarize(update),
                changedSplits=[name for name in update if update[name]['splits']!=old[name]['splits']])


def summarize():
    with patch.multiple(original,OUT=OUT,inputs=corrected):
        for prefix in PANELS[1:]:
            original.compare(prefix)
    summary = dict(native=json.loads((OUT/'pitch-classes.json').read_bytes()),
                   replacements={prefix:affected(prefix) for prefix in PANELS},
                   arms={prefix:aggregate(prefix) for prefix in PANELS[1:]})
    original.store(OUT/'summary.json',summary)
    for prefix,value in summary['arms'].items():
        for label in ('original','combined'):
            item = value[label]
            print(prefix,label,item['roles'],item['active']['margins'][12]['clear'])


def main():
    # One mount and one reader lock per process. Do not inherit trial flags.
    env = {k:v for k,v in os.environ.items() if not k.startswith('CONTINUONET_')}
    for i,prefix in enumerate(PANELS):
        flags = dict(original.BASE)
        if i>=1:
            flags['BALANCE']=1
        if i==2:
            flags['PAIRED']=1
        child = {**env,**{'CONTINUONET_'+k:str(v) for k,v in flags.items()}}
        subprocess.run([sys.executable,'-IB',__file__,'issue',prefix],env=child,check=True)
    summarize()


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    if len(sys.argv)==3 and sys.argv[1]=='issue' and sys.argv[2] in PANELS:
        issue(sys.argv[2])
    elif sys.argv[1:] == ['--summary-only']:
        summarize()
    elif len(sys.argv)==1:
        main()
    else:
        raise SystemExit(__doc__)
