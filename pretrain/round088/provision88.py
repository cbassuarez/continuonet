"""A held-key proposal must fit the live fingering before the moving part starts."""

def accepted(r,i,bed):
    row=r.log[-1]
    turn=row.get('continuation86')
    if not turn or turn['lift']>=turn['was']:return True
    from r080.arrival80 import _ACTIVE
    state=_ACTIVE.get()
    if state is None or r.a!=state.cut:return True
    # This is a trial bed. Its fresh keys have passed the key-down tests.
    # Its earlier sounding keys share the tentative gates of the live bed.
    import substitution15,voice15
    from r024.fixed24 import constrain
    ns=sorted(voice15.parts(r.kb.notes+bed.notes))
    decoded=ns,r.tempo15,960
    witness=substitution15.solve(*decoded)
    if not witness['passed']:return False
    earlier=[n for n in state.assignments if n['tick']<r.b]
    base=dict(fingering=dict(assignments=earlier))
    fixed=constrain(base,dict(fingering=witness),decoded,state.cut)
    return bool(fixed)
