"""Describe every later change separately from the intended nine attacks."""
import sys,json
from pathlib import Path
from collections import Counter
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
import panel69 as p
import confirm69
from check69 import clock
def main():
    counts=Counter();reports={}
    for panel in (*p.panels,'unseen','confirm'):
        info=json.loads((D/(panel+'.json')).read_bytes())
        assert not info['problems'] and info['archive']==p.spec('069')['after_sha256']
        active={r['name']:r for r in info['changes']if r['action']=='brush'}
        if not active:continue
        get=confirm69.get if panel=='confirm'else lambda v:p.get(v,panel)
        for a,b in zip(get('068'),get('069'),strict=True):
            label=f"{a['i']}-{a['arm']}"
            if label not in active:continue
            r=active[label];stop=r['stop']
            earlier,now=[[(t,u,m)for t,u,m,h in p.pan.keys(v['rows'])if t>stop and h==2]for v in (a,b)]
            assert len(earlier)==len(now)
            same=earlier==now
            assert same==r['sameBeyondGrip']
            pitches=0;times=0;offs=0;moves=[]
            def grip(rows):return [[m for t,m in f['extra62']]for v in rows if (f:=v.get('flow54'))]
            old,new=[grip(v['lines'])for v in (a,b)]
            before,after=clock(a),clock(b)
            for (t,u,m),(x,y,n)in zip(earlier,now,strict=True):
                times+=t!=x;offs+=u!=y;pitches+=m!=n
                if m==n:
                    moves.extend([abs(after(0,x)-before(0,t)),abs(after(0,y)-before(0,u))])
            d=dict(count=len(now),pitchChanges=pitches,attackChanges=times,releaseChanges=offs,
                   sameBlockPitches=old==new,maxSamePitchShiftMs=round(max(moves,default=0),5))
            reports[panel+'/'+label]=d
            counts['brushes']+=1
            counts['laterChanges']+=not same
            counts['laterAttack']+=bool(times)
            counts['laterRelease']+=bool(offs)
            counts['laterPitch']+=bool(pitches)
            counts['blockPitch']+=old!=new
    assert len(reports)==counts['brushes']==52
    result=dict(archive=p.spec('069')['after_sha256'],counts=counts,rows=reports)
    (D/'after.json').write_text(json.dumps(result,indent=1)+'\n')
    print(counts,max(v['maxSamePitchShiftMs']for v in reports.values()))
if __name__=='__main__':main()
