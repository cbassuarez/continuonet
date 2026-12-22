"""Render accepted automatic realizations verbatim. Listening cues come from actual onsets."""
from hashlib import sha256
import json
from grounds import OUT,output
from schulenberg import Q,assess10,save,record

HANDS=OUT/'hands'
RUNS=json.loads((HANDS/'results.json').read_text())
TITLES={
 'fr-a-305':'Ascending spread','fr-a-306':'Descending spread','fr-a-207':'Coulé up',
 'fr-a-208':'Coulé down','it-gas-3':'Mordente · extra finger','it-gas-4':'Acciaccatura',
 'fr-c-asp':'Aspiration','fr-c-sus':'Suspension','de-ma-iv23a':'Turn from below',
 'de-js-09':'Quick step up','de-js-10':'Quick step down','de-ma-v05a':'Schneller',
 'de-ma-iv13':'Schleifer','fr-a-201':'Pincé · once','fr-a-202':'Pincé · twice',None:'Left plain'}
NAMES=['C','C♯','D','E♭','E','F','F♯','G','A♭','A','B♭','B']


def automatic(name,title,subtitle,description):
    case=RUNS[name]
    p=json.loads((HANDS/(name+'.json')).read_text())
    assert case['passed'] and sha256(assess10.encode(p)).hexdigest()==case['digest']
    _,sec=record.clock(p)
    cues=[]
    for cell in sorted(case['lines']+case['touches'],key=lambda c:c['slot']):
        uid=cell['id']
        if 'family' in cell:
            events=[(m,x,y) for x,y,m in cell['actual']]
            ns=' – '.join(NAMES[m%12] for m,x,y in events)
            pos=['lowest','middle','highest'][cell['rank']]
            text=f'The {pos} right-hand part plays {ns}.'
            if uid is None:
                text=f'The {pos} right-hand part stays on {ns}. The player declined an ornament.'
            else:
                gaps=[round(1000*(sec(b[1]/Q)-sec(a[1]/Q))) for a,b in zip(events,events[1:])]
                text+=' Time between attacks in ms · '+' / '.join(map(str,gaps))
        else:
            events=cell['actual']
            if uid in ['it-gas-4','it-gas-3']:
                m,a,b=events[-1]
                dur=round(1e3*(sec(b/Q)-sec(a/Q)))
                text=f'The extra {NAMES[m%12]} releases after {dur} ms. '
                text+=('The seventh F stays down across the change of bass.' if uid=='it-gas-4'
                       else 'The minor third continues to sound without another attack.')
            elif uid in ('fr-a-207','fr-a-208'):
                text='The '+('lower' if uid=='fr-a-207' else 'upper')+' note stays down through the passing tone. Both notes of the third ring together at the end.'
            elif uid in ('fr-c-asp','fr-c-sus'):
                high,a,b=max(events)
                prior=p['voicelines'][cell['slot']]['grip04']['original']
                x,y=next((x,y) for x,y,m,h,*_ in prior if h=='R' and m==high)
                if uid=='fr-c-asp': text=f'The player requested an earlier lift on the top {NAMES[high%12]}.'
                else:text=f'The top {NAMES[high%12]} enters {round(1000*(sec(a/Q)-sec(x/Q)))} ms later than planned.'
            else:
                text='The keys overlap in the order '+' – '.join(NAMES[m%12] for m,a,b in sorted(events,key=lambda v:v[1]))+'.'
        begin=.13+sec(min(x for m,x,y in events)/Q)
        cues.append(dict(label=TITLES[uid],start=round(max(.012,begin-.082),4),detail=text))
    return output(name,title,subtitle,description,p,cues)


def main():
    readings=[json.loads((OUT/'ground.json').read_text()),
        automatic('sixths-19','Schulenberg 3.8 · I','Sequences of sixths in C minor',
            'The player realizes the complete bass. Listen for the moving inner part, then the single lower turn in the lowest part of the right hand. Two cues mark places the player chose to leave plain.'),
        automatic('sixths-extra-122415','Schulenberg 3.8 · II','The same bass, a different hand position',
            'A second automatic take begins with a fleeting D against E♭. Later the player slides up through A♭ and near the close makes just one upper excursion on G. These are different improvisations.'),
        automatic('sevenths-122205','The tied seventh','When the bass changes under a held key',
            'One of six automatic takes on a short bass in C. The first seventh has the added fourth. Compare the next G chord near the end. The choice of take illustrates the rare contact.'),
        automatic('short-extra-122422','Two visits','A short sequence in G',
            'A close listen to the lower neighbour. The moving line touches F♯ exactly twice before settling on G.')]
    examples=json.loads((OUT/'examples.json').read_text())
    check=json.loads((OUT/'plates-audit.json').read_text())
    assert check['passed'] and check['inputs']['examples.json']==sha256((OUT/'examples.json').read_bytes()).hexdigest()
    save(OUT/'book.json',dict(readings=readings,examples=examples))


if __name__=='__main__':main()
