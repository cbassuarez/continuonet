"""Keep the decision to move even if the desired contour cannot be voiced."""
def remember(s,base):
    for i,t in s.targets.items():
        if i in s.intents or base['voicelines'][i]['action']!='base':continue
        line=[n for n in base['actions']if n['i']==i and n['hand']=='R'and n['kind']=='strand']
        if len(line)>1:s.intents[i]=dict(kind='strand',bind=False)
    return s

def requested(i,events):
    from r083 import intent83
    q=intent83.prior(i)
    if not q or q['kind']=='quiet' or q['bind']:return False
    return not any(h=='R'and k in ('strand','head','ornament','tremolo')
                   for _,_,_,h,k,_ in events)

def gate(i,events,take,preserve,row):
    if take or preserve is not None:return True
    if requested(i,events):
        row['renew85']=True
        return True
    return False
