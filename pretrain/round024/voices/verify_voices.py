"""One process, one CPU thread. The archive and the extracted model remain read-only."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import gc
import json
import os
import sys

from voices24 import audit, annotate, NAMES

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PLAYER = ROOT/'local/round023/player-50e43788b5e3'
PANEL = ROOT/'local/round023/validation/50e43788b5e3-full-modes.json'
PIN = '716a9f3652bb97977a10d01b4540038c418a8b127e1dbacf40d9d0ac4cb247ac'


def digest(path):
    h=sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(65536),b''):
            h.update(chunk)
    return h.hexdigest()


def cases():
    recorded=json.loads(PANEL.read_text())['rows']
    controls = {('arrival','V'):'major',('arrival','v'):'minor',
                ('matrix','continuo/harpsichord/1'):'suspensions'}
    for row in recorded:
        key=(row['panel'],row['label'])
        if key in controls:
            yield 'development',controls[key],row['config'],row['out']['sha256']
    cfg=dict(seed=71102,bpm=76,timing='micro',closing='key')
    yield 'development','short312',dict(cfg,text='E3:53*2 F#3:#3*2 G3:6*2 | F#3:#3*3',key='Bm',meter=3),None
    yield 'development','repeat',dict(cfg,text='C3*2 F2:6*2 | Ab2:763*2 G2:85n3*2',key='Cm',meter=4,passes=2),None
    for row in recorded:
        if row['panel']=='modes' and row['label'] in ('shift','thin','breath','up','down','rasgueado'):
            yield 'stress',row['label'],row['config'],row['out']['sha256']
    presets=json.loads((PLAYER/'exercises.json').read_text())
    for uid in ('51c','312'):
        yield 'reserved-preset',uid,presets[uid],None
    yield 'fresh','organ',dict(text='D3:53*2 A2:5#3*2 | Bb2:6*2 G2:53*2 | A2:4-#*4',key='Dm',
                                meter=4,passes=2,finish='D3:53*4',bpm=82,seed=240410,instrument='organ'),None
    yield 'fresh','couperin',dict(text='F2*3 | A2:6*2 D3 | Bb2:53*3 | C3:4-3*3 | F2*3',key='F',
                                   meter=3,school='couperin',bpm=91,seed=240411,instrument='harpsichord'),None
    yield 'supplement','double',dict(text='F2*4 | Bb2:6*4 | C3:53*4 | F2:97-86*4',key='F',
                                    meter=4,bpm=77,seed=240416,instrument='organ'),None


def inspect(p,midi,name):
    import keyaudit
    notes,tempo,ppq=keyaudit.decode(midi)
    assert ppq==960
    keys=p['actions']
    slots=p['structure']
    independent=[(round(n['on']*ppq),round(n['end']*ppq),n['m'],
                  0 if n['bass'] else 1 if n['hand']=='L' else 2) for n in keys]
    assert sorted(independent)==notes
    report=audit(p)
    rows=report.pop('rows')
    serial=json.loads(json.dumps({k:p[k] for k in ('actions','structure','counterpoint','voicelines','fingering')},
                                  default=lambda x:x.item()))
    assert annotate(serial)==rows
    ablated=annotate(dict(p,voicelines=[]))
    assert [r['voice'] for r in annotate(dict(p,actions=keys[::-1]))][::-1]==[r['voice'] for r in rows]
    totals=Counter()
    role_counts=Counter()
    for j,(key,row,blind) in enumerate(zip(keys,rows,ablated,strict=True)):
        t,u,m,track=independent[j]
        assert row['holds']==[i for i,s in enumerate(slots) if t<round(s['t']*ppq)<u]
        assert bool(row['voice'])==(row['status']=='assigned')
        if key['bass']:
            assert row['voice']=='bass'
        if row['voice']=='bass':
            assert track==0
        totals['actions']+=1
        totals['holds']+=len(row['holds'])
        totals['changed_without_log']+=row['voices']!=blind['voices']
        totals['unknown_without_log']+=blind['status']=='unknown'
        totals['ambiguous_without_log']+=blind['status']=='ambiguous'
        totals['heard_only']+=set(row['evidence'])-{'finger'}=={'heard'}
        role_counts.update(row['roles'])
        if track==2:
            grip=slots[key['i']]['voicing']
            nearest=NAMES[min(range(len(grip)),key=lambda r:abs(m-grip[r]))]
            totals['right']+=1
            totals['nearest_conflict']+=row['status']=='assigned' and row['voice']!=nearest
            totals['nearest_forced']+=row['status']!='assigned'
        for link in row['links']:
            a,b=link['slot'],link['next_slot']
            r=NAMES.index(link['voice'])
            dest=link['to']
            x,z,n,h=independent[dest]
            assert track==h==2 and link['delta']==n-m
            assert m==slots[a]['voicing'][r] and n==slots[b]['voicing'][r]
            assert t<x and t<round(slots[b]['t']*ppq)<=x
            if link['kind']=='resolution':
                assert u==x==round(slots[b]['t']*ppq) and m-n in (1,2)
                assert 'resolution' in rows[dest]['roles']
                assert [a,b,m%12,n%12,r] in [list(v) for v in p['counterpoint']['required_motion']]
                if 'preparation' in row['roles']:
                    assert t<round(slots[a]['t']*ppq)<u
                totals['resolved']+=1
    totals['required']=len(p['counterpoint']['required_motion'])
    assert totals['resolved']+len(report['unresolved'])==totals['required']
    if name in ('major','minor'):
        steps={(keys[i]['m'],keys[l['to']]['m'],l['voice'])
               for i,r in enumerate(rows) for l in r['links'] if l['slot']==2}
        assert steps=={(72,71 if name=='major' else 70,'v0'),(77,74,'v1')}
        held=[j for j,r in enumerate(rows) if 3 in r['holds'] and keys[j]['m']==79]
        assert len(held)==1 and rows[held[0]]['voice']=='v2'
        assert [keys[i]['m'] for i,r in enumerate(rows) if keys[i]['i']==2
                and r['voice']=='v1' and r['role']=='ornament']==[77,75,77,75,77]
        assert p['key']=='Cm'
    if name=='51c':
        assert role_counts['preparation']==role_counts['resolution']==14
    if name=='double':
        assert role_counts['preparation']==role_counts['resolution']==2
    report.update(totals=totals,roles=role_counts)
    return report


def main():
    assert digest(PLAYER.with_suffix('.zip'))==PIN
    manifest=json.loads((PLAYER/'r023/manifest.json').read_text())
    for file,h in manifest['files'].items():
        assert digest(PLAYER/file)==h
    os.chdir(PLAYER)
    sys.path.insert(0,str(PLAYER))
    import reader
    data=dict(archive=PIN,model=manifest['sha256'],runtime=digest(HERE/'voices24.py'),cases={})
    for group,name,config,expected in cases():
        record=data['cases'][name]=dict(group=group,seed=config['seed'],archived=bool(expected))
        try:
            p=reader.round023(**config)
        except reader.NoReading as exc:
            errors=exc.args[1]
            record.update(rejected=[{k:r[k] for k in ('stage','reason','weak') if k in r} for r in errors])
            print(name,record,flush=True)
            continue
        midi=reader.verified23(p)
        record['midi']=sha256(midi).hexdigest()
        assert not expected or record['midi']==expected
        result=inspect(p,midi,name)
        assert reader.verified23(p)==midi
        record.update(result)
        print(name,record['counts'],record['warnings'],record['unresolved'],flush=True)
        del p
        gc.collect()
    (HERE/'checks.json').write_text(json.dumps(data,indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    main()
