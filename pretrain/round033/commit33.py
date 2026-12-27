"""Protect the exact end contact MR09.verify will require. Shared by every reading."""
def required(row,tick,pitch):
    hit=row.get('close07',{})
    return hit.get('result')=='played' and (tick,pitch)==(hit['onsets'][-1],hit['keys'][-1])
