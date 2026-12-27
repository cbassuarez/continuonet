"""Use the saved seconds, no model imports and no new performance."""
from hashlib import sha256
from pathlib import Path
import json

HERE=Path(__file__).resolve().parent
SOURCE=HERE.parents[2]/'local/round035/takes-study/source.json'
PIN='72bf4c1e36c29d7706d8a7fd43f7b758ac9f99410cd3a4e299a5da8f41305df2'


def pitch(m):
    return ('C','D♭','D','E♭','E','F','G♭','G','A♭','A','B♭','B')[m%12]+str(m//12-1)


def ms(t):
    return round(t*1000,3)


def measure(tag,row):
    t=row['take']
    a,b,c=t['bass'][2:5]
    third=4 if 'major' in tag else 3
    notes=[(m,u,v) for m,u,v,r in t['notes'] if u<c and v>a]
    assert any(m==49 and u==a for m,u,v in notes)
    assert any(m==48 and u==b for m,u,v in notes)
    upper=[(m,u,v) for m,u,v in notes if m>49]
    def describe(e):
        m,u,v=e
        return dict(note=pitch(m),on=ms(u-b),end=ms(v-b),duration=ms(v-u))
    common,=[n for n in upper if n[0]%12==0 and n[1]<b<n[2]]
    third_note,=[n for n in upper if n[0]%12==third and b<=n[1]<c]
    when=b+(c-b)/5
    sounding=[m for m,u,v in upper if u<=when<v]
    assert all(m%12!=7-third for m in sounding)
    correct=any(m%12==third for m in sounding)
    assert correct==tag.endswith('-earlier') and common[0]==72
    return dict(approach_s=a,arrival_s=b,next_s=c,check_ms=ms(when-b),
                active_at_check=sorted(map(pitch,sounding)),correct_early_third=correct,
                common=describe(common),third=describe(third_note),
                approach=[describe(n) for n in upper if n[1]<b],
                arrival=[describe(n) for n in upper if n[1]>=b])


if __name__=='__main__':
    assert sha256(SOURCE.read_bytes()).hexdigest()==PIN
    source=json.loads(SOURCE.read_bytes())
    takes=source['takes']
    assert len(takes)==8
    results={}
    for tag,r in takes.items():
        t=r['take']
        other=takes[tag.rsplit('-',1)[0]+'-base']['take']
        a=t['bass'][2]
        assert t['bass']==other['bass']
        assert [n for n in t['notes'] if n[1]<a]==[n for n in other['notes'] if n[1]<a]
        results[tag]=m=measure(tag,r)
        print(tag,m['third'],m['common'],m['active_at_check'])
    (HERE/'results.json').write_text(json.dumps(dict(sha256=PIN,takes=results),
                                                 indent=1,ensure_ascii=False)+'\n')
