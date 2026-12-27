"""Optional R021 worker hook. Call handle(job, respond) inside the isolated child."""
from contextlib import contextmanager
from hashlib import sha256
import math
from unittest.mock import patch

from .policy import (MODES, contour, inspect, opportunities, predict, protected,
                     ranks, requests, target, weights)


def _slot(s, grip):
    return dict({name:getattr(s,name) for name in
                 ('b','bass','d','beat','cycle','event','degrees','part','role')}, voicing=grip)


def _options(player, i, marked):
    env = player.env
    if i+1 >= len(env.sl) or env.reading or env.organ or not env.guarded:
        return None
    a,b = [_slot(env.sl[j],env.path[j]) for j in (i,i+1)]
    row = target(env.tag['key'],a,b,i+2 == len(env.sl),marked.get(b['event']))
    return (row, ranks(a,b,env.meter)) if row else None


def _logodds(p):
    return math.log((1-p+.02)/(p+.02))


@contextmanager
def _install(mode, marked, audit, reference):
    # R021 in an isolated process. Native generation, MR09, fingers and all validators stay in place.
    import voice20, play
    cls = voice20.Player
    propose, choose = cls.proposals, cls.decide14
    play_native = play.perform

    def matched(*args, **kwargs):
        # R021's matched-clock experiment takes microseconds per beat from the same seed.
        # Keep the wrapper's checks on caller-supplied controls intact.
        if kwargs.get('clock33') is not None:
            raise ValueError('Choose only one matched-clock study')
        return play_native(*args, **dict(kwargs,clock33=[int(e['mpb']) for e in reference['trajectory']]))

    def proposals(self, i, events):
        pool = list(propose(self,i,events))
        context = _options(self, i, marked)
        if context and pool:
            row, inputs = context
            free = [q for q in pool if not protected(row,*inputs[q['rank']][2:4])]
            audit.append(dict(slot=i, head='available', ranks=[int(q['rank']) for q in pool],
                              free=[int(q['rank']) for q in free]))
            self.pool20 = pool = free
        yield from pool

    def decide(self,i,head,base,features):
        context = _options(self,i,marked) if head in (1,2) and self.pool20 else None
        if not context or (head==1 and len(base)!=3) or (head==2 and len(base)!=len(self.pool20)):
            return choose(self,i,head,base,features)
        row, inputs = context
        if mode=='rules':
            # Suppress this *entry decision* only. Other native gestures can still be audible.
            if head==1:
                audit.append(dict(slot=i, head='entry', plain=True))
                return 1, [0.,1.,0.]
            return choose(self,i,head,base,features)
        p = predict(inputs, mode)
        prior = weights()['prior']
        index = [q['rank'] for q in self.pool20]
        scores = []
        # Use the host and a proposed pitch path only. No future key-down times or choices.
        for q in self.pool20:
            j = q['rank']
            path = list(q.get('keys') or [])
            kind = contour([*path,inputs[j][3]]) if len(path)>1 else 0
            f = _logodds(p[j,0]) - _logodds(prior[0])
            # The direction score affects ranking, not the amount of activity.
            if kind:
                shape = math.log((p[j,kind]+.02)/(1-p[j,0]+.04))
                shape -= math.log((prior[kind]+.02)/(1-prior[0]+.04))
            else:
                shape = 0.
            scores.append((f, shape))
        if head==1:
            # More proposals for one voice should not make it more prominent.
            distinct = {j:score[0] for j,score in zip(index,scores)}
            offset = [0.,0.,math.tanh(.55*sum(distinct.values())/len(distinct))]
        else:
            z = [f+.35*shape for f,shape in scores]
            offset = [1.2*math.tanh(.65*(v-sum(z)/len(z))) for v in z]
        result = choose(self,i,head,[u+delta for u,delta in zip(base,offset)],features)
        audit.append(dict(slot=i, head='entry' if head==1 else 'rank',
                          ranks=list(map(int,index)), offset=[round(x,6) for x in offset],
                          chosen=int(result[0]), probabilities=list(map(float,result[1]))))
        return result

    with patch.object(cls,'proposals',proposals), patch.object(cls,'decide14',decide), \
            patch.object(play,'perform',matched):
        yield


def compare(reference, proposed, landings=None):
    """Only the realized musical result can authorize a change."""
    import keyaudit, legacy06
    previous, t0, q0 = keyaudit.decode(legacy06.encode(reference))
    current, t1, q1 = keyaudit.decode(legacy06.encode(proposed))
    trace = inspect(proposed,landings)
    start = min(x['start'] for x in trace)
    errors = [fault for r in trace for fault in r['faults']]
    prefix = lambda notes:[(a,min(b,start),m,h) for a,b,m,h in notes if a<start]
    left = lambda notes:[r for r in notes if r[-1]!=2]
    if prefix(previous)!=prefix(current):
        errors.append('changed prefix')
    if t0!=t1 or q0!=q1:
        errors.append('changed clock')
    if left(previous)!=left(current):
        errors.append('changed bass')
    for key in ('key','structure','bass','expanded','seed','registration'):
        if reference[key]!=proposed[key]:
            errors.append('changed '+key)
    return errors, trace


def handle(job, respond, mode='learned', landings=None):
    """Run after R021 imports, in the same single-job process as mr06/perform.py."""
    import legacy06
    if mode not in MODES:
        raise ValueError('Unknown R022 cadence mode')
    marked = requests(landings)
    reference = respond(job)
    reference_hash = sha256(legacy06.encode(reference)).hexdigest()
    record = dict(mode=mode, reference=reference_hash, selected=weights()['selected'],
                  changed=False, offered=[], errors=[], approaches=inspect(reference,marked))
    selected = reference
    if record['approaches'] and mode!='first':
        try:
            with _install(mode, marked, record['offered'], reference):
                alternate = respond(job)
            raw = legacy06.encode(alternate)
            record['proposed'] = sha256(raw).hexdigest()
            errors, trace = compare(reference,alternate,marked)
            record['errors'] = errors
            if not errors:
                selected = alternate
                record.update(changed=record['proposed']!=reference_hash, approaches=trace)
        except (ValueError, legacy06.Rejected) as exc:
            record['errors'] = ['native check declined the proposal',str(exc)[:300]]
    # Return a separate dictionary. Keep the original object and both MIDI digests intact.
    return dict(selected, r022_cadence=record)
