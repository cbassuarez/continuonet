"""Post hoc inspection. Recover an earlier draft without changing any solver input or output."""
from pathlib import Path
from unittest.mock import patch
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from read45 import HERE,DATA,LOCAL,ARCHIVES,FROZEN,PINS,sha,check,init,fp,encode,jobs

PLAYER=LOCAL/'round045/player-6dd3c984d187'
SEAL='84285b9549e36048c94be14ba5810b7a326161519a8fa328bda4c99ffff861e4'
BEFORE,CURRENT=[LOCAL/k for k in ARCHIVES]


def recorded(player,pin):
    raw=(DATA/(player.name+'.json')).read_bytes()
    doc=json.loads(raw)
    assert doc['archive']==pin and doc['frozen']==FROZEN
    assert doc['driver']==sha((HERE/'read45.py').read_bytes())
    return doc['results'],sha(raw)


def allreads():
    (a,x),(b,y),(c,z)=[recorded(p,q) for p,q in zip([BEFORE,CURRENT,PLAYER],[*ARCHIVES.values(),SEAL],strict=True)]
    return a,b,c,(x,y,z)


def changed(a,b,c):
    for i,(r,s,t) in enumerate(zip(a,b,c,strict=True)):
        assert i==r['index']==s['index']==t['index']
        if s.get('midi')!=t.get('midi') or 'turn45' in t.get('new',{}):yield i


def acquire(item,baseline,want):
    import reader,keyaudit,legacy06,substitution15
    from r028 import ground28
    captures=[]
    root=ground28.plan
    def save(base,*args,**kwargs):
        # Passive copy of the actual R044 first draft, including its native MIDI.
        if not captures:
            data=legacy06.encode(base)
            raw=keyaudit.decode(data)
            assert sha(data)==base['round022']['sha256']
            notes,tempo,ppq=raw
            rows=base['fingering']['assignments']
            assert ppq==960 and keyaudit.scan(*raw)['passed']
            assert substitution15.verify(*raw,rows)
            assert notes==sorted((r['tick'],r['end'],r['pitch'],r['track']) for r in rows)
            actions=[[n['i'],round(n['on']*960),round(n['end']*960),n['m'],n['kind']]
                     for n in base['actions'] if n['hand']=='R']
            assert [(a,b,m) for a,b,m,h in notes if h==2]==sorted((a,b,m) for i,a,b,m,k in actions)
            captures.append(json.loads(encode(dict(midi=sha(data),tempo=tempo,structure=base['structure'],
                rows=rows,actions=actions,lines=[dict(strikes=v.get('strikes',[])) for v in base['voicelines']]))))
        return root(base,*args,**kwargs)
    with patch.object(ground28,'plan',save):
        p=reader.chains(**item['cfg'])
    assert sha(reader.verified24(p))==baseline['midi']
    assert fp(p['fingering']['assignments'])==baseline['fingers']
    donor,=captures
    assert donor['midi']==want and donor['midi']==baseline['ground']['source']
    return donor


def main():
    old,prior,current,pins=allreads()
    check(CURRENT.with_suffix('.zip'),list(ARCHIVES.values())[1])
    init(CURRENT)
    panel=jobs()
    saved={}
    for i in changed(old,prior,current):
        t=current[i]['new']['turn45']
        wanted=t['draft']
        if old[i]['midi']==wanted:
            saved[i]=dict(origin='R042',draft=old[i])
        else:
            earlier=acquire(panel[i][1],prior[i],wanted)
            saved[i]=dict(origin='R044-pre-reservation',draft=earlier)
        print(i,saved[i]['origin'],flush=True)
    output=encode(dict(captures=pins,records=saved,driver=sha(Path(__file__).read_bytes())))
    path=DATA/'donors.json'
    if path.exists():assert output==path.read_bytes()
    else:path.write_bytes(output)
    print(sha(output))


if __name__=='__main__':main()
