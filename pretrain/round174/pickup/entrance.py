"""Offer a lighter pickup, then a single renewed support, before issuing a take."""
from functools import wraps
from . import landing, drafts, change
from .rank import clear, rating, WEIGHTS


def perform(read):
    @wraps(read)
    def play(*args, **kw):
        protected=kw.pop('pickup_protected',False)
        text=args[0] if args else kw.get('text')
        if (protected or not isinstance(text,str) or '|' not in text or
                kw.get('projection') or kw.get('breath') or kw.get('study') or
                kw.get('instrument','harpsichord')!='harpsichord' or not kw.get('florid',1)
                or kw.get('light') or (kw.get('rh_options') or {}).get('omit')):
            return read(*args,**kw)
        import reader, voice15
        from r122 import speak122
        before=speak122.before.current()
        def prepare(p,i,events):
            return landing.prepare(p,i,before(p,i,events))

        with reader._LOCK, speak122.before.using(prepare):
            slots=[]
            with drafts.drafts(slots,True):
                base,offers=landing.first(read,args,kw)
            if not base['structure'][0]['beat']:
                return base
            try:
                plans=change.options(base)
                if plans:
                    for choice in change.select(base,plans,kw)[:3]:
                        trial,blocked,_=change.test(read,args,kw,base,slots,choice)
                        if not blocked:
                            return trial
                if not offers or clear(base,offers[0]):
                    return base
                ranked=sorted(offers,key=lambda r:-rating(r,WEIGHTS))[:2]
                for offer in ranked:
                    trial,_=landing.second(read,args,kw,base,offer)
                    if trial is not base:
                        return trial
                keys={(n['tick'],n['pitch']) for n in base['fingering']['assignments'] if n['track']==2}
                for offer in ranked:
                    if (offer['at'],offer['m']) in keys:
                        trial=drafts.trial(read,args,kw,base,offer,slots)
                        if trial is not base:
                            return trial
                return base
            except (voice15.Blocked,reader.NoReading,ValueError):
                return base
    return play
