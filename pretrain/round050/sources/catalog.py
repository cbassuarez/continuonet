"""Inventory eligible metadata and internal cue headings only. Never extract a score."""
from pathlib import Path
from hashlib import sha256
import json,sys,re,csv,zipfile
from collections import Counter
from io import StringIO
from xml.etree import ElementTree as ET
D=Path(__file__).resolve().parent
PRE=D.parents[1]
ROOT=PRE.parent
L=ROOT/'local/round050/sources'
sys.path.insert(0,str(PRE/'round033/bass'))
import survey,headings
from survey import sources,strip
EXTRA=re.compile(r'\b(?:gigue[s]?|gi[g]+[ae]|gique|gigue?|jig[g]?s?|jigue|chacon+e|chac+ona|[cz]iac+ona|pas+ac+all[ea]|pas+ac+[ah]glia|pas+ac+aille|sic[iy]l+ian[ao]|sic[iy]l+ien+e|жига|жиг|ジーグ|ジグ)\b')
BAROQUE=re.compile(r'\b(?:gara|jacquet|guerre|louis|mu[f]+at|lully|dornel|leclair|weckmann|forqueray|marais|pachelbel|clavec[iy]n|cembalo|harpsichord|clavecin|baroque|bwv|hwv|buxwv|ricercar|suites?|partit[ae]|sonat[ae]|clave[cç]i[nm]|suites?)\b')
KEY=re.compile(r'\b(?:organ|organo|orgel|orgue|cembalo|continuo|harpsichord|harp|piano|clavecin|clavicembalo|flugel|keyboard|clavichord|pianoforte|klavier|varhany|ハープ|пиано|фортепиано|ピアノ)')
def write(path,obj):
    path.write_text(json.dumps(obj,sort_keys=True,ensure_ascii=False,indent=1)+'\n')

def catalog():
    path=sources.SRC/'PDMX.csv'
    sources.verify(path)
    csv.field_size_limit(2**24)
    prior=json.loads((ROOT/'local/round033/bass/metadata.json').read_bytes())['rows']
    picked={}
    counts=Counter()
    with path.open() as f:
        for r in csv.DictReader(f):
            counts['catalog']+=1
            if r['license_conflict']!='False' or r['license'] not in headings.LIC or 'NA' in (r['metadata'],r['mxl']):continue
            counts['first_pass']+=1
            k=Path(r['metadata']).stem
            fields=strip(' '.join(r[t] for t in ('title','subtitle','song_name','artist_name','composer_name')))
            title=bool(EXTRA.search(fields))
            known=k in prior
            era=survey.ERA.search(fields)
            if not (known or era or (BAROQUE.search(fields) and (title or int(float(r['n_tracks']))>=2 or re.search('(?:clavecin|cembalo|harpsichord|bwv|hwv)',fields))) or (title and re.search(r'\b(?:gi(?:g+|q)[aue]|sic[iy]l|passac|chaco|ciac)',fields))):continue
            picked[k]={t:r[t] for t in ('metadata','mxl','title','license','license_url','composer_name','artist_name','best_path','path')}
            picked[k].update(prior=known,title_hit=title)
    counts['sample']=len(picked)
    clear,missing=headings.clear(picked)
    counts.update(approved=len(clear),**missing)
    print(counts,flush=True)
    write(L/'index50.json',dict(counts=counts,clear=clear,source=picked))

def inspect(blob):
    xml=sources.xml_bytes(blob)
    # Unicode text only, then use a full MusicXML parse on heading candidates.
    if not re.search(rb'(?:[cg][hijk][acgoiu]|p[aAsS][sS]|s[iIyY][cC]|\xd0\xb6|\xe3\x82)',xml,re.I):return
    root=ET.fromstring(xml)
    names=[e.text or '' for e in root.findall('part-list/score-part/part-name')]
    parts=root.findall('part')
    captions=[n.text or '' for n in root.findall('credit/credit-words')]+[root.findtext(k) or '' for k in ('movement-title','work/work-title')]
    markers=set()
    for v in captions:
        if EXTRA.search(strip(v)) or survey.MARK.search(strip(v)):markers.add((0,v[:90]))
    for part in parts:
        for i,m in enumerate(part.findall('measure')):
            for n in m.findall('direction/direction-type/words')+m.findall('direction/direction-type/rehearsal'):
                text=n.text or ''
                if EXTRA.search(strip(text)) or survey.MARK.search(strip(text)):markers.add((i,text[:85]))
    if not markers:return
    staves=[max([int(n.text) for n in p.findall('measure/attributes/staves')]+[1]) for p in parts]
    times=[(i,t.findtext('beats')+'/'+t.findtext('beat-type')) for i,m in enumerate(parts[0].findall('measure')) for t in m.findall('attributes/time') if t.findtext('beats') and t.findtext('beat-type')]
    return dict(marks=sorted(markers),parts=names,staves=staves,count=len(parts[0].findall('measure')),meters=times,
                keyboard=any(n>1 or KEY.search(strip(label)) for n,label in zip(staves,names)))

def scan():
    source=json.loads((L/'index50.json').read_bytes())
    picked,clear=source['source'],source['clear']
    targets={r['mxl'].lstrip('./'):k for k,r in clear.items()}
    assert len(targets)==len(clear)
    found={}
    counts=Counter(source['counts'])
    for k,blob in sources.members(sources.MXL,targets):
        counts['visited']+=1
        try:info=inspect(blob)
        except (ValueError,ET.ParseError,AssertionError,zipfile.BadZipFile,IndexError):
            counts['bad_xml']+=1
            continue
        if not info:continue
        found[k]=dict(info,**clear[k],sha256=sha256(blob).hexdigest())
        counts['headings']+=1
        counts['keyboard']+=int(info['keyboard'])
        if info['keyboard'] and set(m for i,m in info['meters'])&{'3/4','6/8'}:
            print(k,info['marks'][:2],info['parts'][:3],flush=True)
    print(counts,flush=True)
    write(L/'found.json',dict(counts=counts,candidates=found))
if __name__=='__main__':
    L.mkdir(parents=True,exist_ok=True)
    catalog()
    scan()
