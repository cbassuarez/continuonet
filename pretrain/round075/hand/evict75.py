"""Press and release a fresh pair of bars at each step. Rebuild the moving window from scratch."""
from pathlib import Path
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'round071/hand'))
from batch71 import earlier,pan,spec,A,B,C,D2,base
from proof71 import pulse
def exercise(v,mode,count=10):
    from r071 import motif70
    import reader
    assert reader.chains is getattr(reader,'round'+v)
    setups={'keys':('harpsichord',73,756000),'organ':('organ',83,756100),
            'compound':('harpsichord',76,756200),'pace':('harpsichord',97,756300)}
    instrument,bpm,seed=setups[mode]
    after=None;keys=[];bass=[];extent=0;rows=[]
    pattern=[A,B,C,D2]
    seq=None
    from timeline29 import append,test
    from r024.ledger24 import fingerprint
    for j in range(count):
        text=pattern[j%4];nextbar=pattern[(j+1)%4].split('|')[0].strip()
        meter='6/8'if (mode=='compound' and j==4) else ('3/4'if j%2 else 3)
        rate=[60,91,79,104][j%4] if mode=='pace'else bpm
        cfg=dict(base(text,1,seed+j),finish=nextbar,meter=meter,instrument=instrument,bpm=rate,
                 continuation=dict(keep=4,after=after))
        p=reader.chains(**cfg)
        raw=reader.verified24(p)
        cut=p['round024']['join29']
        assert cut['before']==(after and after['digest'])
        after=json.loads(json.dumps(cut['after']))
        body=after['body'];w=body['physical']
        assert body['starts']==[0] and w['cut']==5760 and cut['keep']==4 and body['stages']==j+1
        assert fingerprint(body)==after['digest']
        assert not any(s.get('return70')for s in p['voicelines'][4:])
        seq=append(seq,w,cut['pause_ms'])
        assert test(seq)
        if meter=='6/8':bass=[];keys=[]
        else:
            for r in w['rows']:
                if r['track']==2:keys.append((r['tick']+extent,r['end']+extent,r['pitch'],2))
                if r['track']==0:bass.append((r['tick']+extent,r['pitch']))
        extent+=w['cut']
        expected=[(x-extent,m)for x,m in sorted(bass)[-16:]]
        found,contacts,down=motif70.prefix(after)
        assert sorted(down)==expected and [(a,m)for a,b,m in found]==expected
        if expected:
            left=expected[0][0]
            kept=sorted((max(left-1,a-extent),b-extent)for a,b,m,h in keys if b>left+extent)
            assert sorted(contacts)==kept
            for instant in range(left,0,960):
                assert motif70.pulse(contacts,instant)==pulse(keys,instant+extent)
        else:assert not contacts
        assert ('pulse72'in body)==(len(expected)>4)
        record=dict(turn=j+1,seed=seed+j,meter=meter,bpm=rate,pause=cut['pause_ms'],span=len(down),
                   kept=len(contacts),duration=w['cut'],bytes=len(pan.encode(body.get('pulse72',{}))),
                   history=after['digest'],midi=pan.sha(raw),
                   reads=[r['return70']['events']for r in p['voicelines']if r.get('return70')])
        rows.append(record)
        print(mode,j,record['span'],record['reads'],record['bytes'],flush=True)
    return rows
if __name__=='__main__':
    v,mode=sys.argv[1:]
    seal=earlier.init(v)
    sys.path.insert(0,str(D.parents[1]/'round029'))
    rows=exercise(v,mode)
    (D/(mode+'.json')).write_text(json.dumps(dict(archive=seal['after_sha256'],turns=rows),indent=1)+'\n')
