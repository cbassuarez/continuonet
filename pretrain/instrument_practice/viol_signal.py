"""Measure release jumps across the recorded viol bank and a frozen schedule.

Use --session with the preview prefix to compare the dry simulation against
the paired WebAudio render. No source audio or issued take is written.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LOCAL=ROOT/'local/instrument_practice'
REPORT=HERE/'viol_signal.json'


def stats(rows):
    def values(name):
        return np.array([e[name] for e in rows])
    old=values('oldDb')
    new=values('newDb')
    body=values('bodyDb')
    def describe(x):
        return dict(over4=int(sum(x>4)),median=round(float(np.median(x)),3),
                    p95=round(float(np.percentile(x,95)),3),maximum=round(float(max(x)),3))
    return dict(contacts=len(rows),files=len({r['source'] for r in rows}),
                changed=int(sum(values('trimDb')<-.01)),maxTrim=round(float(-min(values('trimDb'))),3),
                old=describe(old),new=describe(new),unspliced=describe(body),
                beforeExtra=int(sum((old>4)&(body<=4))),afterExtra=int(sum((new>4)&(body<=4))),
                beforeAfterOff=describe(values('releaseDb')),afterAfterOff=describe(values('candidateDb')))


def compare_browser(rows,summary,session):
    folder=LOCAL/session
    r=json.loads((folder/'viol-release.json').read_text())
    assert r['session'][:12]==session
    assert r['modules']=={'control-strings.js':summary['source'],'strings.js':summary['candidate']}
    assert r['schedule']==summary['schedule']
    assert sha256((folder/r['wav']).read_bytes()).hexdigest()==r['sha256']
    lookup={(e['m'],e['tag']):e for e in rows if e['d']==.245}
    assert len(lookup)==len(r['tests'])==162
    deviations=[]
    for test in r['tests']:
        data=lookup[test['m'],test['tag']]
        assert test['file']==data['source']
        deviations.append(max(abs(test[k]-data[j]) for k,j in
                              [('control','oldDb'),('corrected','newDb')]))
    print('Browser',session,'max discrepancy with dry simulation (dB)',round(max(deviations),3))
    assert max(deviations)<.25


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--session')
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    data=json.loads(subprocess.check_output(['node',HERE/'viol_signal.mjs'],cwd=ROOT))
    plays=data.pop('plays')
    choices=data.pop('choices')
    separate=data.pop('separate')
    assert len(choices)==162*6 and len(separate)==144*6 and len(plays)==1620
    assert data['schedule']==json.loads((HERE/'course_fidelity.json').read_text())['schedule']
    if args.session:
        compare_browser(choices,data,args.session)
    assert len({r['piece'] for r in plays})==16
    strongest=max(plays,key=lambda r:r['oldDb'])
    data.update(isolated=stats(separate),mapped=stats(choices),catalog=stats(plays),
                lessThanHalf=stats([r for r in plays if r['d']<.5]),
                atLeastOne=stats([r for r in plays if r['d']>=1]),
                durations={str(d):stats([r for r in choices if r['d']==d])
                           for d in sorted({r['d'] for r in choices})},
                strongest={k:(round(v,6) if type(v)==float else v) for k,v in strongest.items()})
    for key in ('isolated','mapped','catalog','lessThanHalf','atLeastOne'):
        x=data[key]
        print(key,x['contacts'],'contacts',x['files'],'files',x['changed'],'changed',
              x['old']['over4'],'->',x['new']['over4'],'rises over 4 dB, excluding',
              'already rising',x['beforeExtra'],'->',x['afterExtra'])
    print('Strongest baseline jump',data['strongest'])
    if args.write:
        REPORT.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')
    else:
        assert data==json.loads(REPORT.read_text())


if __name__=='__main__':
    main()
