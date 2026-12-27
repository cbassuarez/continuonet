"""Identify partial decoder warnings and album-level exclusions before any fitting."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import json,sys,re,subprocess
sys.path.insert(0,str(Path(__file__).resolve().parent))
from measure63 import D,book,skip,catalog,src,digest
from measure import ROOT
def album(k):
    return bool(re.search('goldberg|bachgold|988|arpeggiando',catalog[k]['url'],re.I))
def examine(k):
    if skip(k) or album(k):return dict(exclude=skip(k) or 'same album')
    if k in src:filename=ROOT.parent/'sources15'/(k+'.mp3')
    else:filename=next((ROOT/'corpus15'/('imslp' if k.startswith('i')else'commons')).glob(k+'.*'))
    assert digest(filename)==book[k]['sha']
    proc=subprocess.run(['ffmpeg','-nostdin','-threads','1','-v','error','-i',str(filename),'-ac','1',
                    '-ar','16000','-f','null','-'],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    if proc.returncode or proc.stderr:return dict(exclude='decoder',status=proc.returncode,
        message=sorted({re.sub(r'\[.*?\] ','',row).strip() for row in proc.stderr.decode().splitlines()})[:5])
    return {}
if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=3)as pool:rows=dict(zip(book,pool.map(examine,book),strict=True))
    skips={k:v for k,v in rows.items()if v}
    print(Counter((v['exclude'],book[k]['player'])for k,v in skips.items()))
    (D/'integrity.json').write_text(json.dumps(dict(index=digest(D/'inventory.json'),files=len(rows),excluded=skips),indent=1)+'\n')
