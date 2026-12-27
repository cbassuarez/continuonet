"""The new return can use only a key free of unfinished cadential work."""
def ready(player,i):
    e=player.env
    if i+1>=len(e.sl):return True
    a,b=e.sl[i:i+2]
    if a.b-b.b!=1 or b.role not in ('53','_') or b.part:return True
    root=b.b%12
    if a.degrees.get(6)!=(root-2)%12:return True
    if a.degrees.get(7)==root and a.degrees.get(3)==(root+5)%12:
        return any(m%12==root for m in e.leave[i]&e.carry[i+1])
    from r080.arrival80 import approach
    if approach(a,b) and any(m%12==a.b%12 for m in e.path[i]):return False
    return True
