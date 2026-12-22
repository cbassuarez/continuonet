"""Upper-staff events from DCMLab Couperin corpora, in written quarters."""
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
from zipfile import ZipFile
import hashlib,json,io,csv
ROOT=Path(__file__).resolve().parent/'corpus14'/'score'

def _events(buf,graces,counts):
    # Keep editorially distinct voices until ties have been recovered.
    rows=csv.DictReader(io.StringIO(buf.decode('utf-8-sig')),delimiter='\t')
    out=[];active=defaultdict(list)
    for row in rows:
        if row['staff']!='1':continue
        t=Fraction(row['quarterbeats_all_endings'])
        d=4*Fraction(row['duration'])
        m=int(row['midi']);v=row['voice'];tie=row['tied']
        counts['rows']+=1
        if row.get('gracenote'):
            counts['grace']+=1
            if graces:out.append([m,t,t])
            continue
        assert d>0
        prev=None
        if tie in ('0','-1'):
            candidates=[(w!=v,k,w) for k,w in active[m] if out[k][2]==t]
            if candidates:
                _,prev,w=min(candidates)
                active[m].remove((prev,w))
                out[prev][2]=t+d
                counts['ties_joined']+=1
            else:counts['noncontiguous_end']+=1
        if prev is None:
            prev=len(out);out.append([m,t,t+d])
        if tie in ('1','0'):active[m].append((prev,v))
    counts['unused_start']+=sum(map(len,active.values()))
    # One attack per written main pitch and instant, with longest hold.
    main={};notes=[]
    for m,t,u in out:
        if t==u:notes.append((m,t,u))
        elif (m,t) in main:
            counts['merged_unison']+=1
            main[m,t]=max(main[m,t],u)
        else:main[m,t]=u
    notes.extend((m,t,u) for (m,t),u in main.items())
    counts['principal']+=len(main)
    return [(m,float(t),float(u-t)) for m,t,u in sorted(notes,key=lambda x:x[1])]

def streams(graces=False,*,stats=None):
    """Yield group, source stem, [(MIDI, onset, duration)] in quarter notes.
    With graces=True written graces are zero duration before the principal
    at the same timestamp. They supply pitches without invented timing.
    """
    checks=json.loads((ROOT/'manifest.json').read_text())
    if stats is None:stats=Counter()
    with ZipFile(ROOT/'tables.zip') as z:
        for path in sorted(z.namelist()):
            if not path.endswith('.notes.tsv'):continue
            corpus,key=path.split('/',1)
            buf=z.read(path)
            if hashlib.sha256(buf).hexdigest()!=checks[corpus]['extracted_sha256'][key]:
                raise ValueError(path)
            name=Path(path).name.removesuffix('.notes.tsv')
            group='clavecin' if corpus=='clavecin' else 'parnasse' if name.startswith('parnasse') else name[:3]
            yield group,name,_events(buf,graces,stats)

if __name__=='__main__':
    stats=Counter();plain=list(streams(stats=stats));allnotes=list(streams(graces=True))
    assert len(plain)==len(set(x[1] for x in plain))==100
    for (g,k,v),(h,l,w) in zip(plain,allnotes):
        assert (g,k)==(h,l) and [x for x in w if x[2]>0]==v
        assert v and all(a[1]<=b[1] for a,b in zip(w,w[1:]))
    assert stats['rows']==sum(stats[k] for k in ['principal','merged_unison','ties_joined','grace'])
    print(stats,Counter(g for g,k,v in plain))
