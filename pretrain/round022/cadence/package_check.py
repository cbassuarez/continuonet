"""Test an isolated native worker with the four deployable files and no training path."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from probe import HERE, TRIAL, ROOT
from check import cases, digest, save

FILES = ['__init__.py','policy.py','worker.py','weights.json']


def main():
    results = {}
    out = ROOT/'local/round022/cadence'
    out.mkdir(parents=True, exist_ok=True)
    bank = json.loads((HERE/'playback.json').read_text())
    expected = {r['tag']:r['results']['learned']['midi'] for r in bank['rows']}
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        player = Path(tmp)/'trial'
        shutil.copytree(TRIAL,player,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
        folder = player/'r022/cadence'
        folder.mkdir(parents=True)
        for name in FILES:
            shutil.copy2(HERE/name,folder/name)
        mainfile = player/'mr06/perform.py'
        code = mainfile.read_text()
        needle = 'performance=respond(job)'
        assert code.count(needle)==1
        mainfile.write_text(code.replace(needle,'from r022.cadence.worker import handle\n        performance=handle(job, respond)'))
        for tag, c, _, _ in cases():
            if tag not in ('major-71102','minor-71102','sixth312','repeated','tonic'):
                continue
            proc = subprocess.run([sys.executable,'-IB',str(mainfile)],text=True,cwd=player,
                                  input=json.dumps(dict(config=dict(c, cadences='mr09'),placement='free',
                                                        style='unspecified',study='')),
                                  capture_output=True,timeout=25,check=True)
            p = json.loads(proc.stdout)
            assert p['mr06']['sha256'] == expected[tag]
            results[tag] = expected[tag]
    save(HERE/'package.json',dict(files={f:digest(HERE/f) for f in FILES}, isolated=results))
    print('Passed native package',list(results))


if __name__=='__main__':
    main()
