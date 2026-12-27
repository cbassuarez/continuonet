"""Preserve raw spellings and failures while testing opt-in normalization."""
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import emitted as e
import aliases24


def main():
    e.load()
    assert aliases24.describe('Chaconne ou passacaille') is None
    assert aliases24.describe(' SICILIANA ')['policy']=='sicilienne'
    rows=[json.loads(line) for line in (e.OUTPUT/'readings.jsonl').read_text().splitlines()]
    cases=[]
    for source,meter,seed,fixed in [('C','3/4',241405,False),('C','3/4',241405,True),
                                    ('Dm','6/8',241406,False)]:
        ref,=[r for r in rows if r['source']==source and r['meter']==meter and r['seed']==seed
              and r['controlled']==fixed and not r['manual']]
        results={}
        for label in aliases24.NAMES:
            spec=aliases24.describe(label)
            calls=[label,spec['policy']]
            digests=[]
            for requested in calls:
                cfg=e.instruction(source,meter,seed,requested)
                try:
                    summary,raw=e.measure(cfg,fixed)
                    digest=summary['sha256']
                except e.reader.NoReading:
                    digest=None
                digests.append(digest)
                assert ref['readings'][e.priority.dance(requested)].get('sha256')==digest
            assert digests[1]==ref['readings'][spec['title']].get('sha256')
            results[label]=dict(spec,legacy=e.priority.dance(label),before=digests[0],after=digests[1],
                                changed=digests[0]!=digests[1],new_decline=bool(digests[0] and not digests[1]))
        print(source,meter,seed,fixed,[k for k,v in results.items() if v['changed']],
              [k for k,v in results.items() if v['new_decline']],e.trim(),flush=True)
        cases.append(dict(source=source,meter=meter,seed=seed,fixed=fixed,results=results))
    (HERE/'aliases.json').write_text(json.dumps(dict(package=e.PIN,cases=cases),indent=2)+'\n')


if __name__=='__main__':
    main()
