"""Read-only execution trace of the R033 MR09 refusals. No method replacements."""
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import stock,sealed

# Line numbers pinned by the sealed manifest. Observe the actual value on each
# side of the mutating instruction, retaining only final-take identities.
WRITES={274:'early15',282:'order15',304:'local_lift15'}


def inspect(cfg):
    import reader,voice15,mr09,keyaudit
    edits=[]
    requests=[]
    exceptions=[]
    def finger(frame,event,arg):
        pending=None
        def line(f,event,arg):
            nonlocal pending
            if pending:
                original,n,r,action=pending
                data=dict(operation=action,line=original[0],onset=original[1],pitch=original[2],
                          old=original[3],new=n['u'],editing_slot=r['slot'])
                edits.append((r,data))
                pending=None
            if event=='line' and f.f_lineno in WRITES:
                loc=f.f_locals
                n=loc['n']
                row=loc['row']
                record=(f.f_lineno,n['a'],n['m'],n['u'])
                pending=(record,n,row,WRITES[f.f_lineno])
            return line
        return line
    def conduct(f,event,arg):
        if event=='line' and f.f_lineno in (55,59):
            x=f.f_locals
            cause=x['f']
            item=dict(attempt=x['attempt'],error=cause['reason'],at=cause['tick'],trigger=x['i'],slot=x['j'])
            if f.f_lineno==55:
                item.update(mode='order15',onset=x['x'],pitch=x['m'],old=x['y'],new=x['u'])
            else:
                item['mode']='early15'
            requests.append((f,item))
        return conduct
    def verifier(frame,event,arg):
        if event!='exception' or not isinstance(arg[1],AssertionError):
            return verifier
        x=frame.f_locals
        piece=x['piece']
        log=piece['voicelines']
        row=x['line']
        notes,tempo,ppq=x['decoded']
        clock=keyaudit.clock(tempo)
        clauses=[]
        for line in log:
            h=line.get('close07')
            if not h or h.get('result')!='played':
                continue
            onsets=list(zip(h['onsets'],h['keys'],strict=True))
            last=onsets[-1]
            right=x['right']
            item=dict(slot=line['slot'],positive=all(right[t,k]>t for t,k in onsets),
                      final_expected=h['end'],final_actual=right[last])
            c=line.get('clausula09')
            if c:
                end=c['boundary']
                item.update(extension_count=len(c['extension']),
                            extension_exact=all(right[t,m]==u for t,u,m,*_ in c['extension']),
                            boundary_exact=right[last]==end,
                            arrival_positive=right[end,c['destination']]>end,holds=[])
                for t,u,k in c['held_at_start']:
                    floor=min(u,end)
                    actual=max(b for a,b,m,h in notes if (a,m)==(t,k))
                    applied=[q for r,q in edits if log[r['slot']] is r and q['onset']==t and q['pitch']==k]
                    support=dict(attack=t,pitch=k,original=u,floor=floor,actual=actual,
                            shortfall_ms=(clock(floor)-clock(actual))/(1000*ppq),edits=applied)
                    if floor>actual:
                        assert applied and applied[-1]['new']==actual
                        assert applied[0]['old']==u
                        assert all(p['new']==q['old'] for p,q in zip(applied,applied[1:]))
                        support['requests']=[req for f,req in requests if f.f_locals['p'].log is log
                            and any(req['mode']==q['operation'] and req['slot']==q['editing_slot']
                              and (req['mode']=='early15' or
                                   (req['pitch'],req['onset'],req['new'])==(k,t,q['new'])) for q in applied)]
                        assert support['requests']
                    item['holds'].append(support)
            clauses.append(item)
        exceptions.append(dict(line=frame.f_lineno,slot=row['slot'],clauses=clauses))
        return verifier
    def route(f,event,arg):
        if f.f_code is voice15.Player.finger.__code__:
            return finger(f,event,arg)
        if f.f_code is voice15.conduct.__code__:
            return conduct
        if f.f_code is mr09.verify.__code__:
            return verifier
        return None
    prior=sys.gettrace()
    sys.settrace(route)
    failure=None
    try:
        reader.chains(**cfg)
    except reader.NoReading as err:
        failure=err.args[1]
    finally:
        sys.settrace(prior)
    assert failure and len(failure)==1 and failure[0]['stage']=='MR09 committed motions'
    assert len(exceptions)==1,exceptions
    requests.clear()
    return dict(midi=failure[0]['sha256'],**exceptions[0])


def main():
    assert sealed.TAG=='sealed'
    pin=sealed.start()
    data=json.loads((stock.HERE/'repair-sealed.json').read_text())
    assert pin==data['checkpoint']
    output=[]
    for r in data['rows']:
        cfg=stock.config(r['grid'],r['meter'],r['seed'],style=r['style'])
        d=inspect(cfg)
        print(r['grid'],r['meter'],r['style'],d['line'],[q for c in d['clauses']
            for q in c.get('holds',[]) if q['actual']<q['floor']],flush=True)
        output.append(dict(r,**d))
    (stock.HERE/'lifts.json').write_text(stock.serial(dict(checkpoint=pin,rows=output),1)+'\n')


if __name__=='__main__':
    main()
