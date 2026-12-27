"""Check all implicated recordings through a strict decoder. Keep aggregate motor measures only."""
from pathlib import Path
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import subprocess,json,sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from turns import DEST
from extract import D,ROOT,src,screen,catalog,split

def check(k):
    path=(ROOT.parent/'sources15'/(k+'.mp3') if k in src else
        next((ROOT/'corpus15'/('imslp' if k.startswith('i')else 'commons')).glob(k+'.*')))
    def good(seconds=None):
        extra=['-t',str(seconds)] if seconds is not None else []
        p=subprocess.run(['ffmpeg','-nostdin','-xerror','-v','error','-i',str(path),*extra,
            '-map','0:a:0','-f','null','-'],capture_output=True)
        return not p.returncode and not p.stderr
    full=good()
    table=[];internal=[]
    def capture(label,t,u,strict):
        ok=full or good(t[-1]+1.)
        table.append(dict(kind=label,exact=strict,throughWindow=ok,window=[round(float(t[0]),3),round(float(t[-1]),3)]))
        internal.append((label,strict,ok,t,u))
    a=screen(k,capture)
    assert a==json.loads((DEST/(k+'.json')).read_bytes())
    return dict(whole=full,part=split(k),**{f:catalog[k][f]for f in ('player','work','license','url')},cases=table),internal
def main():
    files=sorted(k for k in catalog if any(json.loads((DEST/(k+'.json')).read_bytes()).get('events',{}).get(s)
        for s in ('pivot','dyad','restrike')))
    items={};allrows=[]
    with ProcessPoolExecutor(max_workers=3)as pool:
        for k,(m,rows) in zip(files,pool.map(check,files),strict=True):
            items[k]=m
            for r in rows:allrows.append((k,*r))
    def quant(a):return np.percentile(np.array(a)*1000,[10,50,90]).round(2).tolist()
    def stats(rows):
        def clocks(i):
            seq=[v[i]for v in rows]
            q=dict(width=quant([x[-1]-x[0]for x in seq]))
            if rows[0][1]=='dyad':
                q['inner']=quant([x[j+1]-x[j]for x in seq for j in (0,2)])
                q['turn']=quant([x[2]-x[1]for x in seq])
                q['startSpacing']=quant([x[2]-x[0]for x in seq])
            else:q['gaps']=quant([v for t in seq for v in np.diff(t)])
            return q
        return dict(n=len(rows),files=len(set(v[0]for v in rows)),players=len(set(catalog[v[0]]['player']for v in rows)),
            broad=clocks(-2),harmonic=clocks(-1)) if rows else dict(n=0)
    result={}
    for label in ('pivot','dyad'):
        rows=[r for r in allrows if r[1]==label]
        result[label]=dict(all=stats(rows),exact=stats([r for r in rows if r[2]]),
          exactDecoded=stats([r for r in rows if r[2]and r[3]]),
          exactWhole=stats([r for r in rows if r[2]and items[r[0]]['whole']]))
    (D/'references.json').write_text(json.dumps(dict(summary=result,sources=items),indent=1,ensure_ascii=False)+'\n')
    print('sources',len(files),'pass',sum(q['whole']for q in items.values()),flush=True)
if __name__=='__main__':main()
