"""Instrument the same 41 setup to locate when the early proposal is lost."""
from pathlib import Path
from unittest.mock import patch
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import inspect45 as c
import pivot45

def main():
    seal=c.enter()
    from r044 import back44
    import voice15,reader
    native=voice15.Player.prepare
    out=[]
    def prepare(p,k,protect):
        ctx=back44._active.get()
        if not ctx or 12 not in ctx[0] or not 10<=k<=12:return native(p,k,protect)
        def current():
            e=p.env
            return dict(due=p.due,path=e.path[10:14],entry=sorted(e.enter[k]),leave=sorted(e.leave[k]))
        before=current()
        native(p,k,protect)
        after=current()
        trial=[]
        pivot45.lead_in(p.env,k+1,protect,trial)
        row=dict(slot=k,before=before,after=after,new=current())
        if row not in out:out.append(row)
    with patch.object(voice15.Player,'prepare',prepare):p=reader.chains(**c.JOBS[41]['cfg'])
    assert c.verified(p)['midi']==c.CROSS[41]['after']
    print(out)
    (c.D/'follow.json').write_text(json.dumps(dict(seal=seal,rows=out),indent=1)+'\n')


if __name__=='__main__':main()
