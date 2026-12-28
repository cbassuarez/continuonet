"""Practice proposal for an ABACA harpsichord gavotte. Appended to bridge.py.

Remember how the last quarter of the first two pickups actually sounded.
Only a plain opening followed by a divided return offers an A3 restatement.
The first pickup note, downbeat, cadence and direction of travel stay free
of any request. Check the whole issued trial before replacing a reading.
"""


class _Reprise:
    def __init__(self, config, plan, phase):
        import pedal_improv
        self.history = []
        self.report = {}
        self.enabled = (
            pedal_improv.KEYBOARD.get() and config['instrument']=='harpsichord'
            and config['passes']==1 and plan['kind']=='rondeau'
            and ''.join(plan['order'])=='ABACA' and phase==2
            and config.get('style')=='gavotte' and config.get('meter')=='2/2'
            and 0 < config.get('florid',0) <= 1
            and not any(config.get(k) for k in ('finish','continuation','bass','hands','light',
                'silent','rh_options','upper','stroke','pince','clauses','opening','repeat')))

    @staticmethod
    def cue(reply):
        """One heard grip vs a subdivision. Ignore short spreading of a grip."""
        join = reply['join29']
        body = join['after']['body']
        origin = body['starts'][-1]
        attacks = [r['tick']-origin-960 for r in body['physical']['rows']
                   if r['hand']=='R' and r['track']==2 and 960<=r['tick']-origin<1920]
        if 2<=len(attacks)<=3 and max(attacks)<320:
            return 'plain'
        if len(attacks)>=4 and max(attacks)>=320:
            return 'divided'
        return 'other'

    def read(self, part, index, native):
        if not self.enabled or index not in (0,2,4):
            return native(part)
        import figures,reader
        if not index:
            slots = figures.read(part['text'],part['key'],4)['slots']
            if (len(slots)<3 or any(s.part or s.event!=i or s.d!=1 or s.beat!=i+2
                                     for i,s in enumerate(slots[:2])) or slots[2].beat!=0):
                self.enabled = False
                return native(part)
        if index!=4:
            reply = native(part)
            if 'error' not in reply:
                self.history.append(self.cue(reply))
            return reply
        self.report = dict(heard=list(self.history))
        if self.history!=['plain','divided']:
            return native(part)
        # Capture only the native proposal actually approved for this return.
        # _with_resolution takes a copy before the bridge consumes its fields.
        from unittest.mock import patch
        import play, voice15
        from r071 import respond71
        with reader._LOCK:
            plans = []
            chains,perform,original = reader.chains,play.perform,respond71.anchor
            def collect(*args,**kwargs):
                plan = chains(*args,**kwargs)
                plans.append(plan)
                return plan
            with patch.object(reader,'chains',collect):
                base = native(part)
            if ('error' in base or len(plans)!=1 or base['seed']!=part['seed'] or
                    self.cue(base)!='divided' or base['variation'][0]['previous']!=2 or
                    not base['join29']['after']['body']['closed']):
                return base
            old = plans[0]
            clock = [v['mpb'] for v in old['trajectory']]
            choices = [(v['action'],v['mode']) for v in old['trajectory']]
            def fixed(*args,**kwargs):
                if kwargs.get('clock33') is None:
                    kwargs['clock33'] = clock
                return perform(*args,**kwargs)
            def anchor(i):
                pinned = original(i)
                return pinned if pinned is not None else choices[i]
            self.report['asked'] = True
            try:
                # Request the native plain option before the new hand is made.
                # The same seed, incoming hand and clock are mandatory.
                with patch.object(reader,'chains',collect),patch.object(play,'perform',fixed), \
                        patch.object(respond71,'anchor',anchor):
                    fresh = native(dict(part,tries=1,light=[1]))
                if 'error' in fresh or len(plans)!=2 or self.cue(fresh)!='plain':
                    self.report['declined'] = 'native'
                    return base
                reason = self.check(base,fresh,old,plans[-1])
                if reason:
                    self.report['declined'] = reason
                    return base
            except (ValueError,RuntimeError,IndexError,KeyError,AssertionError,voice15.Blocked) as e:
                self.report['declined'] = type(e).__name__
                return base
            self.report['restated'] = True
            return fresh

    @staticmethod
    def check(base,fresh,old,new):
        """Reject any new downstream pitch, division, transfer or cadence.

        On the first downbeat the same finger may adapt the attack or release
        of the same key by at most 30 ms. Subsequent contacts must be exact.
        """
        if any(base[k]!=fresh[k] for k in ('bass','length','seed')):
            return 'clock'
        if any(old[k]!=new[k] for k in ('structure','registration','bass','seed','time_signature')):
            return 'harmony'
        def path(p):
            return [(t['mpb'],t['action'],t['mode']) for t in p['trajectory']]
        if path(old)!=path(new):
            return 'choices'
        a,b=base['join29'],fresh['join29']
        if any(a[k]!=b[k] for k in ('before','keep','pause_ms','resolved')):
            return 'entrance'
        h,k=a['after']['body'],b['after']['body']
        if (h['starts']!=k['starts'] or h['physical']['tempo']!=k['physical']['tempo']
                or not k['closed']):
            return 'pulse'
        origin=h['starts'][-1]
        def exact(body):
            return [r for r in body['physical']['rows'] if r['hand']=='L'
                    or r['tick']<origin+960 or r['tick']>=origin+3840]
        if exact(h)!=exact(k):
            return 'outside'
        def arrival(body):
            return [r for r in body['physical']['rows'] if r['hand']=='R'
                    and origin+1920<=r['tick']<origin+3840]
        earlier,later=arrival(h),arrival(k)
        if len(earlier)!=len(later):
            return 'arrival count'
        import keyaudit
        time=keyaudit.clock(h['physical']['tempo'])
        for i,j in zip(earlier,later):
            if dict(i,tick=j['tick'],end=j['end'])!=j:
                return 'arrival hand'
            if any(abs(time(i[field])-time(j[field]))>30*960000 for field in ('tick','end')):
                return 'arrival time'
        return None
