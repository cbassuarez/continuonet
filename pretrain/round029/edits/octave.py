"""Separate placement follow-up after two same-bass octave refusals."""
from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from run import execute,PINS,cases


def main():
    rows=[]
    for group,label,n,jobs in cases():
        if group=='projected' and label.endswith('-unison'):
            for slot in (2,3,4):
                requests=[dict(cfg,hands=[[slot,0,1,'unison']]) for cfg in jobs]
                outcome=execute('placement',label+'-'+str(slot),n,requests)
                rows.append(outcome)
                print(outcome['label'],outcome['complete'],len(outcome['jobs']),
                      [v['issues'] for v in outcome['jobs']],flush=True)
    # Follow-up exercises after inspecting the first set. Keep the two
    # difficult closing conditions alongside the successful open endings.
    for board in ('harpsichord','organ'):
        for mode in ('opening','full','unison','bare-close'):
            text='C3 E3:6 | F3 D3 | A2 F2' if mode=='opening' else 'C3 E3 | F3 D3 | A2 F2'
            closed=mode in ('opening','full')
            width=1 if mode=='opening' else 7 if mode=='full' else 6
            hands=[[x,0,1,'solo' if x==5 and mode=='bare-close' else 'unison'] for x in range(width)]
            jobs=[dict(key='C',meter=2,bpm=92,instrument=board,timing='micro',closing='key' if closed else 'open',
                    florid=1,school='continuo',text=text,passes=1,seed=295110+i,hands=hands,
                    finish=' '.join(text.split()[:2]) if i<2 else 'C3*2' if closed else '') for i in range(3)]
            outcome=execute('follow-up',board+'-'+mode,6,jobs)
            rows.append(outcome)
            print(outcome['label'],outcome['complete'],len(outcome['jobs']),
                  [v['issues'] for v in outcome['jobs']],flush=True)
    summary=dict(complete=sum(r['complete']for r in rows),jobs=sum(len(r['jobs'])for r in rows),
             issues=sum(len(j['issues'])for r in rows for j in r['jobs']),
             resolved=sum(sum(j['resolved'])for r in rows for j in r['jobs']),
             unresolved=sum(j['resolved'].count(False)for r in rows for j in r['jobs']),
             max_error=max([j['drift']for r in rows for j in r['jobs']]+[0.]))
    print(summary)
    out=HERE/(PINS['player'][:12]+'-'+PINS['bridge'][:8]+'-octave.json')
    out.write_text(json.dumps(dict(pins=PINS,summary=summary,rows=rows),indent=1,allow_nan=False)+'\n')


if __name__=='__main__':
    main()
