"""Follow-up on the sole left-hand mismatch, without changing the proposed octave."""
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import trace39 as t


def main():
    cfg,ref=next((c,r) for c,r in t.jobs() if r['index']==92)
    t.enter()
    import reader,keyaudit,cadence11,substitution15,legacy06
    from r024.fixed24 import constrain
    from r029.join29 import complete
    from r028.ground28 import written
    from r025.anticipate.anticipate25 import commitments
    from copy import deepcopy
    from r028 import ground28
    captures=[]
    visits=[]
    saved=[]
    native,request,cadence=ground28.plan,ground28.handle,cadence11.Player.arrange
    def note(p):
        row=p['cadence_pairs'][-1]
        return dict(info={k:row.get(k) for k in ('width_draw','octave_probability','added_octave','arrival')},
                    grip=p['structure'][-1]['voicing'],withheld=p['fingering'].get('withheld_octave18'),
                    active=[(n['pitch'],n['track'],n['tick'],n['end']) for n in p['fingering']['assignments']
                            if n['end']>=23040],sha=p['round022']['sha256'])
    def report(base,*args):
        saved.append(deepcopy(base))
        captures.append(note(base))
        return native(base,*args)
    def observe(*args):
        p=request(*args)
        saved.append(deepcopy(p))
        captures.append(note(p))
        return p
    def view(self,i,events,kb):
        if i+1==len(self.e.sl):
            seen=kb.keys.get(55)
            tick=round(self.e.sl[i].t*960)
            shot=dict(slot=i,grip=self.e.path[i],
                      latest=(seen['a'],seen['u'],seen['hand']) if seen else None,
                      free_ms=(kb.abs(tick)-seen['off'])/960000 if seen else None,
                      occupied=sorted({m for _,_,m,h,_,_ in events if h=='R'}|
                                      {n['m'] for n in kb.keys.values() if n['hand']=='R' and n['u']>tick}),
                      withheld=getattr(self.e,'withhold_octave18',False))
            result=cadence(self,i,events,kb)
            shot.update(left=[r[:5] for r in result if r[3]=='L'])
            visits.append(shot)
            return result
        return cadence(self,i,events,kb)
    with t.patch.object(ground28,'plan',report),t.patch.object(ground28,'handle',observe),t.patch.object(cadence11.Player,'arrange',view):
        p=reader.chains(**cfg)
    assert t.sha(reader.verified38(p))==ref['midi']
    records=json.loads((t.OUT/'92.json').read_bytes())
    assert [r['sha'] for r in captures]==[ref['midi']]+[r['midi'] for r in records['attempts']]
    # Necessary physical test only. Do not alter a reader result, event trace or evidence record.
    original=saved[0]
    octave,=[n for n in original['fingering']['assignments'] if n['pitch']==55 and n['track']==1 and n['tick']==23061]
    attempts=[]
    for trial in saved[1:]:
        raw=keyaudit.decode(legacy06.encode(trial))
        rows=trial['fingering']['assignments']+[octave]
        keys=sorted((r['tick'],r['end'],r['pitch'],r['track']) for r in rows)
        changed=(keys,*raw[1:])
        assert keyaudit.scan(*changed)['passed']
        complete(trial,written(trial,{}),rows)
        offer=dict(fingering=dict(assignments=rows))
        probes=[]
        for cut in (records['start'],records['earlier']):
            witness=constrain(original,offer,changed,cut)
            ok=bool(witness and substitution15.verify(*changed,witness['assignments']) and
                    commitments(dict(fingering=witness),cut)==commitments(original,cut))
            probes.append(dict(cut=cut,physical=ok))
        attempts.append(probes)
    (t.OUT/'octave.json').write_bytes(t.encoded(dict(offers=captures,visits=visits,mechanical=attempts)))
    print('physical only',attempts)
    for c in captures:print(c)
    print('last',visits[-1])


if __name__=='__main__':
    main()
