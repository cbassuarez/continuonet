"""Contact-specific minimum release ticks already required by MR09.verify."""
def promises(rows):
    limits={}
    def require(tick,pitch,end):
        key=tick,pitch
        limits[key]=max(limits.get(key,0),end)
    for row in rows:
        hit=row.get('close07',{})
        if hit.get('result')!='played':continue
        require(hit['onsets'][-1],hit['keys'][-1],hit['end'])
        path=row.get('clausula09')
        if path:
            for t,u,m in path['held_at_start']:
                require(t,m,min(u,path['boundary']))
            for t,u,m,*_ in path['extension']:
                require(t,m,u)
    return limits
