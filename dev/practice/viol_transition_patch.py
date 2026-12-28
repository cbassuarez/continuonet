"""Opt-in native/worker experiment for the rest between two verified readings.

Apply to a snapshot after the bow bar adapter. No transport or note edits.
"""


def install(files, edit):
    path = 'practice/string_player.py'
    edit(files, path, '    for i in range(limit):\n        memory.begin(i)', '''    # The transport adds the incoming rest before this request. Later rests
    # are already in the section offsets of the assembled bass. Neither is
    # an extension of the last written note.
    joins = result.get('trace',{}).get('sections',[])
    pause = {r['first']:r['pause_ms']/1000 for r in joins if r['first']}
    pause[0] = result.get('join29',{}).get('pause_ms',0)/1000
    for i in range(limit):
        if pause.get(i):
            viol=viol_gesture.rest(viol,pause[i])
            elapsed+=pause[i]
        memory.begin(i)''')
    edit(files, path, "        require(b>a and slot in parts,'Missing bass position')",
         """        if pause.get(i+1):
            b-=pause[i+1]
        require(b>a and slot in parts,'Missing bass position')""")
    compile(files[path],path,'exec')
