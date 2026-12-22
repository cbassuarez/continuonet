"""Replay the feedback from actual MIDI, testing intervention boundaries."""
import json
from pathlib import Path
from collections import Counter
import keyaudit,play,record,verify,assess10,replay,ear10,intervention10,sonority9
from keybed import tick
def read(name):
    return json.loads(Path('results',name+'.json').read_text())
def check(name,c):
    p=read(name)
    data=Path('listening',name+'.mid').read_bytes()
    assert assess10.encode(p)==data
    totals=assess10.validate(data,p)
    assert not totals['cadential_gaps'],(name,'cadence')
    assert p['tuning']=='quarter-comma meantone, A415'
    notes,tempo,ppq=keyaudit.decode(data)
    inputs=[]
    for i,s in enumerate(p['structure']):
        a=tick(s['t']);b=tick(s['t']+s['d'])
        inputs.append([(m,max(t,a),min(u,b)) for t,u,m,h in notes if h==2 and t<b and u>a])
    opts=dict(c.get('rh_options',{}),replay=inputs)
    regenerated=play.perform(**dict(c,rh_options=opts))
    assert assess10.encode(regenerated)==data,name
    for field in ('memory','trajectory','voicelines','structure'):
        assert json.loads(json.dumps(regenerated[field]))==p[field],(name,field)
    # Verify actual played shape, allowing finger displacement, key delay
    # and the first pitch already sounding from the preceding segment.
    for i,log in enumerate(p['voicelines']):
        totals['observations']+=1
        if log['action']=='base':continue
        totals['active']+=1
        for j,(pitch,t) in enumerate(zip(log['keys'],log['onsets'])):
            audible=any(h==2 and m==pitch and (a==t or j==0 and a<t<u) for a,u,m,h in notes)
            totals['shape_notes']+=1
            if not audible:totals['displaced']+=1
    return totals
def examples():
    specs=[('six','six-forget',2),('six','six-plain',1),('running','running-forget',109),
           ('turn','turn-endpoint',26),('ciaccona','ciaccona-forget',31),('late','late-forget',123)]
    proof={}
    for a,b,i in specs:
        if not Path('results',b+'.json').exists():continue
        p,q=read(a),read(b)
        r=intervention10.compare(p,q,i)
        r.update(start_seconds=round(.13+record.clock(p)[1](r['start']/960),4))
        for label,y in [('original',p),('control',q)]:
            l=y['voicelines'][i]
            r[label]=dict(keys=l.get('keys'),voices=l['voices'],grip=l['grip'],source=l.get('source'),read=l.get('reading'))
        proof[b]=r
    return proof
def main():
    names=json.load(open('inputs/demos.json'))
    totals=Counter();summary={}
    for name,c in names.items():
        summary[name]=check(name,c)
        totals.update(summary[name])
    controls=examples()
    print(totals,flush=True)
    print([(k,v['changed_pitches']) for k,v in controls.items()])
    report=dict(summary=totals,files=summary,contrasts=controls)
    Path('results/proof10.json').write_text(json.dumps(report,indent=1))
    ka=keyaudit.audit(Path('.'))
    assert ka['passed']
    Path('results/keys.json').write_text(json.dumps(ka,indent=1))
if __name__=='__main__':main()
