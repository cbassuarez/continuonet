"""Paired interventions are private calculations within one reader job."""
from functools import wraps

from r024 import ledger24
from .returns import echo25


def paired(lock,decline):
    def decorate(read):
        @wraps(read)
        def guarded(*args,**kw):
            repeat=kw.get('repeat')
            if repeat is None:
                return read(*args,**kw)
            if (kw.get('clauses') or any(kw.get(k) is not None
                    for k in ('remember','stroke','pince','opening','upper','study'))):
                raise ValueError('Only one return experiment at a time')
            with lock,echo25.policy(repeat):
                if repeat.get('trace') or repeat.get('hide'):
                    return read(*args,**kw)
                control=dict(repeat,hide=True)
                base=read(*args,**dict(kw,repeat=control))
                if base['round024']['echo25']['status']=='declined':
                    report=dict(passed=False,checks={'opportunity':False},changed=False)
                else:
                    try:
                        with echo25.matched(base):
                            trial=read(*args,**kw)
                        report=echo25.compare(base,trial,repeat)
                    except decline:
                        report=dict(passed=False,checks={'verified':False},changed=False)
                p=trial if report['passed'] else base
                evidence=p['round024']['echo25']
                if not report['passed']:
                    evidence.update(status='declined',requested=dict(repeat))
                evidence['comparison']=report
                p['round024']['evidence']=ledger24.evidence(p)
                return p
        return guarded
    return decorate
