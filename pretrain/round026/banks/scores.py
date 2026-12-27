"""Read an upper keyboard layer from pinned local DCML and PDMX editions, one movement at a time."""
from collections import defaultdict,deque
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile
import csv,json,re,sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
LOCAL=ROOT/'local'
OUT=LOCAL/'round026/banks'
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/'pretrain/specials'))
from left.extract import segments,dcml_split,table
from pretrain.round025.dances import sources as pdmx

PPQ=2882880
S01=ROOT/'pretrain/specials/left/sources.json'
R24=LOCAL/'round024/bank/index.json'
V20=LOCAL/'work/signs20/summary.json'
BAR=ROOT/'player/BAR-SPLITS.json'
ANS=ROOT/'player/ANSWER-CREDITS.json'
REENTRY=ROOT/'player/REENTRY-CREDITS.json'
PINS={BAR:'3acd69242919331a3f7cedbf8ea324747d974fe396173ee75b869af0e9e5c97b',
      ANS:'4539034a067493368597bd96a70b6a8b611a2daf89959eaa1541ed686d552c4c',
      REENTRY:'b871f0796f0cfdb2c2ee563117f07f559c5f9a7aba6bc598800dfcdf5dd70dc9',
      S01:'b7908b4aba4bb0766aa83f5fd7b952aa1427d9aeeac520b2531297bcebdaa194',
      R24:'209c62d42314c3bc259283e65cb4991922ba875ea547ae94c28f38679ff5889f',
      V20:'7a78534c0e1df2b317e027a13fe49062f3211867e31b8cc6da81d17a93263a45'}


def load(path):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==PINS[path]
    return json.loads(raw)


@lru_cache(8192)
def tick(number):
    t=Fraction(number)*4*PPQ
    if t.denominator!=1:
        raise ValueError('off_grid')
    return int(t)


def meter(num,den):
    if num<=0 or den<=0:
        raise ValueError('time')
    return tick(Fraction(num,den)),tick(Fraction(3 if num>=6 and num%3==0 else 1,den))


@dataclass(slots=True)
class Key:
    part:int
    v:int
    t:int
    end:int
    m:int
    beat:int
    bar:int
    pulse:int
    marks:tuple=()
    before:tuple=()
    after:tuple=()
    reject:str=''


def dcmlsets():
    items=load(S01)['dcml']
    del items['couperin_concerts']
    for name,rev,digest,doi in (
        ('sweelinck_keyboard','0c2a4f5b613e44b6ab06e876d1f0d9afb9f1d445',
         '75302e4e67b1dc6060dacb7af38a81a50d7ffa5ed21665640e23340356e81c63','14997111'),
        ('handel_keyboard','d3b42765e0d2457b6abb1bdb3e8dd622db61b084',
         '5b2eabe05c1ef0a5f0299c8e296ada41c0b3eb3ee05e08013d3a241dbbec0bc2','14996996')):
        items[name]=dict(file=name+'.zip',revision=rev,sha256=digest,doi='10.5281/zenodo.'+doi,
                         url='https://github.com/DCMLab/'+name+'/tree/'+rev)
    return items


def dcml(inventory):
    for family,info in dcmlsets().items():
        file=next(LOCAL/d/info['file'] for d in ('specials/left','pretrain/round-009/sources','work/v20/corpus20')
                  if (LOCAL/d/info['file']).is_file())
        assert sha256(file.read_bytes()).hexdigest()==info['sha256']
        with ZipFile(file) as z:
            root=z.namelist()[0]
            assert z.comment.decode()==info['revision']
            readme=z.read(root+'README.md')
            assert b'CC BY-NC-SA 4.0' in readme
            citation=z.read(root+'CITATION.cff').decode()
            inventory[family]={**info,'location':str(file.relative_to(ROOT)),'readme':'CC BY-NC-SA 4.0',
                'citation':[ln for ln in citation.splitlines() if 'license:' in ln]}
            for path in sorted(x for x in z.namelist() if x.endswith('.chords.tsv')):
                work=Path(path).name.removesuffix('.chords.tsv')
                if family=='handel_keyboard':
                    group,fold='HWV430d','test'
                elif family=='sweelinck_keyboard':
                    group,fold='SwWV258','test'
                else:
                    group,fold=dcml_split(family,work)
                    if family=='scarlatti_sonatas' and fold=='exclude':
                        fold='late'
                item=dict(source=family,group=group,split=fold,file=work,
                          exposure='V20' if family=='couperin_clavecin' else 'keyboard_archive')
                yield item,lambda:read_dcml(z,root,work)


def read_dcml(z,root,work):
    name=root+'reviewed/'+work+'_reviewed.mscx'
    if name not in z.namelist():
        name=root+'MS3/'+work+'.mscx'
    staff=ET.fromstring(z.read(name)).find('./Score/Staff[@id="1"]')
    if staff.find('.//Spanner[@type="Trill"]') is not None:
        raise ValueError('trill_span')
    by=defaultdict(deque)
    for mc,measure in enumerate(staff.findall('Measure'),1):
        for voice,layer in enumerate(measure.findall('voice'),1):
            by[mc,voice].extend(layer.findall('Chord'))
    notes,chords,bars=[table(z,root+tag+'/'+work+'.'+tag+'.tsv') for tag in ('notes','chords','measures')]
    if {n['staff'] for n in notes}!={'1','2'}:
        raise ValueError('staves')
    parts=dict(segments(bars))
    start={}
    pos=0
    for b in bars:
        start[int(b['mc'])]=pos
        pos+=tick(b['act_dur'])
    inputs=defaultdict(list)
    for n in notes:
        if n['staff']=='1':
            inputs[n['chord_id']].append(n)
    out=[]
    graces=defaultdict(list)
    for c in chords:
        if c['staff']!='1' or c['event']!='Chord':
            continue
        mc,v=int(c['mc']),int(c['voice'])
        t=start[mc]+tick(c['mc_onset'])
        ns=inputs.pop(c['chord_id'])
        x=by[mc,v].popleft()
        pitches=sorted(int(n['midi']) for n in ns)
        marks=tuple(m.text for m in x.findall('Articulation/subtype'))
        grace=next((e.tag for e in x if e.tag.startswith('grace') or e.tag in ('acciaccatura','appoggiatura')),'')
        assert pitches and pitches==sorted(int(p.text) for p in x.findall('Note/pitch'))
        assert (marks[-1] if marks else '')==c.get('articulation','') and grace==c.get('gracenote','')
        assert all(int(n['voice'])==v and n['duration']==c['duration'] and n['mc']==c['mc']
                   and n['mc_onset']==c['mc_onset'] for n in ns)
        assert abs(t/PPQ-float(Fraction(c['quarterbeats_all_endings'])))<.001
        ambiguous=(x.findtext('staffMove','0')!='0' or x.findtext('small','0')=='1'
                   or x.find('Arpeggio') is not None or x.find(".//visible[.='0']") is not None)
        owner=(parts[mc],v,t)
        if grace:
            assert not tick(c['duration'])
            graces[owner].append((grace.endswith('after'),pitches[0],len(pitches)>1 or ambiguous))
            continue
        gs=graces.pop(owner,())
        reject=('chord' if len(ns)!=1 else 'tie' if ns[0]['tied'] else
                'unclear' if ambiguous or any(g[2] for g in gs) else '')
        bar,pulse=meter(*map(int,c['timesig'].split('/')))
        out.append(Key(parts[mc],v,t,t+tick(c['duration']),pitches[-1],tick(c['mn_onset']),bar,pulse,
            tuple(a for a in marks if a.startswith('ornament')),tuple(k for a,k,_ in gs if not a),
            tuple(k for a,k,_ in gs if a),reject))
    assert not any(by.values()) and not inputs
    if graces:
        raise ValueError('grace_owner')
    return out


def previous():
    first=load(S01)['pdmx']
    out={}
    # Preserve whole catalogue groups even where the original study used an edition ID.
    for k,row in first.items():
        if k=='1188146':
            continue
        m=re.search(r'\bbwv[. ]*(\d+)',row['title'].lower())
        if k.startswith('557679'):
            group='BWV825'
        elif k.startswith('558') or k=='5592036':
            group='BWV827'
        elif k=='6407904':
            group='BWV791'
        else:
            group='BWV'+m[1] if m else 'id-'+k
        out[k]=(group,'train','S01',row['sha256'])
    for row in load(R24):
        if 'reject' in row or not row['file'].startswith('pdmx/'):
            continue
        out[row['file'].split('/')[1]]=(row['group'],row['split'],'R024',row['sha256'])
    return out


def additional(row):
    if row['tracks'] not in ('0','1','2','4','6','7','19','20'):
        return
    title=row['title'].lower()
    if re.search(r'arrang|arrt|adapt|medley|remix|fantasy on|simplif|transcri|after |inspired|piano solo|arr\.',title):
        return
    m=re.search(r'\b(bwv|hwv)\s*\.?\s*(\d+)\b',title)
    if m is None:
        return
    k=int(m[2])
    if (m[1]=='bwv' and 525<=k<=805 and k not in (582,769)) or (m[1]=='hwv' and k in (428,434,437,494)):
        return m[1].upper()+str(k)


def mxls(counts):
    previous_files=previous()
    staged=set(v[0] for v in previous_files.values())
    matches={}
    metadata={}
    seen=set()
    csv.field_size_limit(2**24)
    path=pdmx.SRC/'PDMX.csv'
    pdmx.verify(path)
    with path.open() as f:
        for row in csv.DictReader(f):
            counts['catalog']+=1
            if row['license'] not in ('publicdomain','cc-zero') or row['license_conflict']!='False':
                continue
            counts['rights']+=1
            if row['mxl']=='NA' or row['metadata']=='NA':
                continue
            k=Path(row['metadata']).stem
            if k in previous_files:
                group,split,exposure,digest=previous_files[k]
                seen.add(k)
            else:
                group=additional(row)
                if not group or group in staged:
                    continue
                split,exposure,digest='train','added',None
            member=row['mxl'].lstrip('./')
            assert member not in matches
            metadata[row['metadata'].lstrip('./')]=member
            source='pdmx' if split=='train' else ('rameau' if group.startswith('Rameau') else 'buxtehude')
            matches[member]=dict(file=k,group=group,split=split,source=source,exposure=exposure,
                title=row['title'],composer=row['composer_name'],member=member,
                license=row['license'],license_url=row['license_url'],sha256=digest)
    assert set(previous_files)==seen, set(previous_files)-seen
    counts['selected']=len(matches)
    print('Metadata',counts,flush=True)
    for name,raw in pdmx.members(pdmx.SRC/'metadata.tar.gz',metadata):
        info=json.loads(raw)['data']['score']
        row=matches[name]
        assert info['license']==row['license']
        assert info['url'].split('/')[-1]==row['file']
        row['url']=info['url']
    for row,raw in pdmx.members(pdmx.MXL,matches):
        digest=sha256(raw).hexdigest()
        assert row['sha256'] in (None,digest)
        row['sha256']=digest
        yield row,lambda:read_xml(pdmx.xml_bytes(raw))


def read_xml(data):
    root=ET.fromstring(data)
    part,=root.findall('part')
    if part.findtext('measure/attributes/staves')!='2':
        raise ValueError('not_two_staves')
    if part.find('.//wavy-line') is not None:
        raise ValueError('trill_span')
    if part.find('.//transpose') is not None:
        raise ValueError('transpose')
    base=segment=0
    bar=pulse=division=None
    out=[]
    for mc,b in enumerate(part.findall('measure'),1):
        if any(e.get('location')=='left' for e in b.findall('barline')):
            segment+=1
        prior=None
        pos=end=0
        graces=defaultdict(list)
        notes=[]
        for n in b:
            if n.tag=='attributes':
                if n.find('time') is not None:
                    bar,pulse=meter(int(n.findtext('time/beats')),int(n.findtext('time/beat-type')))
                    segment+=1
                if n.find('divisions') is not None:
                    division=int(n.findtext('divisions'))
                continue
            if n.tag not in ('note','backup','forward'):
                continue
            if not bar or not division:
                raise ValueError('missing_meter')
            grace=n.find('grace')
            d=0 if grace is not None else tick(Fraction(int(n.findtext('duration')),4*division))
            if n.tag!='note':
                pos+=d if n.tag=='forward' else -d
                if pos<0:
                    raise ValueError('backup')
                prior=None
                end=max(pos,end)
                continue
            chord=n.find('chord') is not None
            if chord and prior is None:
                raise ValueError('chord')
            if not chord:
                prior=pos
                pos+=d
            end=max(end,prior+d)
            if n.findtext('staff')!='1' or n.find('rest') is not None:
                continue
            v=int(n.findtext('voice','1'))
            m=12*(1+int(n.findtext('pitch/octave')))+'C D EF G A B'.index(n.findtext('pitch/step'))
            m+=int(n.findtext('pitch/alter','0'))
            owner=(v,prior)
            invisible=n.get('print-object')=='no' or n.find('cue') is not None
            if grace is not None:
                graces[owner].append((m,invisible or chord or grace.get('steal-time-previous') is not None))
                continue
            if chord:
                if not notes or notes[-1].t!=base+prior or notes[-1].v!=v:
                    raise ValueError('staff_change')
                notes[-1].reject='chord'
                notes[-1].m=max(notes[-1].m,m)
                continue
            tied=n.find('tie') is not None or n.find('notations/tied') is not None
            gs=graces.pop(owner,())
            marks=tuple(e.tag for e in n.findall('notations/ornaments/*') if e.tag!='accidental-mark')
            reject=('tie' if tied else 'unclear' if invisible or n.find('notations/arpeggiate') is not None
                    or any(ambiguous for _,ambiguous in gs) else '')
            notes.append(Key(segment,v,base+prior,base+prior+d,m,prior,bar,pulse,marks,
                             tuple(k for k,_ in gs),(),reject))
        if end<=0:
            raise ValueError('empty_measure')
        if end!=bar or graces:
            for n in notes:
                n.reject='partial_or_grace'
            segment+=1
        out.extend(notes)
        if any(e.get('location')!='left' for e in b.findall('barline')):
            segment+=1
        base+=end
    return out


def overlap(files):
    """Audit existing project splits by edition ID before any model sees labels."""
    bar,answers,prior=load(BAR)['split'],load(ANS)['files'],load(REENTRY)
    ids={k.split('/')[-1] for k in prior['editions']}
    for row in files:
        k=row['file']
        file=row['source']+'/notes/'+k+'.notes.tsv'
        exposures=row['past']={}
        if row.get('member'):
            file='MXL/'+k
            if k in bar:
                exposures['bar']=bar[k]
            if k in ids:
                exposures['reentry_edition']='listed'
            existing=LOCAL/'specials/left'/(k+'.mxl')
            if existing.exists() and sha256(existing.read_bytes()).hexdigest()==row['sha256']:
                exposures['S01_archive']='local_copy'
        if file in prior['movement']['files']:
            exposures['movement']=prior['movement']['files'][file]['split']
        if file in answers:
            exposures['answers']=answers[file]['split']
        if row['split']=='train' and any(x in ('test','dev','fresh') for x in exposures.values()):
            row['reject']='prior_hold'
