"""Freeze address requests through the mounted keyboard reader for browser replay."""
from pathlib import Path
import json
import os
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from passage_audit import LOCAL, cases, load, audit, ROOT, HERE
import subprocess


def main():
    if os.getenv('CONTINUONET_SPEAK') not in ('1','2') or not __debug__:
        raise SystemExit('Choose CONTINUONET_ROUND=120 CONTINUONET_SPEAK=1 and enable assertions')
    exercises=cases()
    panel=[('pedal',71111,x) for x in (.5,.25,.75,1)]+[('changing',71128,1)]
    if os.getenv('CONTINUONET_SPEAK')=='2':
        catalog=json.loads(subprocess.check_output(['node',HERE/'catalog_test.mjs','--scores'],cwd=ROOT))
        for name,piece,n in [('leonarda','Isabella Leonarda, Sonata duodecima',7),
                             ('strozzi','Barbara Strozzi, Lagrime mie',3)]:
            request=dict(catalog[piece],instrument='harpsichord')
            assert not any(request[k] for k in ('finish','hands','light'))
            exercises[name]=({k:v for k,v in request.items() if k not in ('finish','hands','light')},n)
            panel.extend((name,71111,a) for a in (.25,.5,.75,1))
    api,info=load(None)
    rows=[]
    for name,seed,amount in panel:
        source,n=exercises[name]
        spec=dict(source,seed=seed,florid=amount)
        r=audit(api,spec,n)
        assert seed==r['played']
        rows.append(dict(name=name,spec=spec,count=n,**r))
        print(name,amount,[e['attacks'] for e in r['events']],r['window']['stepNotes'],flush=True)
    dest=LOCAL/('passage_speak_'+info['session'][:12]+'.json')
    dest.write_text(json.dumps(dict(**info,runs=rows))+'\n')
    print(dest)


if __name__=='__main__':main()
