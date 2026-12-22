"""Read ACoRD score attributes for training. Durations in quarters."""
from zipfile import ZipFile
import xml.etree.ElementTree as ET
from collections import Counter

def classify(nums):
    if not nums: return '_'
    s=set(nums)
    if 7 in s: return '7'
    if 6 in s: return '65' if 5 in s else '64' if 4 in s else '6'
    if 4 in s: return '42' if 2 in s else '4'
    if 2 in s: return '42'
    return '53'

def scores(path='acord.zip'):
    out={}
    z=ZipFile(path)
    for fn in sorted(z.namelist()):
        if not fn.startswith('ACoRD') or not fn.endswith('.musicxml'):continue
        num=int(fn.split('/')[-1][:3])
        root=ET.fromstring(z.read(fn))
        parts=root.findall('part')
        idx=sum(len(p.findall('measure/note/pitch')) for p in parts[:-1])
        seq=[]
        beat=0
        for bar in parts[-1].findall('measure'):
            metric=0
            pending=[]
            for node in bar:
                if node.tag=='attributes':
                    if node.find('divisions') is not None:div=int(node.findtext('divisions'))
                if node.tag=='figured-bass':
                    raw=[]
                    for f in node.findall('figure'):
                        accidental=(f.findtext('prefix') or f.findtext('suffix') or '')
                        digit=f.findtext('figure-number') or ('3' if accidental else '')
                        if digit:raw.append((int(digit),accidental))
                    if raw:pending.append((raw, int(node.findtext('duration') or '0') / div))
                if node.tag=='note':
                    dur=int(node.findtext('duration') or '0')/div
                    p=node.find('pitch')
                    if p is not None:
                        step=p.findtext('step');octv=int(p.findtext('octave'))
                        a=int(float(p.findtext('alter') or '0'))
                        pitch=12*(octv+1)+[0,2,4,5,7,9,11]['CDEFGAB'.index(step)]+a
                        name=step+{2:'##',1:'#',-1:'b',0:''}[a]+str(octv)
                        if node.find('tie[@type="stop"]') is not None:
                            assert seq[-1]['b']==pitch
                            seq[-1]['d']+=dur
                            seq[-1]['figs']+=pending
                        else:
                            seq.append(dict(id=idx,b=pitch,n=name,m=int(bar.get('number')),on=beat,d=dur,accent=int(metric==0),figs=pending))
                        idx+=1
                    beat+=dur
                    metric+=dur
                    pending=[]
        for i,e in enumerate(seq):
            e['family']=classify([x for x,_ in e['figs'][0][0]]) if e['figs'] else '_'
            e['multi']=int(len(e['figs'])>1)
            e['alter']=int(any(a for raw,_ in e['figs'] for _,a in raw))
            e['deltaIn']=e['b']-seq[i-1]['b'] if i else None
            e['deltaOut']=seq[i+1]['b']-e['b'] if i+1<len(seq) else None
        out[num]=seq
    return out
if __name__=='__main__':
    for num,seq in scores().items():
        print(num,len(seq), Counter(e['family'] for e in seq))
        print(' '.join( ('| ' if e['accent'] else '')+e['n']+':'+('-'.join(''.join(a+str(d) for d,a in raw) for raw,_ in e['figs']) or '_')+'*'+str(e['d']) for e in seq[:22]))
