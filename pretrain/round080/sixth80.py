"""The departing bass belongs to the left hand in a simple Phrygian approach."""

def approach(a,b):
    """Use the spelling, literal figures and the recognized local function together."""
    if (a.role!='6' or b.role not in ('_','53') or getattr(a,'phrygian',None)!=b.b%12
        or a.b-b.b!=1 or a.degrees.get(6)!=(b.b-2)%12 or
        set(a.degrees)!={1,3,6} or a.b%12 in a.must or b.part
        or (a.degrees[3]-a.b)%12 not in (3,4)
        or (b.degrees.get(3,b.b)-b.b)%12 not in (3,4)):return False
    names='CDEFGAB'
    return (names.index(a.bass[0])-names.index(b.bass[0]))%7==1

def vocabulary(s,choices):
    if not getattr(s,'depart80',False):return choices
    allowed=tuple(v for v in choices if all(m%12!=s.b%12 for m in v))
    return allowed or choices
