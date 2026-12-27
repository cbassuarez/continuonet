"""Revalidate the sealed R048 ordinary-hand tests and the hearing record."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from confirm import confirm,read,save,digest

def load(key):return read(D/(key+'.json'))

def main():
    result=confirm(D,48,['reader.py','r024/strokes/strokes24.py','r030/measured30.py',
                   'r047/bass47.py','r048/upper48.py'],'continuonet-upper-strokes',7)
    info=result['checkpoint']
    key=info['checkpoint']
    contact=load('contact/counts048')
    transfer=load('transfer/results')
    guard=load('guard/'+key[:12])
    assert guard['archive']==info['model']==contact['archive']==transfer['R048']['archive']
    assert len(guard['pairs'])==33 and guard['isolation']['cancel']==['plain','explicit']
    assert sum(x['status']=='explicit' for x in guard['pairs'])==18
    active=contact['public']['active']
    assert active['calls']==264 and active['exact_offer']==active['explicit']==59
    assert active['exact_control']==active['declined']==205 and contact['public']['off']['exact_control']==44
    assert not active['changed_other_history'] and not active['failed_joins']
    hearing=load('contact/projection048')
    assert hearing['projection']==dict(explicit=59,host_activity=38,ordinary=44,unchanged=249)
    assert all(x['earlier_choice']==x['replay_choice'] for x in hearing['affected_offers'])
    assert not transfer['plain_differences']
    active=transfer['R048']['active']
    assert active['isolated']==active['n']==64 and active['idle_exact']==60
    assert active['after']['complete']==active['after']['held']==48 and active['after']['support80']==39
    assert all(transfer['R048'][k]['idle_exact']==12 for k in ('off','protected'))
    assert load('roll/checks')['results']==digest(D/'roll/results.json')
    result.update(transfer=active['after'],projection=hearing['projection'])
    save(D,result)
if __name__=='__main__':main()
