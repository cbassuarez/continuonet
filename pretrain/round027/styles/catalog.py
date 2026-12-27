"""Metadata screen, no score extraction or changes outside the style study."""
import csv
import json
from collections import Counter
from pathlib import Path
import re
import sys
import unicodedata

HERE=Path(__file__).resolve().parent
PRE=HERE.parents[1]
ROOT=PRE.parent
OUT=ROOT/'local/round027/styles'
sys.path.insert(0,str(PRE/'round025/dances'))
import sources as bank

TITLES={'sar':r'saraband|sarabend|saraband|zaraband|sarbande',
        'min':r'minu[ée]|menuet|minue|minuet|minuet|menuett',
        'cou':r'courant|corr[eia]nt|corrent',
        'gav':r'gavott|gavot',
        'bou':r'bourr[ée]|bour[eé]',
        'all':r'alleman|alemande|allemand|allman',
        'gig':r'gigu|gigg|giga|jigg',
        'sic':r'sicili|sicilli',
        'cha':r'cha[cg]on|ciacc?on|pas[sa]a?ca',
        'rig':r'rigau|rigod|rigaud',
        'pas':r'passepi|paspie',
        'lou':r'loure',
        'pol':r'polonai|polones',
        'pv':r'pavan|pavane|pauen',
        'gal':r'galliard|gaillarde|gagliard',
        'hor':r'hornpip'}
PATTERNS={k:re.compile(r'\b(?:'+v+r')',re.I) for k,v in TITLES.items()}

def strip(text):
    return ''.join(x for x in unicodedata.normalize('NFKD',text.lower()) if not unicodedata.combining(x))

def run():
    OUT.mkdir(exist_ok=True,parents=True)
    csv.field_size_limit(2**24)
    path=bank.SRC/'PDMX.csv'
    bank.verify(path)
    records={}
    with path.open() as f:
        for row in csv.DictReader(f):
            if row['license_conflict']!='False' or row['license'] not in ('cc-zero','publicdomain'):
                continue
            if row['metadata']=='NA' or row['mxl']=='NA':
                continue
            text=strip(' '.join(row[k] for k in ('title','song_name','subtitle')))
            tags=[k for k,r in PATTERNS.items() if r.search(text)]
            if not tags:
                continue
            key=Path(row['metadata']).stem
            records[key]=dict(tags=tags,**{k:row[k] for k in ('mxl','metadata','license','license_url','song_name','title','subtitle','artist_name','composer_name','n_tracks','tracks','best_path','path')})
    bank.write(OUT/'candidates.json',records)
    print(len(records),Counter(k for v in records.values() for k in v['tags']))

if __name__=='__main__':
    run()
