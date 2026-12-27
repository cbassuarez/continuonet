"""Inventory only. No learned parameters. Run with -IB from this checkout."""
from collections import Counter, defaultdict
from fractions import Fraction as Q
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import json,sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
LOCAL=ROOT/'local'
sys.path[:0]=[str(ROOT),str(ROOT/'pretrain/specials')]
from pretrain.round026.banks import scores
from pretrain.round027.bass.space27 import support
from pretrain.specials.left import extract
from cadence_source_tonal import keys

R27='dbf8206c16fe18eada76c7fc7d8972a5a89b9f9f3d1db9425987f4e1c73072a6'
FIFTH='d37b1e28e7735f03987cc88cb684ad95199eb75b99fa3dc3d0336472edf70212'
ET='536c5fd3666de2687e1d545e531eade7ec20ecd7d4ac23b9e64c984d361a1c08'
ROLES=('early','approach','arrival','next')


def load(path,pin):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==pin
    return json.loads(raw)


def source_files(metadata):
    assert sha256(Path(extract.__file__).read_bytes()).hexdigest()==ET
    fifth=load(ROOT/'pretrain/specials/fifth-checks.json',FIFTH)['folds']
    ledgers={**scores.dcmlsets(),**extract.MANIFEST['dcml']}
    for name,info in ledgers.items():
        if name=='sweelinck_keyboard':
            continue
        path=next(LOCAL/root/info['file'] for root in ('specials/left','pretrain/round-009/sources','work/v20/corpus20')
                  if (LOCAL/root/info['file']).is_file())
        assert sha256(path.read_bytes()).hexdigest()==info['sha256']
        with ZipFile(path) as z:
            prefix=z.namelist()[0]
            assert z.comment.decode()==info['revision']
            assert b'CC BY-NC-SA 4.0' in z.read(prefix+'README.md')
            for chords in sorted(v for v in z.namelist() if v.endswith('.chords.tsv')):
                work=Path(chords).name.removesuffix('.chords.tsv')
                item=prefix+'harmonies/'+work+'.harmonies.tsv'
                file=name+'/'+work
                m=metadata.get(file)
                if name=='couperin_concerts':
                    group,fold=extract.dcml_split(name,work)
                    domain='concert'
                else:
                    if not m or m.get('reject'):
                        continue
                    group,fold=m['group'],m['fold']
                    domain='keyboard'
                    # Never repurpose an earlier cadence holdout as a joint training work.
                    if fold=='train':
                        if name=='wf_bach_sonatas':
                            fold='transfer'
                        elif name=='scarlatti_sonatas':
                            old=fifth.get('scarlatti/'+group,'unknown')
                            if old!='train':
                                fold='cadence_'+old
                        else:
                            raise ValueError(name)
                roll,staff=extract.read_dcml(z,work,Counter())
                if fold!='train':
                    # Do not classify marks or graces on the held hosts. The parser
                    # checks table vs engraving to recover the screened geometry.
                    for event in roll:
                        event.signs=()
                        event.grace=False
                notes=list(extract.opportunities(roll,staff,Counter()))
                if m:
                    assert len(notes)==m['attacks']
                if not notes:
                    continue
                if fold!='train':
                    for note in notes:
                        note.pop('label')
                yield domain,group,fold,file,notes,extract.table(z,item) if item in z.namelist() else []


def qualifying(r):
    """The fifth under the home key differs from a local authentic close on it."""
    kind=r['cadence'].split('.')[0]
    if kind not in ('HC','PAC','IAC') or r['figbass'] or r['chord_type'] not in ('m','M'):
        return
    if r['root']!=r['bass_note'] or not r['root'] or r.get('pedal') or r.get('relativeroot'):
        return
    g,l,_,_=keys(r)
    if r['localkey'] in ('i','I') and g==l:
        if kind=='HC' and r['root']=='1' and r['numeral'] in ('V','v'):
            return 'half',(g+7)%12
        if kind!='HC' and r['root']=='0' and r['numeral'] in ('I','i'):
            return 'home',g
    if kind!='HC' and r['localkey'] in ('v','V') and r['root']=='0' and r['numeral'] in ('I','i') and l==(g+7)%12:
        return 'local_authentic',l


def opportunities(notes,harmonies,diag):
    at={Q(n['time']):i for i,n in enumerate(notes)}
    assert len(at)==len(notes)
    counts=Counter(Q(r['quarterbeats_all_endings']) for r in harmonies)
    for r in harmonies:
        label=qualifying(r)
        if not label:
            continue
        kind,pc=label
        t=Q(r['quarterbeats_all_endings'])
        diag[kind+'_editorial']+=1
        if counts[t]!=1:
            diag['ambiguous_onset']+=1
            continue
        i=at.get(t)
        if i is None or notes[i]['bar']!=int(r['mc']):
            diag['no_clean_arrival']+=1
            continue
        arrival=notes[i]['x']
        if arrival['bass']%12!=pc:
            diag['bass_disagrees']+=1
            continue
        diag[kind+'_aligned']+=1
        context=['arrival']
        if arrival['prev'] is not None:
            context+=['approach']
            if notes[i-1]['x']['prev'] is not None:
                context+=['early']
        if arrival['nxt'] is not None:
            context+=['next']
        if kind!='home':
            diag[kind+'_'+r['chord_type']]+=1
        semitone=arrival['prev']==arrival['bass']+1
        if kind=='half' and semitone:
            diag['descending_semitone']+=1
        if r['cadence']=='HC.PHR':
            diag['editorial_HC.PHR']+=1
            if semitone:
                diag['HC.PHR_and_semitone']+=1
        for role in context:
            j=i+ROLES.index(role)-2
            x=notes[j]['x']
            known=x['prev'] is not None and x['nxt'] is not None
            yield dict(role=role,host=j,kind=kind,duration=x['duration'],screen=support(x),
                       strict=support(x) and known and 35<=x['prev']<=64 and 35<=x['nxt']<=64 and x['bass']<=64,
                       semitone=semitone,sign=notes[j].get('label'))


def stats(pool,train):
    result={}
    for name in ('half','home','local_authentic','down_half'):
        if name=='down_half':
            events=[v for v in pool if v['kind']=='half' and v['semitone']]
        else:
            events=[v for v in pool if v['kind']==name]
        row=dict(hosts=len(events),groups=len({v['group'] for v in events}))
        if train:
            assert all(v['sign'] for v in events)
            marked=[v for v in events if v['sign']!='plain']
            row.update(marked=len(marked),marked_groups=len({v['group']for v in marked}),
                       mordents=sum(v['sign']=='mordent'for v in marked))
        else:
            assert all(v['sign'] is None for v in events)
        result[name]=row
    for key,selector in [('same_file',lambda v:v['file']),('same_duration',lambda v:(v['file'],v['duration']))]:
        strata=defaultdict(list)
        for v in pool:
            if v['kind'] in ('half','home'):
                strata[selector(v)].append(v)
        pairs=[vs for vs in strata.values() if len({v['kind'] for v in vs})==2]
        row=dict(groups=len({vs[0]['group']for vs in pairs}),files=len({vs[0]['file']for vs in pairs}),
                 half=sum(v['kind']=='half'for vs in pairs for v in vs),
                 home=sum(v['kind']=='home'for vs in pairs for v in vs),
                 semitone_groups=len({vs[0]['group']for vs in pairs if any(v['kind']=='half' and v['semitone'] for v in vs)}))
        if train:
            row.update(marked_groups=len({vs[0]['group']for vs in pairs if any(v['sign']!='plain'for v in vs)}),
                       discordant_groups=len({vs[0]['group']for vs in pairs if len({v['sign']!='plain'for v in vs})==2}),
                       mordents=sum(v['sign']=='mordent'for vs in pairs for v in vs))
        result[key]=row
    return result


def inventory():
    metadata=load(LOCAL/'round027/bass/audit.json',R27)
    ledger=defaultdict(dict)
    checks=defaultdict(Counter)
    hosts=defaultdict(list)
    seen=set()
    for domain,group,fold,file,notes,harmonies in source_files(metadata):
        name=file.split('/')[0]
        key=domain+'_'+fold
        assert file not in seen
        seen.add(file)
        ledger[key].setdefault(name,defaultdict(list))[group].append(file.split('/')[1])
        q=checks[key]
        q['clean_attacks']+=len(notes)
        q['files']+=1
        if fold=='train':
            q['all_signs']+=sum(n['label']!='plain' for n in notes)
            q['all_mordents']+=sum(n['label']=='mordent' for n in notes)
        if not harmonies:
            q['no_annotation_file']+=1
            q['no_annotation_attacks']+=len(notes)
        for v in opportunities(notes,harmonies,q):
            hosts[key].append(dict(v,file=file,group=(name,group)))
    assert all(file in seen for file,m in metadata.items()if not m.get('reject') and not file.startswith('pdmx/'))
    assert [checks['concert_'+k]['clean_attacks'] for k in ('train','dev','test')]==[10296,2063,2778]
    identities={}
    for k,groups in ledger.items():
        for source,items in groups.items():
            for group in items:
                assert (source,group) not in identities
                identities[source,group]=k
                checks[k]['groups']+=1
    report={}
    for k,events in hosts.items():
        report[k]=dict(geometry=dict(checks[k]))
        for role in ROLES:
            pool=[v for v in events if v['role']==role]
            assert len(pool)==len({(v['file'],v['host'])for v in pool})
            report[k][role]={s:stats([v for v in pool if s=='all' or v[s]],k in ('keyboard_train','concert_train'))
                             for s in ('all','screen','strict')}
    return dict(splits=dict(ledger),counts=report)


if __name__=='__main__':
    assert __debug__
    print(json.dumps(inventory(),sort_keys=True,indent=1,allow_nan=False))
