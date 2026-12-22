"""Extract ACoRD score-event groups from the original ZIP with the Python standard library."""
from pathlib import Path
import zipfile, csv, struct, collections, xml.etree.ElementTree as ET, json, math
from bisect import bisect_left,bisect_right

def load_midi(raw):
    """Read this corpus's format-0, single-track records."""
    fmt,track_count,division=struct.unpack_from('>HHH',raw,8)
    assert fmt==0 and track_count==1 and division<32768
    notes=[]
    active={}
    pos=22
    def vlq():
        nonlocal pos
        n=0
        while True:
            b=raw[pos]
            pos+=1
            n=(n<<7)|(b&127)
            if b<128: return n
    us=500000
    t=0
    while pos<len(raw):
        t+=vlq()*us*1e-6/division
        if raw[pos]>=128:
            status=raw[pos]
            pos+=1
        if status==255:
            kind=raw[pos]
            pos+=1
            length=vlq()
            if kind==81: us=int.from_bytes(raw[pos:pos+length],'big')
            pos+=length
            continue
        assert status<240
        channel=status&15
        pitch=raw[pos]
        category=status>>4
        pos+=1
        if category in (12,13): continue
        velocity=raw[pos]
        pos+=1
        key=(channel,pitch)
        if category==9 and velocity:
            active[key]=[pitch,t,None]
            notes.append(active[key])
        elif category in (8,9) and key in active:
            n=active.pop(key)
            n[2]=t-n[1]
    notes.sort(key=lambda n:(n[1],n[0]))  # Partitura orders simultaneous events low to high.
    return [[p,round(t,6),round(dt,6)] for p,t,dt in notes if dt is not None]

def load_score(raw):
    parts=ET.fromstring(raw).findall('part')
    idx=sum(len(p.findall('.//note/pitch')) for p in parts[:-1])
    part=parts[-1]
    t=0
    events={}
    for m in part.findall('measure'):
        for n in m:
            if n.tag=='attributes' and n.find('divisions') is not None:
                divisions=int(n.findtext('divisions'))
            elif n.tag=='note':
                if n.find('pitch') is not None:
                    p=n.find('pitch')
                    pitch=(int(p.findtext('octave'))+1)*12+'C D EF G A B'.index(p.findtext('step'))+int(p.findtext('alter','0'))
                    if n.find('tie[@type="stop"]') is None:
                        events[idx]=(pitch,t)
                    idx+=1
                t+=int(n.findtext('duration','0'))/divisions
            else: assert n.tag not in ('backup','forward')
    return events

def readzip(path):
    scores={}
    performances={}
    bass={}
    full={}
    with zipfile.ZipFile(path) as z:
        for fn in sorted(z.namelist()):
            if not fn.startswith('ACoRD'): continue
            if fn.endswith('.musicxml'):
                scores[int(Path(fn).stem)]=load_score(z.read(fn))
            elif fn.endswith('.mid') and '/Performances/' in fn:
                player,piece,_,take=Path(fn).stem.split('_')
                performances[(int(piece),player,int(take))]=load_midi(z.read(fn))
            elif fn.endswith('.csv'):
                player,piece,take=fn.split('/')[-2].split('_')
                table=full if '/Manual_realization_' in fn else bass
                table[(int(piece),player,int(take))]={(int(x['partid'][1:]),int(x['ppartid'][1:])) for x in csv.DictReader(z.read(fn).decode().splitlines()) if x['matchtype']=='0'}
    return scores,performances,bass,full

def record(key,source,score,notes,anchors,pairs):
    piece, player, take=key
    t={i:notes[j][1] for i,j in anchors}
    by_id=collections.defaultdict(list)
    for i,j in sorted(pairs):
        by_id[i].append(notes[j])
    groups=[dict(id=i,t=t.get(i),notes=by_id[i]) for i in score]
    return dict(piece=piece,player=player,take=take,source=source,groups=groups)



def find_bass(score,notes):
    """Find a monotone maximum-reward path of exact pitch matches.
    Reward the lowest note in an attack, penalize inconsistent tempo, permit
    skipping either score or performance events (including long deletions)."""
    pitches=collections.defaultdict(list)
    times=[n[1] for n in notes]
    for j,(p,t,d) in enumerate(notes):
        simultaneous=notes[bisect_left(times,t-.045):bisect_right(times,t+.045)]
        cost=.78*(min(v[0] for v in simultaneous)<p)+.28*(d<.065)
        pitches[p].append((j,t,1-cost))
    beats=list(score.values())
    tempo=(times[-1]-times[0])/(beats[-1][1]-beats[0][1])
    # All prior paths collapsed by end attack, to allow arbitrarily long gaps.
    front=[-1]
    states=[(0,None)]
    recent=[]
    for i,(pitch,beat) in score.items():
        options=[]
        for j,t,reward in pitches[pitch]:
            v,path=states[bisect_left(front,j)-1]
            v=max(v-.50,0)
            if v==0: path=None
            for b,layer in reversed(recent):
                expect=tempo*(beat-b)
                for prev_t,cost,prev in reversed(layer):
                    if cost<=v or prev_t>=t: continue
                    r=(t-prev_t)/expect
                    if r>3.5: break
                    penalty=min(1.5,abs(math.log(r))*.44)
                    if cost-penalty>v:
                        v,path=cost-penalty,prev
            v+=reward
            options.append((t,v,(i,j,path)))
        for t,v,chain in options:
            j=chain[1]
            pos=bisect_right(front,j)
            if states[pos-1][0]>=v: continue
            if front[pos-1]==j: pos-=1
            stop=pos
            while stop<len(front) and states[stop][0]<=v: stop+=1
            front[pos:stop]=[j]
            states[pos:stop]=[(v,chain)]
        recent.append((beat,options))
        if len(recent)>5: recent.pop(0)
    best=states[-1][1]
    matches=set()
    while best is not None:
        i,j,best=best
        matches.add((i,j))
    return matches

def group_notes(score,notes,anchors):
    """Estimate an attack boundary for each bass, including brief anticipations.
    Continue overlapping notes across sparse bass events if clearly sustained."""
    ordered=[]
    ts=[]
    previous_id=None
    for i,j in sorted(anchors):
        t=notes[j][1]
        if previous_id is not None and i > previous_id+1:
            a=score[previous_id][1]
            b=score[i][1]
            start=ts[-1]
            for skipped in range(previous_id+1,i):
                if skipped not in score: continue
                ts.append(start+(t-start)*(score[skipped][1]-a)/(b-a))
                ordered.append((skipped,None))
        ordered.append((i,j))
        ts.append(t)
        previous_id=i
    size=len(ordered)
    starts=[-math.inf]+[t-min(.095,.25*(t-previous)) for previous,t in zip(ts,ts[1:])]
    pairs=anchors.copy()
    anchor_ids={j for i,j in anchors}
    for j,(pitch,t,d) in enumerate(notes):
        if j in anchor_ids: continue
        k=max(0,bisect_right(starts,t)-1)
        i,b=ordered[k]
        pairs.add((i,j))
        for h in range(k+1,size):
            if t+d<ts[h]+.105: break
            pairs.add((ordered[h][0],j))
    return pairs

def report(title, stats):
    print(title)
    print('Score | correct / manual / estimated | precision | recall | F1')
    for i, (h,n,m) in enumerate(stats):
        print(f'{i or "All":5} | {h:5d} / {n:5d} / {m:5d} | {h/m:7.3%} | {h/n:7.3%} | {2*h/(n+m):7.3%}')

def compare(stats,piece,manual,model):
    for i in (0,piece):
        stats[i][0]+=len(manual & model)
        stats[i][1]+=len(manual)
        stats[i][2]+=len(model)

def main():
    base=Path(__file__).resolve().parent
    scores,perf,bass,full=readzip(base/'acord.zip')
    assert len(perf)==175 and len(bass)==35 and len(full)==15
    assert sum(map(len,perf.values()))==66967
    assert all(full[k]>=bass[k] for k in full)
    stats_bass=[[0]*3 for _ in range(6)]
    stats_full=[[0]*3 for _ in range(6)]
    records=[]
    for k,notes in sorted(perf.items()):
        piece=k[0]
        score=scores[piece]
        predicted=find_bass(score,notes)
        if k in bass:
            assert all(score[i][0]==notes[j][0] for i,j in bass[k])
            compare(stats_bass,piece,bass[k],predicted)
        if k in full:
            compare(stats_full,piece,full[k],group_notes(score,notes,predicted))
        anchors=bass.get(k,predicted)
        source='full' if k in full else 'bass' if k in bass else 'auto'
        pairs=full[k] if k in full else group_notes(score,notes,anchors)
        assert {j for i,j in pairs}==set(range(len(notes)))
        assert all(i in score for i,j in pairs)
        records.append(record(k,source,score,notes,anchors,pairs))
    report('Bass links on 35 annotated performances (development check)',stats_bass)
    report('All links on 15 annotated performances (development check)',stats_full)
    print('Sources:',collections.Counter(r['source'] for r in records))
    groups=[g for r in records for g in r['groups']]
    print('Anchored score events:',sum(g['t'] is not None for g in groups),'of',len(groups))
    target=base/'aligned.json'
    tmp=base/'align-dev'/'aligned.json.tmp'
    tmp.parent.mkdir(exist_ok=True)
    tmp.write_text(json.dumps(records,separators=(',',':')))
    tmp.replace(target)

if __name__=='__main__':
    main()
