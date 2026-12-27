"""Independent pitch spelling, figure parser, literal test, reader and real editor."""
from pathlib import Path
import json,sys
from collections import Counter
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from transfer73 import earlier,spec,OUT
def test(v):
    seal=earlier.init(v)
    import figures,figcheck
    src=json.loads((OUT/'letters.json').read_bytes())
    tally=Counter();differences=[]
    for sig,name,symbol,written,letter,alt in src['rows']:
        pitch=([0,2,4,5,7,9,11][letter]+alt)%12
        bass=name+':'+symbol
        slot,=figures.read(bass,sig)['slots']
        req,=list(figcheck.parse(bass,sig))[0][-1]
        assert req['pc']==slot.degrees[3]
        assert figures.decode(name,symbol,sig)[3][3]==slot.degrees[3]
        assert figures.decode(name,written,sig)[3][3]==pitch
        assert figures.read(symbol,sig,bass=name)['slots'][0].degrees[3]==slot.degrees[3]
        if slot.degrees[3]!=pitch:differences.append([sig,name,symbol,slot.degrees[3],pitch])
        if symbol+'3'!=written:tally[symbol]+=1
        # The absolute, numbered representation remains available to Python.
        absolute=([0,2,4,5,7,9,11][letter]+{'#':1,'b':-1,'n':0}[symbol])%12
        assert figures.decode(name,symbol+'3',sig)[3][3]==absolute
        tally['trials']+=1
    if v=='073':
        assert not differences
        assert figures.read('G2:4-♯*2 | G2:85n3','Cm')['text']=='G2:4-n3*2 | G2:85n3'
        assert figures.read('G2:85#3','Cm')['slots'][0].degrees[3]==0
        assert figures.read('G2:853','Cm')['slots'][0].degrees[3]==10
        assert figures.read('G2:85n3','Cm')['slots'][0].degrees[3]==11
    print(v,dict(tally),len(differences))
    (D/('letters'+v+'.json')).write_text(json.dumps(dict(seal=seal['after_sha256'],source=src['source'],tally=tally,differences=differences),indent=1)+'\n')
if __name__=='__main__':test(sys.argv[1])
