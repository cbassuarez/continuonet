"""Count actual hand order and direction separately from full-grip overlap."""
from pathlib import Path
from collections import Counter
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from readings import *

def detail(stage):
    import reader,keyaudit
    from r029 import join29
    from r055 import guard55
    fp=get(D/(stage+'.json'))
    data=Counter()
    counts=Counter()
    seen=set()
    for (key,p,err),(_,q),trial in zip(load(stage),pickle.loads(gzip.decompress((OUT/(stage+'-proposal.gz')).read_bytes())),fp['rows'],strict=True):
        if p is None or q is None:
            data['declined']+=1
            continue
        digest=sha(reader.verified24(q));seen.add(digest)
        data['calls']+=1
        data['contacts']+=len(q['actions'])
        status=q['round024'].get('performance54',{})
        if (status.get('wanted_roll') or {}).get('mode')=='wave':
            data['wave_'+status['status']]+=1
        assert trial['key']==key and trial['after']['midi']==digest
        for i,r in sorted(join29.sevenths(q,None).items()):
            summary=next(row for row in trial['after']['joins'] if row['i']==i)
            s,t=q['structure'][i:i+2]
            if q['key']!='Cm' or (s['b'],t['b'])!=(44,43):continue
            before=tuple(v%12 for v in s['voicing'])
            if set(before)!={7,0,5}:continue
            k=before.index(7)
            third=11 if r['degree']=='V' else 10
            after=tuple(v%12 for v in t['voicing'])
            name=' '.join(('order',str(k),r['degree']))
            counts[name]+=1
            data['ab_to_g']+=1
            if summary['passed']:data['ab_to_g_passed']+=1
            assert s['voicing'][k]==t['voicing'][k]==summary['carry'][2]
            assert set(after)=={7,third,2}
            a,b,z=[round(v*960) for v in (s['t'],t['t'],t['t']+t['d'])]
            held=[n for n in q['fingering']['assignments'] if n['track']==2 and n['tick']<b<n['end'] and n['pitch']==s['voicing'][k]]
            assert len(held)==1
            counts['held MIDI '+str(held[0]['pitch'])]+=1
            steps={0:12-third,5:3,7:0}
            direct=[(l,m,n) for l,(m,n) in enumerate(zip(s['voicing'],t['voicing'])) if m!=n and m-n==steps[m%12]]
            if len(direct)==2:
                data['both_chord_directions']+=1
                def lastfirst(l,m,n):
                    incoming=q['voicelines'][i+1]['voices'][l]
                    going=q['voicelines'][i]['voices'][l]
                    return bool(going and incoming and going[-1][0]==m and incoming[0][0]==n)
                if all(lastfirst(*d) for d in direct):data['both_adjacent_voice_pitches']+=1
                fresh=lambda y,m:any(h==2 and k==m and x==y for x,u,k,h in notes)
                off=lambda y,m:any(h==2 and k==m and u==y for x,u,k,h in notes)
                notes=keyaudit.decode(reader.verified24(q))[0]
                if all(off(b,m) and fresh(b,n) for l,m,n in direct):data['both_exact_at_tick']+=1
            else:data['other_direction']+=1
    data['distinct_midi']=len(seen)
    return dict(data=data,counts=counts,source=sha((D/(stage+'.json')).read_bytes()))

if __name__=='__main__':
    init()
    result={stage:detail(stage) for stage in sys.argv[1:]}
    print(json.dumps(result,indent=1))
    if set(result)=={'held','dev','prior'}:
        target=D/'directions.json'
        if target.exists():assert get(target)==result
        else:target.write_text(json.dumps(result,indent=1)+'\n')
