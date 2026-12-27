"""Fold approved local parts into independent lower-bass counts. No replayable material."""
from collections import Counter,defaultdict
from fractions import Fraction as Q
from hashlib import sha256
from io import BytesIO, TextIOWrapper
from zipfile import ZipFile
from pathlib import Path
import csv,json,sys
import xml.etree.ElementTree as ET
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from survey import PRE,ROOT,OUT,sources
import collect as upper
from headings import LIC
PRIMARY=json.loads((PRE/'round025/dances/sources.json').read_bytes())['credits']
# Part and staff are one-based. Keep pedal separate. The last part of
# Terpsichore doubles the cello. Read the labeled continuo cello instead.
ROLES={'5368380':('pedal',1,3),'5377550':('keyboard',1,2),'5601664':('reduction',1,2),
       '5637839':('keyboard',2,2),'5831598':('line',5,1),'5078068':('line',8,1),
       '5374300':('line',5,1),'4820047':('pedal',1,3),'6283456':('reduction',5,2),
       '5135608':('pedal',1,3),'5912365':('reduction',1,2),
       '4555661':('reduction',2,2),'4575450':('uncertain',2,1),'5003960':('line',6,1),
       '6362617':('line',2,1),'5917090':('reduction',1,2),
       **{str(k):('keyboard',1,2) for k in (130215,130367,130380,130386,130392,130604,130627)}}
# New headings are confirmation candidates only. Determine boundaries by
# literal movement title and next meter change. Inspect any ambiguous endings.
NEW={'1023551':('handel','recorder-F','S','keyboard',3,1,74,85,'12/8'),
     '897801':('bach','bwv1035','S','reduction',1,2,213,270,'6/8'),
     '5706662':('buxtehude','buxwv137','C','conflict',1,3,74,98,'6/4')}
WORKS={k:(*PRIMARY[k]['groups'][:3],*v,0,None,None) for k,v in ROLES.items()}
WORKS.update(NEW)
DCML={name:tag for name,tag in sources.DCML.items() if tag in ('S','C','G')}


def partbars(k,part,staff):
    if staff!=1:
        for n in part.iter('note'):
            el=n.find('staff')
            if el is None:
                el=ET.SubElement(n,'staff')
                el.text='1'
            if el.text==str(staff):el.text='1'
            elif el.text=='1':el.text=str(staff)
    data=BytesIO()
    with ZipFile(data,'w')as z:
        z.writestr('part.xml',ET.tostring(part))
    yield from upper.mxl(k,data.getvalue())


def dcml(z,work):
    def read(tag):
        name,=[v for v in z.namelist()if v.endswith('/'+work+'.'+tag+'.tsv')]
        with z.open(name)as f:
            yield from csv.DictReader(TextIOWrapper(f),delimiter='\t')
    layer=defaultdict(list)
    for n in read('notes'):
        if n['staff']!='2' or n.get('gracenote'):
            continue
        a,d=4*Q(n['mc_onset']),4*Q(n['duration'])
        assert n['tied']in ('','0','1','-1')
        layer[n['mc']].append((a,a+d,int(n['midi']),n['tied']in ('','1')))
    for m in read('measures'):
        sig=m['timesig']
        reason=None
        if Q(m['act_dur'])!=Q(sig) or Q(m['mc_offset']) or not m['quarterbeats']:
            reason='short_or_overfull'
        yield sig,layer[m['mc']],reason,bool(m['repeats'] or ',' in m['next'])


def decisions(sig,notes):
    _,pulses,_,_=upper.head.meter(sig)
    unit=4*Q(sig)/pulses
    if not notes:
        return 'empty',{}
    assert all(0<=a<b<=unit*pulses for a,b,m,n in notes)
    if sum(a==0 for a,b,m,n in notes)>1:
        return 'down_chord',{}
    notes=sorted(notes)
    if any(a[1]>b[0] for a,b in zip(notes,notes[1:])):
        return 'polyphony',{}
    first,end,key,fresh=notes[0]
    if first!=0 or not fresh:
        return 'no_fresh_downbeat',{}
    # A continuation without a fresh attack extends the written principal.
    # A new attack at the old release is rearticulation, even at equal pitch.
    neighbor=None
    for a,b,m,f in notes[1:]:
        if a!=end:
            break
        if f:
            neighbor=m
            break
        if m!=key:
            return 'broken_tie',{}
        end=b
    flags=dict(held=int(end>unit),short=int(end<unit))
    if neighbor is not None:
        flags.update(repeat=int(key==neighbor),step=int(abs(key-neighbor)in (1,2)))
    return 'eligible',flags


def compact(rows):
    out={}
    seen=set()
    windows=set()
    run=[]
    for sig,notes,why,bound in rows:
        box=out.setdefault(sig,dict(bars=0,counts=Counter(),all=Counter(),unique=Counter()))
        box['bars']+=1
        if why:
            box['counts'][why]+=1
            run=[]
            continue
        reason,flags=decisions(sig,notes)
        box['counts'][reason]+=1
        ns=sorted(notes)
        base=ns[0][2]if ns else 0
        shape=tuple((a,b,m-base,f)for a,b,m,f in ns)
        if bound or not ns or run and run[-1][0]!=sig:run=[]
        if ns and not bound:
            run=(run+[(sig,ns)])[-8:]
            if len(run)==8:
                delta=run[0][1][0][2]
                window=tuple(tuple((a,b,p-delta,w)for a,b,p,w in bar)for _,bar in run)
                if len(set(window))>=3:
                    windows.add(upper.h((sig,window)))
        if not flags:
            continue
        for mode in ('all','unique'):
            if mode=='unique'and (sig,shape)in seen:
                continue
            for field,value in flags.items():
                box[mode][field+'_n']+=1
                box[mode][field]+=value
        seen.add((sig,shape))
    return out,windows


def main():
    results={}
    fingerprints={}
    survey=json.loads((OUT/'survey.json').read_bytes())['candidates']
    selected={k:(survey[k] if k in NEW else PRIMARY[k]) for k in WORKS}
    for k,r in selected.items():
        assert not r.get('conflict') and r['license'] in LIC.values()
    source={r['mxl'].lstrip('./'):k for k,r in selected.items()}
    assert len(source)==len(selected)
    for k,raw in sources.members(sources.MXL,source):
        cr=selected[k]
        assert sha256(raw).hexdigest()==cr['sha256']
        xml=ET.fromstring(sources.xml_bytes(raw))
        composer,work,title,role,idx,j,a,b,meter=WORKS[k]
        part=xml.findall('part')[idx-1]
        total=max([int(n.text) for n in part.findall('measure/attributes/staves')]+[1])
        assert j<=total
        if k in NEW:
            markers=[(i,n.text) for i,m in enumerate(xml.find('part').findall('measure'))
                     for n in m.findall('direction/direction-type/words') if n.text and a<=i<b+1]
            boundaries=[(i,n.text) for i,m in enumerate(xml.find('part').findall('measure'))
                        for n in m.findall('barline/bar-style') if n.text and a<=i<b]
            print(k,'directions',markers[:26],'barlines',boundaries[:18],flush=True)
            if k=='1023551':
                assert (a,'III Siciliana ') in markers and (b,'IV Allegro ') in markers
            if k=='897801':
                assert (a,'Sicilliano')in markers and (b,'Allegro assai')in markers
        bars=list(partbars(k,part,j))
        if meter:
            assert b<=len(bars) and all(r[0]==meter for r in bars[a:b])
        summary,fingerprints[k]=compact(bars[a:b])
        name=xml.findall('part-list/score-part')[idx-1].findtext('part-name')
        results[k]=dict(composer=composer,work=work,title=title,role=role,part=idx,staff=j,
                         source=name,group='additional'if k in NEW else 'prior',meters=summary)
        if k in NEW:
            results[k].update(bounds=[a,b],credit={v:cr[v]for v in ('url','license','title','sha256')})
    assert sha256(sources.COUPERIN.read_bytes()).hexdigest()==upper.COUPERIN
    with ZipFile(sources.COUPERIN)as z:
        assert b'CC BY-NC-SA 4.0'in z.read(z.namelist()[0]+'README.md')
        for work,title in DCML.items():
            summary,fingerprints[work]=compact(dcml(z,work))
            results[work]=dict(composer='couperin',work=work,title=title,role='line',
                               staff=2,group='external',meters=summary)
    overlaps=[[k,h,len(u&v)]for k,u in fingerprints.items()for h,v in fingerprints.items()if k<h and u&v]
    sources.write(OUT/'counts.json',dict(works=results,shared=overlaps,
                  windows={k:len(v)for k,v in fingerprints.items()}))
    print('Processed',len(results),'works, shared signatures',overlaps,flush=True)


if __name__=='__main__':
    main()
