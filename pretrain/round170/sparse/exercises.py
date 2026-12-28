"""Original short- and moderate-duration figures for a contour-only comparison."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D),str(D.parent)]
from panel170 import run,L,cases,read,continued,snap,digest
L=L/'sparse'

DEV=[
 ('brief1','G','2/4','air',89,'G2*2 | E3*2 | C3*2 | A2*2 | B2:6*2 | C3:53*2 | D3*2 | G2*2'),
 ('brief2','C','3/4','chaconne',114,'C3:53*3 | E3:6*3 | D3*3 | A2*3 | F3*3 | G3*3 | B2:6*3 | C3*3'),
 ('brief3','F','3/4','passacaille',94,'F3*3 | C3*3 | Bb2*3 | D3*3 | E3:6*3 | A2:6*3 | C3*3 | F2*3'),
 ('brief4','Gm','4/4','air',84,'G2*2 Bb2:6*2 | Eb3*2 A2:6*2 | D3:#3*2 G2*2 | C3*2 F3*2 | Eb3*2 C3*2 | D3:#3*2 G2*2'),
 ('brief5','Em','3/4','air',107,'E3*3 | C3*3 | F#3:6*3 | E3*3 | G2*3 | A2*3 | B2:#3*3 | E3*3'),
 ('brief6','A','6/8','sicilienne',96,'A2*3 | C#3:6*3 | E3*3 | D3:53*3 | F#3*3 | B2*3 | E3*3 | A2*3'),
 ('brief7','Am','3/4','chaconne',121,'A2*3 | C3:6*3 | F3*3 | D3*3 | A2:53*3 | G2*3 | E3:#3*3 | A2*3'),
 ('brief8','D','2/4','air',72,'D3*2 | C#3:6*2 | D3:53*2 | A2*2 | B2*2 | F#3:6*2 | A2*2 | D3*2'),
 ('brief9','Dm','3/4','air',136,'D3*3 | G2*3 | E3:6*3 | F3*3 | Bb2*3 | C3*3 | A2:#3*3 | D3*3'),
 ('brief10','Bb','3/4','chaconne',98,'Bb2*3 | D3:6*3 | G2*3 | C3*3 | A2:6*3 | Bb2*3 | F3*3 | Bb2*3'),
 ('brief11','C','4/4','air',71,'C3*2 G3*2 | E3:6*2 A2*2 | D3*2 F3*2 | G3*2 B2:6*2 | G2*2 C3*2'),
 ('brief12','Cm','3/4','passacaille',118,'C3*3 | Eb3:6*3 | D3:6*3 | F3:53*3 | Ab2*3 | D3:6*3 | G2:n3*3 | C3*3'),
]
NEW=[
 ('other1','Gm','3/4','air',101,'G2*3 | D3*3 | Bb2:6*3 | G2*3 | Eb3*3 | A2:6*3 | D3:#3*3 | G2*3'),
 ('other2','F','2/4','air',74,'F2*2 | D3*2 | A2:6*2 | E3:6*2 | Bb2:53*2 | G2*2 | C3*2 | F2*2'),
 ('other3','Eb','3/4','chaconne',126,'Eb3*3 | G3:6*3 | Ab2*3 | C3*3 | F3*3 | D3:6*3 | Bb2*3 | Eb3*3'),
 ('other4','Cm','4/4','air',88,'C3*2 F3*2 | D3:6*2 G2:n3*2 | Ab2*2 F3*2 | Bb2*2 Eb3*2 | G2:n3*2 C3*2'),
 ('other5','Em','3/4','passacaille',102,'E3*3 | D3*3 | B2*3 | C3*3 | G2:6*3 | F#2:6*3 | B2:#3*3 | E3*3'),
 ('other6','A','3/4','chaconne',120,'A2*3 | B2*3 | D3*3 | F#3*3 | C#3:6*3 | B2*3 | E3*3 | A2*3'),
 ('other7','D','6/8','sicilienne',120,'D3*3 | G2*3 | E3*3 | F#3:6*3 | B2*3 | C#3:6*3 | A2*3 | D3*3'),
 ('other8','Am','4/4','air',70,'A2*2 D3*2 | E3*2 C3:6*2 | B2:6*2 F3*2 | D3*2 A2*2 | E3:#3*2 A2*2'),
 ('other9','Bb','2/4','air',80,'Bb2*2 | G2*2 | D3:6*2 | Eb3*2 | F3*2 | C3*2 | F3*2 | Bb2*2'),
 ('other10','Bm','3/4','passacaille',92,'B2*3 | D3:6*3 | E3:53*3 | A2*3 | G2*3 | C#3:6*3 | F#2:#3*3 | B2*3'),
 ('other11','C','3/4','air',134,'C3*3 | F3*3 | A2*3 | G2*3 | E3:6*3 | D3*3 | G3*3 | C3*3'),
 ('other12','Dm','2/4','air',78,'D3*2 | Bb2:53*2 | C3*2 | F3*2 | G2*2 | E3:6*2 | A2:#3*2 | D3*2'),
]
def panel(name,n=8):
    if name=='dev':bank,start=DEV,1412600
    elif name=='new':bank,start=NEW,1414500
    else:raise ValueError(name)
    for key,c in cases(bank,start,n):
        if c['florid']==1:yield key,c
