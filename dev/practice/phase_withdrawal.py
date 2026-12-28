"""Hold the player and seed fixed. Substitute only the transfer's phase probabilities.

Use the complete opt-in settings from MIDDLE.md. These are diagnostic replays
of the five heard changes. Do not use the results to fit or select a model.
"""
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import preview
import form_test
from passage_audit import capture
from strain_windows import OUT, issue, presets


def compare(policy,run,control,issued,context,alternative):
    native=policy.open120
    source=native.cells()
    base=context.rsplit('|',1)[0]
    result={}
    for arm in ('phase','meter','substitute'):
        trial=dict(source)
        for key,row in source.items():
            # Never change support, available alternatives, other widths
            # in the substitute arm, nor anything in the shared reader.
            if arm=='meter' and key.startswith('2|') and key.count('|')==3:
                trial[key]=dict(row,p=source[key.rsplit('|',1)[0]]['p'])
            if arm=='substitute' and key==context:
                trial[key]=dict(row,p=source[base+'|'+alternative]['p'])
        with patch.object(policy,'open120',SimpleNamespace(phase=native.phase,cells=lambda:trial)):
            observed=run()
        assert policy.open120 is native and native.cells() is source
        if arm=='phase':assert observed==issued and observed!=control
        if arm=='meter':assert observed==control
        result[arm]=observed
    return dict(context=context,alternative=alternative,control=control,hashes=result,
                restored=result['substitute']==control)


def main():
    assert __debug__ and preview.STRAIN_PLACEMENT and preview.PLACEMENT
    files,meta=preview.snapshot()
    with patch.object(preview,'snapshot',return_value=(files,meta)):
        api=form_test.bridge()
    dest=OUT.parent/meta['session'][:12]
    dest.mkdir(exist_ok=True)
    prior=OUT.parent/'965e11c2f4bc'
    ordinary=json.loads((prior/'panel.json').read_bytes())['results']
    extra=json.loads((prior/'slower.json').read_bytes())
    results=[]
    def save(seed,record):
        print(seed,record['context'],record['alternative'],record['restored'],flush=True)
        results.append(dict(seed=seed,**record))
        (dest/'phase.json').write_text(json.dumps(dict(session=meta['session'],results=results),indent=1)+'\n')
    for row,phase in [(ordinary[0],'pulse'),(extra[1],'2/3'),(extra[27],'down')]:
        c=row['cfg']
        assert row['changed']
        def run():
            return capture(api,c)['sha256']
        save(c['seed'],compare(api['placement'],run,row['old']['sha256'],row['new']['sha256'],
                               row['logs'][-1]['credit']['context'],phase))
    for row in json.loads((OUT/'trial.json').read_bytes())['results']:
        if row['old']==row['new']:continue
        seed=row['seed']
        c=presets(api,files,seed)[row['name']]
        target,=[item for item in row['reports'] if item.get('selected')]
        def run():
            return issue(api,row['name'],c,meta)['wireSHA256']
        save(seed,compare(api['strain_placement'],run,row['old'],row['new'],target['context'],
                          {73581:'down',73583:'2/3'}[seed]))
    assert len(results)==5


if __name__=='__main__':main()
