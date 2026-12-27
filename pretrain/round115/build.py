"""Build R115 from the pinned R114 source archive."""
from pathlib import Path
from hashlib import sha256
import sys,json,zipfile
D=Path(__file__).resolve().parent
L=D.parents[1]/'local'/D.name
sys.path.insert(0,str(D.parent))
from round025.build import edit,hashes,seal
BASE=L.parent/'round114/player-25c6734a4a3c.zip'
PIN='209c5562b089221db98194dad4d8a280e36247d46480ec2062edb3d4d6646067'
def stage(p):
    assert sha256(BASE.read_bytes()).hexdigest()==PIN
    with zipfile.ZipFile(BASE)as z:
        files=json.loads(z.read('r114/manifest.json'))['files']
        z.extractall(p,sorted(files))
    assert hashes(p)==files
    (p/'r115').mkdir()
    reader=p/'reader.py'
    for x,y in [('ContinuoNet R114','ContinuoNet R115'),('def round114(','def round115('),
        (' = round114\n',' = round114 = round115\n'),
        ('verified23 = verified114 =','verified23 = verified115 = verified114 ='),("model='R114'","model='R115'")]:
        edit(reader,x,y)
    st=p/'r024/strokes/strokes24.py'
    edit(st,"trace['model']!='R114'","trace['model']!='R115'")
    edit(st,'untreated R114 reference','untreated R115 reference')
    for k in ('upbeat115','joined115'):
        (p/'r115'/(k+'.py')).write_bytes((D/(k+'.py')).read_bytes())
    edit(p/'figures.py','    return dict(text=text,key=key,sig=sig,tonic=tonic,inferred=inferred,events=events,slots=slots,length=t,meter=meter)',"""    from r115 import upbeat115
    offset=upbeat115.opening(ts,events,t,meter)
    if offset:upbeat115.align(slots,offset,meter)
    return dict(text=text,key=key,sig=sig,tonic=tonic,inferred=inferred,events=events,slots=slots,length=t,meter=meter)""")
    edit(p/'decisions.py',"""    sources=[score]*passes
    if finish:sources.append(read(finish,key,meter))
    line=' | '.join(q['text'] for q in sources)""","""    from r115 import upbeat115
    sources,line=upbeat115.sources(score,passes,read(finish,key,meter) if finish else None,meter)""")

    # Keep the identity of ordinary returns, including existing continuation records.
    edit(p/'r106/form106.py',"""    return fingerprint([p['time_signature'],[[m-root,ticks(d),seq[j]]for j,(m,t,d,_)in
        enumerate(p['bass'][a:b],a)]])""","""    data=[p['time_signature'],[[m-root,ticks(d),seq[j]]for j,(m,t,d,_)in
        enumerate(p['bass'][a:b],a)]]
    phase=next((ticks(s['beat'])for s in p['structure']if s['event']==a),0)
    if phase:data.append(phase)
    return fingerprint(data)""")
    passage=p/'r113/passage113.py'
    edit(passage,'d=s.d,pcs=s.pcs,b=s.b)for s in e.sl]','d=s.d,pcs=s.pcs,b=s.b,beat=s.beat)for s in e.sl]')
    edit(passage,'def bass(score,j,period,unit,compound):','def bass(score,j,period,unit,compound,offset=0):')
    edit(passage,"(round(s['on']*960)%(period*unit))","((round(s['on']*960)+offset)%(period*unit))")
    edit(passage,"    def lower(k):return bass(score,k,period,w,sig[0]in (6,9,12))","""    offset=round(p.env.sl[0].beat*960)
    def lower(k):return bass(score,k,period,w,sig[0]in (6,9,12),offset)""")

    # A truncated preview need not end on the other complementary half.
    # When the left hand re-parses it, use the reader's already verified beat.
    edit(p/'r104/bass104.py',"                slots=figures.read(p['expanded'],p['sig'],p['meter'])['slots']", """                slots=figures.read(p['expanded'],p['sig'],p['meter'])['slots']
                if p['structure'][0]['beat']:
                    for slot,written in zip(slots,p['structure'],strict=True):slot.beat=written['beat']""")
    # Both learned forecasts and the division planner see the written phase.
    f=p/'r110/prefix110.py'
    edit(f,"    if type(record)is dict and set(record)=={'meter','words','trim'}:", """    if type(record)is dict and set(record)=={'meter','words','trim','phase','edge'}:
        from r115 import joined115
        dim=size(record['meter'])if type(record['meter'])is list else None
        if dim and joined115.check(body,record,*dim):return record
    if type(record)is dict and set(record)=={'meter','words','trim'}:""")
    edit(f,"if state and list(sig)==state.get('meter'):","if state and 'phase' not in state and list(sig)==state.get('meter'):")
    edit(f,'def predict(sig,period,cells,current,trim):','def predict(sig,period,cells,current,trim,origin=0):')
    edit(f,'k+period*int(trim)','k+origin+period*int(trim)')
    edit(f,'    prior,trim=history(sig)',"""    phase=round(player.env.sl[0].beat*960)
    if phase:
        from r115 import joined115
        return joined115.forecast(player,sig,period,w,phase)
    prior,trim=history(sig)""")
    edit(f,'    # A pickup or partial measure on a new request has no known first phase.','    # Preserve metrical memory across a complete return only.')
    edit(f,'    prev,trim=history(sig)',"""    phase=round(p['structure'][0]['beat']*960)
    if phase:
        from r115 import joined115
        return joined115.issue(p,join,sig,period,w,phase)
    prev,trim=history(sig)""")
    edit(f,"            state=validate(state_of(req.get('after')))","""            from r115 import joined115
            state=joined115.prior(state_of(req.get('after')))""")
    edit(p/'r110/divide110.py','if p.a%w or p.b-p.a<w:', 'if (p.a+round(p.env.sl[0].beat*960))%w or p.b-p.a<w:')

    # Keep absolute onset times. A leading pulse fraction is never a
    # complete observation to this local listener.
    f=p/'meter12.py'
    edit(f,'        self.offset=0',"""        self.offset=0
        self.phase115=0
        self.opening=round(e.sl[0].beat*960)""")
    edit(f,'(t-self.start)%(self.period*self.unit)','(t-self.start+self.phase115*self.unit)%(self.period*self.unit)')
    edit(f,'dict(enumerate(self.history))','dict(enumerate(self.history,self.phase115))')
    edit(f,'        self.start=t\n        self.offset=t-self.width*self.cycle',"""        initial=self.opening if s.local==0 and t==self.width*self.cycle else 0
        self.start=t+(-initial)%self.unit
        self.phase115=((initial+self.start-t)//self.unit)%self.period
        self.offset=t-self.width*self.cycle""")
    edit(f,'self.size=max(1,math.ceil((self.width-self.offset)/self.unit))',"""self.size=self.phase115+max(1,math.ceil((self.width-self.offset-self.start+t)/self.unit))""")
    edit(p/'voice12.py','            a=len(history)','            a=len(history)+L.phase115')
    edit(p/'r056/shape56.py','    j=len(history)','    j=len(history)+listener.phase115')
    edit(p/'passage26.py','        self.edges=memory8.cuts(env.qlen,env.meter)',"""        from r115 import upbeat115
        self.edges=upbeat115.edges(env,memory8.cuts)""")
    edit(p/'passage26.py','        if n not in (3,4) or abs(n-(b-a))>1e-6:return None',"""        if self.env.sl[0].beat and abs(b-a-self.env.meter)>1e-6:return None
        if n not in (3,4) or abs(n-(b-a))>1e-6:return None""")
    edit(p/'passage26.py','            if (beats in (3,4) and abs(b-a-beats)<1e-6 and abs(t-a)<1e-6):',"""            full=not e.sl[0].beat or abs(b-a-e.meter)<1e-6
            if (full and beats in (3,4) and abs(b-a-beats)<1e-6 and abs(t-a)<1e-6):""")
    edit(p/'variation.py','        self.edges=mm.cuts(env.qlen,env.meter)',"""        from r115 import upbeat115
        self.edges=upbeat115.edges(env,mm.cuts)""")
    edit(p/'variation.py','meter=env.meter,previous=diag,boundaries=self.guards,**args)','meter=env.meter,previous=diag,boundaries=self.guards,phase=env.sl[0].beat,**args)')
    edit(p/'rhythm.py','previous=None,boundaries=()):','previous=None,boundaries=(),phase=0):')
    edit(p/'rhythm.py','if abs(a/width-round(a/width))','if abs((a+phase)/width-round((a+phase)/width))')
    for f in (p/'rhythm.py',p/'pulse9.py'):
        edit(f,'strong=abs(a%meter)','strong=abs((a+phase)%meter)')
        edit(f,"prior['quarter_position'][int(a)%4]","prior['quarter_position'][int(a+phase)%4]")
        edit(f,'abs(a-round(a))>.1','abs(a+phase-round(a+phase))>.1')
    f=p/'pulse9.py'
    edit(f,'boundaries=(),*,kb,base):','boundaries=(),*,kb,base,phase=0):')
    edit(f,'rng,mode,meter,previous,boundaries)','rng,mode,meter,previous,boundaries,phase)')
    edit(f,"rng,'straight',meter,previous,boundaries)","rng,'straight',meter,previous,boundaries,phase)")
    edit(f,'adapter.center(ratio/(1+ratio),width,a,meter,bpm,path)','adapter.center(ratio/(1+ratio),width,a+phase,meter,bpm,path)')
    doc=p/'README.md'
    doc.write_text("# R115 · Keep the opening upbeat in phase across a repeat and an open return.\n\n"+doc.read_text())
if __name__=='__main__':
    p=seal(stage,L,PIN,'115')
    spec=dict(source=p.name,parent=PIN,checkpoint=json.loads((p/'r115/manifest.json').read_bytes())['sha256'],
              after_sha256=sha256(p.with_suffix('.zip').read_bytes()).hexdigest())
    (D/'candidate.json').write_text(json.dumps(spec,indent=1)+'\n')
    print(p)
