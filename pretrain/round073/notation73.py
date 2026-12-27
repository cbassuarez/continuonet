"""One quarter count or written meter and one compact spelling for a lone sign."""
from functools import wraps
import re

SINGLE=re.compile(r'([A-G][#bn]?[1-5]):([^*|\s]+)')

def third(name,fig,sig):
    if fig not in ('#','b','n'):return fig
    from figures import LET,accidental
    own=accidental(LET[(LET.index(name[0])+2)%7],sig)
    if (fig=='#' and own<0) or (fig=='b' and own>0):fig='n'
    return fig+'3'

def expand(text,key):
    if ':'not in text:return text
    from figures import keyinfo
    sig=keyinfo(key)[0]
    def replacement(match):
        name,fig=match.groups()
        return name+':'+'-'.join(third(name,part,sig)for part in fig.split('-'))
    return SINGLE.sub(replacement,text)

def shared(read):
    @wraps(read)
    def interpret(*args,**kwargs):
        m=kwargs.get('meter',3)
        if type(m)in (int,float) and m in (2,3,4):kwargs['meter']=f'{int(m)}/4'
        return read(*args,**kwargs)
    return interpret
