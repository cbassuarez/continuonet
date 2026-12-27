"""Pin and screen the existing edition table before inspecting any of its music."""
from pathlib import Path
import sys,csv,json,re,unicodedata,hashlib,gzip
from collections import Counter
D=Path(__file__).resolve().parent;PRE=D.parent
sys.path.insert(0,str(PRE/'round025/dances'))
import sources as src
OUT=PRE.parent/'local/round074'
def normalize(txt):
    s=''.join(c for c in unicodedata.normalize('NFKD',txt.lower()) if not unicodedata.combining(c))
    return ' '.join(re.findall(r'[a-z0-9]+',s))
# High recall search tokens, including ambiguous editorial and instrument labels.
# Freeze the subset with at least one hit in the pinned table. None admits a work.
EARLY="""
albinoni albrechtsberger alcock araujo arbeau arne bach biber binchois blow bohm brixi buxtehude
byrd cabezon caccini carlton castello cavazzoni cembalo chambonnieres clarke clavecin clavichord
clerc corelli correa corrette couperin croft daquin diruta dowland durante falconieri farnaby
fenaroli feuillet fischer fontana frescobaldi froberger gabrieli galuppi gasparini gaultier
gibbons greene guerrero gutierrez haendel handel harpsichord hassler hume intavolatura josquin
keller kittel krebs krieger kuhnau landini lassus lawes leclair leo locatelli locke locks
lully machaut marais marcello mattheson mazzocchi merula merulo monteclair monteverdi morley
nore pachelbel palestrina peerson pergolesi picchi playford praetorius purcell rameau riccio
ricercar roux sanz scarlatti scheidemann scheidt schein schmelzer schutz seixas shakespeare
soler stanley storace stradella strozzi susato sweelinck tallis tartini telemann tiento
toccata tomkins trabaci virginal visee vitale vitali vivaldi walther weiss
""".split()
PAT=re.compile(r'\b(?:'+'|'.join(EARLY)+r')\b')
CAT=re.compile(r'\b(bwv|buxwv|hwv|t[w]?v|fkv|swv|wq|wv|z|rv) *(\d{1,4})\b')
DANCE=re.compile(r'\b(?:cha[ck]{1,2}[oa]n|[cz]iac{1,2}h?on|ch[ae]con|ciac{1,2}on|pas{1,2}a[ckg]+[ah]|pas{1,2}ac[ck]|pas{1,2}eg[ag]|sici[lg]|sicilli|sicyl[ia]|secilia|folia\b|folies\b|folias\b|bergamas|romanesca|ostinato\b|ground\b|partiment)')
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def save(path,obj):path.write_text(json.dumps(obj,indent=1,sort_keys=True,allow_nan=False,ensure_ascii=False)+'\n')
def compact(path,obj):
    data=json.dumps(obj,ensure_ascii=False,separators=(',',':'),allow_nan=False,sort_keys=True).encode()
    path.write_bytes(gzip.compress(data,mtime=0))
def fetch(path):return json.loads(gzip.decompress(path.read_bytes()))
def main():
    counts=Counter();hits=Counter();solo=Counter();records={};family=Counter();metadata=Counter()
    path=src.SRC/'PDMX.csv';src.verify(path)
    known={row['file']for row in json.loads((PRE/'round026/banks/editions.json').read_bytes())}
    csv.field_size_limit(2**24)
    with path.open()as f:
        for row in csv.DictReader(f):
            counts['table']+=1
            if row['license']not in ('cc-zero','publicdomain') or row['license_conflict']!='False':continue
            if not row['license_url'].startswith(('https://creativecommons.org/publicdomain/','http://creativecommons.org/publicdomain/')):continue
            if row['metadata']=='NA'or row['mxl']=='NA':continue
            counts['terms']+=1
            names=' '.join(row[k]for k in ('title','song_name','composer_name','artist_name','subtitle','tags'))
            names=normalize(names)
            found=sorted(set(PAT.findall(names)))
            nos=sorted(set(k+n for k,n in CAT.findall(names)))
            dance=DANCE.findall(names)
            if not (found or nos or dance):continue
            key=Path(row['metadata']).stem
            assert key not in records
            fields='title song_name subtitle composer_name artist_name metadata mxl license license_url tracks n_notes n_tracks best_path best_unique_arrangement path is_best_path is_best_unique_arrangement'.split()
            keep={k:row[k]for k in fields}
            keep.update(hints=found,nos=nos,dance=sorted(set(dance)),earlier=key in known)
            records[key]=keep
            counts['candidate']+=1;counts['catalogue']+=bool(nos);counts['dance']+=bool(dance)
            counts['priorID']+=int(key in known)
            hits.update(found)
            metadata[row['license']]+=1
            if row['tracks'] in ('0','1','2','3','4','5','6','7','19','20'):
                solo.update(found);counts['oneKeyTrack']+=1
                family.update({re.sub('[0-9]','',tag)for tag in nos})
    file=OUT/'table.json.gz';compact(file,records)
    result=dict(total=counts,terms=metadata,hints=hits,keys=solo,series=family,
                source=src.PINS['PDMX.csv'],plan=digest(D/'PLAN.md'),script=digest(Path(__file__)),records=digest(file))
    save(D/'table.json',result)
    print(counts,solo.most_common(15),family,flush=True)
if __name__=='__main__':main()
