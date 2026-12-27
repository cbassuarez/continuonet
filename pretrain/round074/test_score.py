"""Small invented score fragments check the frozen edition reader."""
from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score74 import parse,Part

def attrs(div=4):
    return (f'<attributes><divisions>{div}</divisions><key><fifths>-3</fifths></key>'
            '<time><beats>3</beats><beat-type>4</beat-type></time></attributes>')

def note(name='C',dur=4,voice=1,staff=1,prefix='',suffix='',alter=0):
    return (f'<note>{prefix}<pitch><step>{name}</step><alter>{alter}</alter><octave>4</octave></pitch>'
            f'<duration>{dur}</duration><voice>{voice}</voice><staff>{staff}</staff>{suffix}</note>')

def bar(*children):return '<measure>'+''.join(children)+'</measure>'
def part(*measures):return '<part>'+''.join(measures)+'</part>'
def score(*parts):return '<score-partwise>'+''.join(parts)+'</score-partwise>'

class Edition(unittest.TestCase):
    def test_clock(self):
        before='<direction><direction-type><words>6</words></direction-type><offset>1</offset></direction>'
        sign='<figured-bass><figure><prefix>sharp</prefix><figure-number>3</figure-number></figure></figured-bass>'
        body=part(bar(attrs(),before,sign,note(),note('E',prefix='<chord/>',alter=-1),
                 '<backup><duration>4</duration></backup>',note('G',staff=2,voice=2),
                 '<forward><duration>8</duration></forward>'))
        q,(t,)=parse(score(body),True)
        self.assertEqual(q,960)
        self.assertEqual([(p.on,p.off,p.m)for p in t.keys],[(0,q,60),(0,q,63),(0,q,67)])
        self.assertEqual(t.bars[0].end,3*q)
        self.assertEqual(t.signs,[[0,0,0,'figure',['sharp3'],0],[240,0,1,'words','6']])
        self.assertEqual(Part.unpack(t.compact()),t)
    def test_changed_divisions(self):
        a=part(bar(attrs(4),note(dur=12)),bar(attrs(7),note(dur=21)))
        b=part(bar(attrs(2),note(dur=6)),bar(note(dur=6)))
        q,parts=parse(score(a,b))
        self.assertEqual(q,6720)
        self.assertEqual(parts[0].keys,parts[1].keys)
        self.assertEqual(parts[0].bars[-1].at,3*q)
    def test_tie_requires_time_and_pitch(self):
        left=bar(attrs(),note(suffix='<tie type="start"/>'))
        right=note(voice=2,suffix='<tie type="stop"/><notations><fermata/></notations>')
        q,(t,)=parse(score(part(left,bar(right))))
        self.assertEqual(len(t.keys),1)
        self.assertEqual(t.keys[0].off,q*2)
        self.assertEqual(t.keys[0].tied,1)
        self.assertEqual(t.keys[0].flags,['voice-change','renew:fermata'])
        for wrong in [right.replace('>C<','>D<'),right.replace('<staff>1','<staff>2'),
                      '<forward><duration>1</duration></forward>'+right]:
            with self.assertRaisesRegex(ValueError,'tie join'):parse(score(part(left,bar(wrong))))
        with self.assertRaisesRegex(ValueError,'open tie'):parse(score(part(left)))
    def test_grace_and_repeats(self):
        deco='<notations><ornaments><trill-mark/></ornaments><arpeggiate direction="down"/></notations>'
        close='<barline><repeat direction="backward"/></barline>'
        voice=note('E',suffix='<lyric><syllabic>end</syllabic><text>test.</text></lyric>'+deco)
        q,(t,)=parse(score(part(bar(attrs(),note('D',prefix='<grace slash="yes"/>'),voice,close))))
        self.assertEqual((len(t.keys),len(t.grace),len(t.bars)),(1,1,1))
        self.assertEqual(t.keys[0].lyric,'end!')
        self.assertFalse(t.signs)
        self.assertEqual(t.bars[0].repeat,['repeat:backward'])
        self.assertEqual(t.bars[0].short,-2*q)
        self.assertEqual(t.keys[0].flags,['spread:down','trill-mark'])
    def test_rejections(self):
        for name,fragment in [
            ('negative time','<backup><duration>1</duration></backup>'),
            ('duration',note(dur=0)),('transpose','<attributes><transpose/></attributes>'),
            ('chord',note(prefix='<chord/>')),('accidental',note(alter=-4)),
            ('tie conflict',note(suffix='<tie type="start"/><notations><tied type="stop"/></notations>'))]:
            with self.assertRaisesRegex(ValueError,name):
                parse(score(part(bar(attrs(),fragment))))
        with self.assertRaisesRegex(ValueError,'alignment'):
            parse(score(part(bar(attrs(),note())),part(bar(attrs(),note(dur=5)))))
if __name__=='__main__':unittest.main()
