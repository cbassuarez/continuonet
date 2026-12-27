"""Fold upper-staff MusicXML and DCML onsets into anonymous conditional histograms."""
from collections import Counter,defaultdict
import csv
from fractions import Fraction as Q
import gzip
from hashlib import sha256
from io import BytesIO, TextIOWrapper
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import sources as s
import dance25 as head

COUPERIN='7bdb16b42c0f9e13c4c484d1f930fe489c2021be7675a674da9ca0cae660724d'
PITCH=dict(C=0,D=2,E=4,F=5,G=7,A=9,B=11)
BINARY=({Q(0),Q(1,2)},{Q(0),Q(3,4)})
TERNARY=({Q(0),Q(1,3),Q(2,3)},{Q(0),Q(1,2),Q(2,3)})


def h(payload):
    return sha256(repr(payload).encode()).hexdigest()


def mxl(k,data):
    # One part at a time. No file extraction or external entity resolution.
    xml=s.xml_bytes(data)
    div,sig=None,None
    ties=set()
    accepted=0
    for _,m in ET.iterparse(BytesIO(xml),events=('end',)):
        if m.tag=='part':
            break
        if m.tag!='measure':
            continue
        pos=qmax=Q(0)
        prior=None
        broken=None
        boundary=False
        notes=[]
        opens=set()
        for n in m:
            if n.tag=='attributes':
                if n.findtext('divisions'):
                    div=int(n.findtext('divisions'))
                if n.find('time') is not None:
                    if pos:
                        broken='meter_change'
                    t=n.find('time')
                    num,den=t.findtext('beats'),t.findtext('beat-type')
                    sig=num+'/'+den if num and num.isdigit() and den and den.isdigit() else None
            elif n.tag=='barline':
                if n.find('repeat') is not None or n.find('ending') is not None:
                    boundary=True
            elif n.tag in ('backup','forward'):
                pos+=Q(int(n.findtext('duration')),div)*(1 if n.tag=='forward' else -1)
                qmax=max(qmax,pos)
                if pos<0:
                    broken='cursor'
                prior=None
            elif n.tag=='note' and n.find('grace') is None:
                if not n.findtext('duration'):
                    broken='duration'
                    continue
                length=Q(int(n.findtext('duration')),div)
                if n.find('chord') is None:
                    start=prior=pos
                    pos+=length
                elif prior is not None:
                    start=prior
                else:
                    broken='chord'
                    continue
                end=start+length
                qmax=max(qmax,end)
                if n.findtext('staff','1')!='1' or n.find('rest') is not None:
                    continue
                pitch=n.find('pitch')
                if pitch is None:
                    broken='unpitched'
                    continue
                midi=12*(int(pitch.findtext('octave'))+1)+PITCH[pitch.findtext('step')]+int(pitch.findtext('alter','0'))
                flags={a.get('type') for a in n.findall('tie')}
                key=(n.findtext('voice','1'),midi)
                if 'stop' in flags:
                    if key in ties and start==0:
                        ties.remove(key)
                    elif key in opens:
                        opens.remove(key)
                    else:
                        broken='tie'
                if 'start' in flags:
                    opens.add(key)
                notes.append((start,end,midi,'stop' not in flags))
        if ties:
            broken='tie'
        ties=opens
        if not sig:
            broken='meter'
        elif qmax!=4*Q(sig) or m.get('implicit')=='yes':
            broken='short_or_overfull'
        # Skip ambiguous targets without extending into the following fugue.
        if sig and qmax==4*Q(sig) and m.get('implicit')!='yes':
            accepted+=1
        if k=='4820047' and accepted>168:
            break
        yield sig,notes,broken,boundary
        m.clear()


def dcml(z,work):
    def read(kind):
        suffix='/'+work+'.'+kind+'.tsv'
        match,=[name for name in z.namelist() if name.endswith(suffix)]
        with z.open(match) as f:
            yield from csv.DictReader(TextIOWrapper(f),delimiter='\t')
    notes=defaultdict(list)
    for n in read('notes'):
        if n['staff']!='1' or n.get('gracenote'):
            continue
        at=4*Q(n['mc_onset'])
        dur=4*Q(n['duration'])
        assert n['tied'] in ('','0','1','-1')
        notes[n['mc']].append((at,at+dur,int(n['midi']),n['tied'] in ('','1')))
    for v in read('measures'):
        sig=v['timesig']
        reason=None
        if Q(v['act_dur'])!=Q(sig) or Q(v['mc_offset']) or not v['quarterbeats']:
            reason='short_or_overfull'
        yield sig,notes[v['mc']],reason,bool(v['repeats'] or ',' in v['next'])


def counts(sig,notes):
    _,pulses,unit,compound=head.meter(sig)
    unit=Q(unit)
    attacks={a for a,b,p,fresh in notes if fresh}
    releases=[b for a,b,p,fresh in notes]
    if any(not 0<=a<b<=pulses*unit for a,b,p,fresh in notes):
        raise ValueError('Unexpected written duration or bar boundary')
    state=head.previous(sig,attacks,releases)
    density=[0]*4
    density[state['density']]=1
    withdraw=[0,0]
    if state['withdraw'] is not None:
        withdraw[int(state['withdraw'])]=1
    renew=[0,0]
    dotted=[0,0]
    equal,unequal=TERNARY if compound else BINARY
    for j in range(pulses):
        group={v/unit-j for v in attacks if j*unit<=v<(j+1)*unit}
        renew[int(bool(group-{0}))]+=1
        if group==equal or group==unequal:
            dotted[int(group==unequal)]+=1
    return state,density+renew+withdraw+dotted


def fold(key,bars):
    cube=defaultdict(lambda:[0]*10)
    unique=defaultdict(lambda:[0]*10)
    meters=Counter()
    skipped=Counter()
    last=None
    seen=set()
    seq=[]
    memo=[]
    windows=set()
    for sig,notes,reason,boundary in bars:
        if reason:
            skipped[reason]+=1
            last=None
            memo=[]
            continue
        state,row=counts(sig,notes)
        meters[sig]+=1
        if boundary or last is not None and last[0]!=sig:
            last=None
            memo=[]
        prior=head.cell(last[1] if last is not None else None)
        norm=tuple(sorted((a,b,fresh) for a,b,_,fresh in notes))
        shape=h((sig,norm))
        pair=(last[2] if last else None,shape)
        index=(sig,prior)
        for table in ((cube,unique) if pair not in seen else (cube,)):
            table[index]=[x+y for x,y in zip(table[index],row)]
        seen.add(pair)
        memo.append((sig,sorted(notes)))
        seq.append(memo[-1])
        if len(memo)>=8:
            memo=memo[-8:]
            if sum(len(n) for _,n in memo)>=16:
                windows.add(fingerprint(memo))
        if boundary:
            last=None
            memo=[]
        else:
            last=(sig,state,shape)
    def pack(table):
        return [[sig,prev,*val] for (sig,prev),val in sorted(table.items())]
    return dict(meters=meters,skipped=skipped,shape=fingerprint(seq),bars=len(seq),
                unique=len(seen),windows=len(windows)),dict(all=pack(cube),unique=pack(unique)),windows


def fingerprint(seq):
    # Relative to the first written pitch, retaining relationships across barlines.
    origin=next((pitch for sig,notes in seq for a,b,pitch,f in notes),0)
    return h([(sig,[(str(a),str(b),pitch-origin,int(f)) for a,b,pitch,f in notes]) for sig,notes in seq])


def main():
    if not __debug__:
        raise SystemExit('Enable assertions')
    ledger=json.loads((s.OUT/'credits.json').read_bytes())
    credits=ledger['credits']
    bank={}
    windows={}
    def add(k,bars,mark):
        summary,cube,w=fold(k,bars)
        credits[k].update(summary,sha256=mark)
        if k not in s.ALTERNATES:
            bank[k]=cube
        windows[k]=w
        print(k,summary['meters'],summary['skipped'],flush=True)
    for k,payload in s.members(s.MXL,{r['mxl'].lstrip('./'):k for k,r in credits.items()}):
        add(k,mxl(k,payload),sha256(payload).hexdigest())
    with s.COUPERIN.open('rb') as f:
        import hashlib
        assert hashlib.file_digest(f,'sha256').hexdigest()==COUPERIN
    with ZipFile(s.COUPERIN) as z:
        for work,tag in s.DCML.items():
            credits[work]=dict(id=work,title=work,license='CC BY-NC-SA 4.0 README / CC BY-NC 4.0 CITATION',
                      url='https://doi.org/10.5281/zenodo.15027239',
                      groups=['couperin',work,tag,'upper','fr'])
            add(work,dcml(z,work),COUPERIN)
    ledger['archive_md5']=s.PINS
    ledger['aliases']=s.ALTERNATES
    ledger['overlaps']=[]
    for i,k in enumerate(sorted(credits)):
        for v in sorted(credits)[:i]:
            common=len(windows[k]&windows[v])
            exact=credits[k]['shape']==credits[v]['shape']
            if common or exact or s.ALTERNATES.get(k)==v or s.ALTERNATES.get(v)==k:
                ledger['overlaps'].append(dict(a=k,b=v,windows=common,exact=exact))
                assert k not in bank or v not in bank,(k,v,'review common runs')
    assert set(bank)==set(s.SELECTED)|set(s.DCML)
    payload=json.dumps(bank,sort_keys=True,separators=(',',':')).encode()
    data=gzip.compress(payload,mtime=0)
    ledger['compressed_sha256']=sha256(data).hexdigest()
    (HERE/'counts.gz').write_bytes(data)
    s.write(HERE/'sources.json',ledger)
    print('work groups',len(bank),'bytes',len(data),'peak MiB',s.usage())


if __name__=='__main__':
    main()
