"""Test a backward reservation on the four observed failures using an isolated reader."""
import sys,json
from pathlib import Path
from unittest.mock import patch
D=Path(__file__).resolve().parent
L=D.parents[1]/'local/round044'
sys.path[:0]=[str(D),str(D.parent/'round042')]
from runner import init

def run(player):
    cases=json.loads((D.parent/'round043/transfer/panel.json').read_bytes())
    reader=init(player)
    from r028 import ground28 as g
    from r029 import join29
    from r043 import rehearse43
    import back44 as b
    reserve=g.reserve
    def reset(e,i,row,protect):
        b.plan(e,i,row,protect)
        return reserve(e,i,row,protect)
    report=[]
    for i in (74,90,92,72):
        cfg=cases[i]['cfg']
        with patch.object(rehearse43,'fresh',lambda:False):
            first=reader.chains(**cfg)
        base=reader.chains(**cfg)
        required=join29.sevenths(first,None)
        wanted=b.promises(first,required)
        missing=b.lost(base,wanted)
        assert missing
        with patch.object(g,'reserve',reset),b.preserve(first,missing) as reasons:
            q=reader.chains(**cfg)
        reader.verified43(q)
        log=q['round024'].get('rehearsal43',{})
        try:join29.complete(q,join29.sevenths(q,None),q['fingering']['assignments'])
        except ValueError:complete=False
        else:complete=True
        row=dict(index=i,missing=missing,remaining=b.lost(q,wanted),reasons=reasons[:4],
                 held=complete,mode=log.get('mode'),pinned=log.get('pinned'),log=log)
        report.append(row)
        print({k:v for k,v in row.items() if k!='log'},flush=True)
        (D/'trial.json').write_text(json.dumps(report,indent=1)+'\n')
if __name__=='__main__':run(sys.argv[1])
