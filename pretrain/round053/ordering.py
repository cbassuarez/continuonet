"""Keep the arrival trial after preparation, ordinary memory and automated timing."""
def integrate(player,edit):
    reader=player/'reader.py'
    edit(reader,'@answer38.planned(_LOCK)\n','')
    edit(reader,'@bass47.ordered(_LOCK)','@answer38.planned(_LOCK)\n@bass47.ordered(_LOCK)')
    # A restore request can still inventory displaced activity, but its
    # presence must never change which contacts the ordinary player saves.
    edit(player/'r040/return40.py',"answer38._RESTORE.get() is not None or 'hand28'","'hand28'")
    mod=player/'r038/answer38.py'
    edit(mod,"if (kw.get('clauses') or kw.get('breath') or any(","""if (kw.get('clauses') or kw.get('breath') or
                (type(kw.get('continuation')) is dict and 'recall' in kw['continuation']) or any(""")
    edit(mod,"""            need(0<i<len(p['structure']),'no arrival')""","""            need(0<i<len(p['structure']),'no arrival')
            # Do not revise a cause of the ordinary answer or replace an
            # already certified change in the upper attack schedule.
            memory=trace.get('memory42',{})
            need(memory.get('status')!='accepted' or p['structure'][i]['event']>memory['event'],
                 'committed memory')
            need('strokes24' not in trace,'committed upper timing')""")
    edit(mod,"""        join(q,g,orig,notes,request,projection)
        trace['evidence']""","""        join(q,g,orig,notes,request,projection)
        from r030 import measured30
        prior=measured30.checked(join29.state_of(request.get('after')))
        measured30.commit(q,prior)
        trace['evidence']""")
