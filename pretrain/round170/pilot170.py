"""Install only on a privately mounted reader in a fresh process."""
from r122 import speak122
from r127 import space127
import couple170,dispatch170

def install(arm):
    assert arm in ('local','both','matched')
    ordinary=speak122.before
    def before(p,i,events):
        chosen=ordinary(p,i,events)
        proposed=couple170.propose(p,i,events,chosen)
        if arm=='both' and getattr(p,'window122',None)is None and not hasattr(p.env,'targets170'):
            from sparse170 import light
            proposed=light(p,i,chosen)
        if arm=='local' and i in getattr(p,'proposed170',{}):
            # Negative control. A dry check alone cannot protect the later music.
            spec={i:p.proposed170[i][1]}
            return couple170.realize(p,i,chosen,spec)
        return proposed
    speak122.before=before
    if arm=='local':return
    primary=space127.retry
    def rescue(run,args,config,result,problems):
        return primary(run,args,config,result,problems)or dispatch170.retry(run,args,config,result,None,(couple170,))
    space127.retry=rescue
