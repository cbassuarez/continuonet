"""Render any figure line from JSON on stdin. Example in README."""
from play import perform
from record import export
import sys,json
def make(stem,text,**opts):
    p=perform(text,**opts)
    export(p,stem)
    return p
if __name__=='__main__':
    config=json.load(sys.stdin)
    make(**config)
