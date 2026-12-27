"""Compose immutable hand records and check all positions from the opening."""
import keyaudit,substitution15


def append(prior,part,gap):
    end=prior['cut'] if prior else 0
    k=end+gap
    rows=list(prior['rows']) if prior else []
    tempo=list(prior['tempo']) if prior else []
    if gap:
        tempo.append((end,960000))
    tempo.extend((a+k,u) for a,u in part['tempo'])
    for n in part['rows']:
        q=dict(n,tick=n['tick']+k,end=n['end']+k)
        if 'transfer' in q:
            t=n['transfer']
            q['transfer']=dict(t,start=t['start']+k,end=t['end']+k)
        rows.append(q)
    return dict(rows=rows,tempo=tempo,cut=k+part['cut'])


def test(seq):
    raw=[(n['tick'],n['end'],n['pitch'],n['track']) for n in seq['rows']],seq['tempo'],960
    return keyaudit.scan(*raw)['passed'] and substitution15.verify(*raw,seq['rows'])


