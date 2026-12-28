"""Inventory possible cadence unisons in the cached 230 native readings.

Run .venv/bin/python -IB dev/practice/unisson_inventory.py. No rendering or fitting.
All indices are zero-based, including expanded form events and visits.
"""
from collections import Counter
from contextlib import chdir
import gzip
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LOCAL = ROOT/'local/instrument_practice'
CACHE = LOCAL/'inside/catalog'
OUT = LOCAL/'unisson/inventory'
STUDY = ROOT/'pretrain/instrument_practice'
PIN = '4f134d4cd3f6'
PLAYER = ROOT/'local/round120'/('player-'+PIN)
sys.path[:0] = [str(HERE), str(STUDY), str(PLAYER)]
for var in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS'):
    os.environ[var]='1'
import figures
import hands
import recordings
from inside_catalog import groups, score
from r024.ledger24 import fingerprint
from viol_bank import source, read, target, KEYS, SRC

OPEN = hands.TUNINGS['viol']
LAYERS = ('p','mf','f')
# Source notes in SOURCES.md and presets.js distinguish edited strains from models.
FRENCH_A = {'Bourrée','Marche','Canarie','Menuet','Gaillarde','Passepied','Rigaudon'}
ORIGINAL = {'Loure','Rondeau','Courante','Pavane'}


def bank(manifest):
    # Read and checksum the local archive only. Preserve the weaker evidence
    # for fret zero inferred from a string label and its measured pitch.
    raw = set(source(False))
    excluded = 'VdG/BVdG-ordopen-F#2-mf.wav'
    clipped = int(sum(abs(read(excluded)) > .999))
    assert clipped==245
    files = {}
    digest = recordings.mount(files)['viol']
    assert digest == manifest['files']['recorded/viol/manifest.json']
    assert sha256((HERE/'strings.js').read_bytes()).hexdigest()==manifest['files']['control-strings.js']
    notes = json.loads(files['recorded/viol/manifest.json'])['notes']
    labels = {}
    for c,m in enumerate(OPEN,1):
        for row in notes[str(m)]:
            if row.get('technique')=='tasto' or 'course' not in row:
                continue
            name = row['source']
            assert name in raw and name!=excluded
            # Check the measured fundamental against *all* mapped pitches
            # before inferring a string from the open instruction.
            offset=lambda key:1200*math.log2(row['hz']/target(key))
            assert m==min(KEYS,key=lambda key:abs(offset(key)))
            style = Path(name).stem.split('-')[1].lower()
            if style=='ordopen':
                course = c
                evidence = 'explicit open'
            else:
                course = {'ordsuld':6,'ordsulg':5,'ordsulc':4,'ordsule':3,'ordsula':2}[style]
                evidence = 'named course, inferred fret zero' if course==c else 'named stopped course'
            assert course==row['course']==row['recordedCourse']
            assert row['fret']==m-OPEN[course-1]
            labels[row['file']] = dict(source=name,evidence=evidence,sha256=row['sha256'],
                                       wav=sha256((SRC/name).read_bytes()).hexdigest(),
                                       dynamic=row['sourceDynamic'],hz=row['hz'],mappedCents=offset(m))
    js = """
import {sample,sounding} from './dev/practice/strings.js';
import {readFileSync} from 'node:fs';
const {notes,open}=JSON.parse(readFileSync(0,'utf8'));
const sets={};
for (const [i,m] of open.entries()) {
  if(i===open.length-1)continue;
  const course=i+1, target=sounding('viol',m,course);
  const cents=1200*Math.log2(sounding('viol',m,course+1)/target);
  const layers=[0,1,2].map(layer=>[course,course+1].map(c=>{
    const r=sample(notes[m],{layer,course:c,open:c===course});
    return {file:r.file,actualCourse:r.course??null,course:c,layer:r.layer,sha:r.sha256};
  }));
  sets[m]={target,cents,layers};
}
process.stdout.write(JSON.stringify(sets));
"""
    chosen = json.loads(subprocess.check_output(
        ['node','--input-type=module','--eval',js],cwd=ROOT,text=True,
        input=json.dumps(dict(notes=notes,open=OPEN))))
    table = {}
    for c,m in enumerate(OPEN,1):
        octave = hands.shapes('viol',m,(m+12,))
        doubles = hands.shapes('viol',m,(m,))
        row = dict(key=m,openCourse=c,octave=octave,unison=doubles,verified=[],matched=[],
                   openLabel=False,tastoCourses=sorted(set(
                       n['course'] for n in notes[str(m)] if n.get('technique')=='tasto')))
        if doubles:
            exact = ((c+1,m-OPEN[c]),(c,0))
            assert doubles==(exact,) and hands.reachable('viol',exact)
            selected = chosen[str(m)]
            assert abs(selected['cents'])<1.e-5
            row.update(selected)
            for layer,pair in zip(LAYERS,selected['layers'],strict=True):
                if any(x['actualCourse']!=x['course'] for x in pair):
                    continue
                first, second = [labels[x['file']] for x in pair]
                assert first['wav']!=second['wav'] and first['sha256']!=second['sha256']
                assert second['evidence']=='named stopped course'
                row['verified'].append(layer)
                row['openLabel'] = first['evidence']=='explicit open'
                if all(x['layer']==layer for x in pair):
                    row['matched'].append(layer)
        table[m] = row
    return dict(positions=table,labels=labels,bank=digest,checkedSourceCount=len(raw),
                excludedOpen=dict(source=excluded,samplesOverThreshold=clipped))


def octave_controls():
    # The two archived masks are both C3, which cannot play its octave here.
    # Challenge the existing chooser on a second pitch with a reachable octave.
    controls=[]
    with chdir(PLAYER):
        import string_player
        for bass,expected in [('C3',[48]),('G2',[43,55])]:
            s=figures.read(bass+'*4','C',4)['slots'][0]
            grip=string_player.choose('viol',s,(),1.,s.pcs,'unison',True,s.b)
            sounding=hands.pitches('viol',grip)
            assert sounding==expected
            controls.append(dict(bass=bass,mask='unison',shape=grip,pitches=sounding))
    return controls


def attribution(name,section,finish,school):
    if school!='couperin':
        return 'other'
    if name.startswith('Lully,'):
        return 'Lully reduction, appended close' if finish else 'Lully reduction'
    if name in FRENCH_A:
        return 'French model, edited A' if section=='A' else 'original B'
    if name in ORIGINAL:
        return 'original exercise'
    return 'French player setting'


def inventory(item,positions):
    spec = item['spec']
    w = item['result']
    assert not 841000<=spec['seed']<=849999
    assert w['sha256']==fingerprint([w['notes'],w['bass'],w['length']])
    assert item['source']['sha256']==w['trace']['proposalSHA256']
    assert item['source']['bass']==w['bass']
    sections = w['trace'].get('sections',[])
    assert all(not 841000<=s['seed']<=849999 for s in sections)
    assert [s['label'] for s in sections]==spec.get('form',{}).get('order',[])
    meter,parts,body=score(spec)
    tonic=figures.keyinfo(spec['key'])[1]
    # keyinfo gives the tonic pitch class, including the minor tonic.
    events = {}
    for grip,notes in zip(w['trace']['grips'],groups(w),strict=True):
        events.setdefault(grip['event'],[]).append((grip,notes))
    assert len(parts)==len(w['bass'])
    for i,slots in enumerate(parts):
        if i not in events:
            assert i in spec.get('silent',[])
            continue
        g,notes=events[i][-1]
        ix,slot=slots[-1]
        sec=next((s for s in sections if s['first']<=i<s['stop']),{})
        final=i+1==len(parts)
        strain=i+1==sec.get('stop')
        end=final or strain
        mode=next((h for n,lo,hi,h in spec.get('hands',[]) if i==n and lo<=slot.part/len(slots)<hi),None)
        m=g['pitches'][0]
        assert g['written']==slot.b and m%12==slot.b%12
        home=m%12==tonic
        pos=positions.get(m)
        previous=parts[i-1][-1][1] if i else None
        preceding=events[i-1][-1] if i-1 in events else None
        step=(previous.b-slot.b)%12 if previous else None
        approach={7:'fifth above',0:'same class',11:'leading step',5:'fourth above'}.get(step,'other')
        third=previous and previous.degrees.get(3)
        leading=bool(previous and third==(m-1)%12)
        # Restrict the check to the last subdivision of the previous bass,
        # especially for a 4-3. This is the keyboard proposal, never a viol note.
        sounded=bool(preceding and any(k%12==(m-1)%12 and
                            min(y,preceding[0]['until'])-max(x,preceding[0]['at'])>=.030-1.e-9
                            for k,x,y,_ in item['source']['notes']))
        dominant=step==7 and leading
        same=m==slot.b
        single=len(g['shape'])==1
        free=bool(single and not g['division'] and not g.get('echo') and not g.get('overFingerboard')
                  and not g['slur'] and slot.text in ('_', '53') and len(slots)==1
                  and not mode and ix not in spec.get('light',[]) and spec.get('florid',0)>0)
        pair=bool(pos and pos['verified'])
        openStop=bool(pos and g['shape'][0]==[pos['openCourse'],0])
        dynamics=[LAYERS[s['dynamic']] for s in g['strokes']]
        layers=bool(pair and all(v in pos['matched'] for v in dynamics))
        # Save all boundaries and all open-pitch controls, including ineligible cases.
        if not (end or pos or mode or i+1==body):
            continue
        last=preceding and max((n for n in preceding[1] if (n[3]>>1)&7==preceding[0]['shape'][0][0]),
                               key=lambda n:n[2])
        actual=bool(last and (last[0]-m)%12==7)
        candidate=bool(end and home and dominant and actual and sounded and same and openStop and pair and free)
        yield dict(mode=item['mode'],name=item['name'],group=item['group'],seed=spec['seed'],
                   amount=spec['florid'],event=i,meter=meter,key=spec['key'],school=spec['school'],
                   french=spec['school']=='couperin',provenance=attribution(item['name'],sec.get('label'),i>=body,spec['school']),
                   strain=sec.get('label'),visit=sec.get('previous'),returned=bool(sec.get('previous')),
                   boundary=end,final=final,strainEnd=strain,appended=i>=body,bodyEnd=i+1==body,
                   previous=previous and previous.bass,previousFigure=previous and previous.text,
                   previousPitches=preceding and preceding[0]['pitches'],lastContact=last and last[0],
                   written=slot.bass,figure=slot.text,pitch=m,position=g['shape'],openPitch=bool(pos),
                   approach=approach,dominant=dominant,lastBassDominant=actual,leadingToneOffered=sounded,home=home,
                   homeApproach=bool(home and dominant),sameRegister=same,layers=dynamics,
                   quarters=slot.d,spanSeconds=g['until']-g['at'],mask=mode,light=ix in spec.get('light',[]),
                   echo=bool(g.get('echo')),division=g['division'] and g['division']['kind'],
                   openStop=openStop,single=single,free=free,recordedPair=pair,matchedLayer=layers,
                   explicitOpen=bool(pair and pos['openLabel']),candidate=candidate)


def summary(rows):
    stats=Counter()
    for r in rows:
        for test in ('boundary','final','strainEnd','appended','returned','openPitch','openStop',
                     'recordedPair','homeApproach','candidate'):
            stats[test]+=int(r[test])
        stats.update(homePair=int(r['homeApproach'] and r['recordedPair']),
                     supportedPair=int(r['homeApproach'] and r['recordedPair'] and
                                       r['lastBassDominant'] and r['leadingToneOffered']),
                     playedPair=int(r['recordedPair'] and r['openStop'] and r['sameRegister']),
                     exactPair=int(r['recordedPair'] and r['explicitOpen']),
                     exactLayerCandidate=int(r['candidate'] and r['matchedLayer']),
                     frenchCandidate=int(r['candidate'] and r['french']))
    return stats


def main():
    manifest=json.loads((CACHE/'trial.json').read_text())
    assert manifest['session'].startswith('9af505def9f2') and manifest['checkpoint'].startswith(PIN)
    recordingsInfo=bank(manifest)
    rows=[]; populations=Counter()
    with gzip.open(CACHE/'trial.jsonl.gz','rt') as stream:
        for record in map(json.loads,stream):
            populations[record['mode']]+=1
            rows.extend(inventory(record,recordingsInfo['positions']))
    assert populations==dict(catalog=39,forms=17,mask=12,exercise=160,repeat=2)
    summaryRows={}
    for mode in populations:
        members=[r for r in rows if r['mode']==mode and r['boundary']]
        for label,predicate in [('all',lambda r:True),('full',lambda r:r['final']),
                                ('strain',lambda r:r['strainEnd']),('internal',lambda r:not r['final']),
                                ('later',lambda r:r['returned']),('earlier',lambda r:r['visit']==0),
                                ('french',lambda r:r['french']),
                                ('frenchFull',lambda r:r['french'] and r['final']),
                                ('frenchStrain',lambda r:r['french'] and r['strainEnd'])]:
            summaryRows[f'{mode}/{label}']=summary([r for r in members if predicate(r)])
    data=dict(session=manifest['session'],flags=manifest['flags'],populations=populations,
              checkpoint=manifest['checkpoint'],octaveControls=octave_controls(),
              boundaryCount=sum(r['boundary'] for r in rows),
              cache=sha256((CACHE/'trial.jsonl.gz').read_bytes()).hexdigest(),
              summary=summaryRows,candidates=[r for r in rows if r['candidate']],**recordingsInfo)
    OUT.mkdir(parents=True,exist_ok=True)
    for name,doc in [('report',data),('events',rows)]:
        (OUT/f'{name}.json').write_text(json.dumps(doc,indent=1,ensure_ascii=False)+'\n')
    for name,count in summaryRows.items():
        if name.split('/')[0] in ('catalog','forms'):print(name,dict(count))
    for r in data['candidates']:
        print(r['name'],r['seed'],r['event'],r['strain'],r['visit'],r['pitch'],r['layers'],r['matchedLayer'])


if __name__=='__main__':
    main()
