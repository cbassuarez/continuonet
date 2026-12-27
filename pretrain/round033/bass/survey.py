"""Inventory PDMX title variants, aliases and underused metadata only."""
from collections import Counter
from pathlib import Path
import csv,re,json,sys,unicodedata

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PRE=ROOT/'pretrain'
OUT=ROOT/'local/round033/bass'
sys.path.insert(0,str(PRE/'round025/dances'))
import sources

MARK=re.compile(r'(?<![a-z])(?:cha[cgk]{1,2}[oa]n|[cz]ia[cgk]{1,2}h?on|[cz]hak+on|xacon|pas{1,2}[ae][cszkg]{1,3}[ahe]|pas{1,2}a[gk]{1,2}l|s[ie]c{1,2}[iy]l{1,2}(?:ia|ie|ia?n|an|lien)|шакон|пассакал|сичили|сицили|パッサカ|シャコン|シチリア)')
NUMBERS=re.compile(r'\b(?:bu[xz](?:tehude)?\s*w[vw]\s*(?:1(?:59|60|61|37)|255)|bwv\s*(?:582|1004|1001|1031|1017|1053|1055|1059|156|208)|hwv\s*(?:432|435|442|485)|lwv\s*(?:73|61)|rv\s*(?:4|44|63|565)|pachelbel)\b')
ERA=re.compile(r'\b(?:bach|buxtehude|pachelbel|h[ae]e?ndel|purcell|weiss|biber|vivaldi|corrette|corelli|couperin|lull[iy]|rameau|marais|s[cg]arlatti|j.acquet|de la guerre|telemann|fres[cg]obaldi|muffat|froberger|farinel|merula|m.ar.sch|cavalli|hotteterre|charpentier|marcello|albinoni|locatelli|zelenka|hardt|schmelzer|marini|mont[eé]verdi|geminiani|sanz|visee|r[ao]yer|reincken|reinken|walther|sweelinck|galuppi|dandrieu|campra|marpurg|delalande|percell|westrup|kapsberger|scarlati|strozzi|ambrosio|tarquinio|kircher|rieck|mondonville|g[aá]spar|kaufmann)\b')
SUITES=re.compile(r'\b(?:suite|partita|partie|sonat[ea]|concert[oi]|messe|mass|opera|trio|variations?|bwv\s*1\d{3}|chamber|ordre|ballet|overtur|ouvertur|ouvrag|fantas[iy]|ground|abschied|aria)')

def strip(s):
    return ''.join(c for c in unicodedata.normalize('NFKD',s.casefold()) if not unicodedata.combining(c))


def scan():
    path=sources.SRC/'PDMX.csv'
    sources.verify(path)
    csv.field_size_limit(2**24)
    prior=json.loads((PRE/'round025/dances/sources.json').read_bytes())
    earlier=set(prior['credits'])|set(prior['excluded'])
    selected={}
    counts=Counter()
    with path.open() as f:
        for row in csv.DictReader(f):
            counts['catalog']+=1
            if row['license'] not in ('cc-zero','publicdomain')or row['license_conflict']!='False' or row['metadata']=='NA' or row['mxl']=='NA':
                continue
            counts['catalog_clear']+=1
            k=Path(row['metadata']).stem
            text=strip(' '.join(row[n] for n in ('title','subtitle','song_name','artist_name','composer_name')))
            tags=strip(row['tags'])
            score=bool(NUMBERS.search(text))
            family=bool(ERA.search(text))
            tag=bool(MARK.search(tags))
            title=bool(MARK.search(text))
            suite=bool(SUITES.search(text))and family
            if not(title or tag or score or suite or k in earlier):
                continue
            why=dict(earlier=k in earlier,tag=tag,title=title,number=score,suite=suite)
            counts.update(v for v,flag in why.items() if flag)
            selected[k]=dict(why=why,**{n:row[n] for n in ('mxl','metadata','artist_name','composer_name','title','subtitle','song_name','tags','license','license_url','best_path','path','n_tracks')})
    return dict(rows=selected,counts=counts)

if __name__=='__main__':
    OUT.mkdir(exist_ok=True,parents=True)
    s=scan()
    print(s['counts'])
    sources.write(OUT/'metadata.json',s)
