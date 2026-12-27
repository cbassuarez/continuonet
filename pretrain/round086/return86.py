"""Availability of a sounding principal during a proposed ornament."""
def release(bed,active,principal,pitch,seq):
    key=bed.keys[pitch]
    if (pitch==principal and key is active.get(principal) and seq and
        seq[0][2]==principal and seq[0][0]>key['a'] and key['hand']=='R'):
        # The first part is continuous with this key. Its proposed lift
        # supersedes the unornamented gate. Each later use has its own
        # refractory period in the caller's per-pitch ready table.
        return bed.abs(seq[0][1])
    return key['off']
