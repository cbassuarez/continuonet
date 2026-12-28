"""Serve an in-memory opt-in player. Do not edit the pinned player, sample bank or sibling site."""
import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STUDY = ROOT / 'pretrain/instrument_practice'
SITE = Path(os.environ.get('CONTINUONET_SITE',ROOT.parent / 'cbassuarez.github.io')).resolve()
sys.path[:0] = [str(HERE), str(HERE.parent)]
from checkpoint import PLAYER, ROUND, candidate
import serve, form_patch, source_patch, recordings

PASSAGGI=os.environ.get('CONTINUONET_PASSAGGI')=='1'
UPBEAT=ROUND in ('115','120')
NATIVE_PASSAGES=ROUND=='120'
WRITTEN=os.environ.get('CONTINUONET_SPEAK')=='2'
FIGURE=os.environ.get('CONTINUONET_FIGURE')=='1'
HANDOFF=os.environ.get('CONTINUONET_HANDOFF')=='1'
PLACEMENT=os.environ.get('CONTINUONET_PLACEMENT')=='1'
STRAIN_PLACEMENT=os.environ.get('CONTINUONET_STRAIN_PLACEMENT')=='1'
BALANCE=os.environ.get('CONTINUONET_BALANCE')=='1'
PAIRED=os.environ.get('CONTINUONET_PAIRED')=='1'
ANCHOR_BASS=os.environ.get('CONTINUONET_ANCHOR_BASS')=='1'
EXCHANGE=os.environ.get('CONTINUONET_EXCHANGE')=='1'
RESOUND=os.environ.get('CONTINUONET_RESOUND')=='1'
FORECAST=os.environ.get('CONTINUONET_FORECAST')=='1'
PAIRED_THIRD=os.environ.get('CONTINUONET_PAIRED_THIRD')=='1'
if PAIRED_THIRD and not FORECAST:
    raise ValueError('A simultaneous third requires the advance decay comparison')
if FORECAST and not RESOUND:
    raise ValueError('The advance decay test requires CONTINUONET_RESOUND=1')
if (EXCHANGE or RESOUND) and (not PAIRED or ANCHOR_BASS or EXCHANGE and RESOUND):
    raise ValueError('Choose one room trial over paired mode in the original position')
if ANCHOR_BASS and not PAIRED:
    raise ValueError('The register comparison requires CONTINUONET_PAIRED=1')
if PAIRED and not BALANCE:
    raise ValueError('The paired trial requires CONTINUONET_BALANCE=1')
if BALANCE and not HANDOFF:
    raise ValueError('The sounding chord trial requires CONTINUONET_HANDOFF=1')
BOW_BARS=os.environ.get('CONTINUONET_BOW_BARS')=='1'
BOW_REST=os.environ.get('CONTINUONET_BOW_REST')=='1'
if BOW_REST and not BOW_BARS:
    raise ValueError('Bow rest accounting requires CONTINUONET_BOW_BARS=1')
if STRAIN_PLACEMENT and not PLACEMENT:
    raise ValueError('The binary dance trial requires CONTINUONET_PLACEMENT=1')
if BOW_BARS and not UPBEAT:
    raise ValueError('Written viol bar indices require the pickup-aware practice player')
if PLACEMENT and not HANDOFF:
    raise ValueError('The pulse trial requires CONTINUONET_HANDOFF=1')
if HANDOFF and not FIGURE:
    raise ValueError('The handoff study requires CONTINUONET_FIGURE=1')
if FIGURE and not WRITTEN:
    raise ValueError('The figure study requires CONTINUONET_SPEAK=2')
SPEAK=WRITTEN or os.environ.get('CONTINUONET_SPEAK')=='1'
BOW_RHYTHM=os.environ.get('CONTINUONET_BOW_RHYTHM')=='1'
SLUR=os.environ.get('CONTINUONET_SLUR')=='1'
INSIDE=os.environ.get('CONTINUONET_INSIDE')=='1'
SECOND=os.environ.get('CONTINUONET_SECOND') in ('1','guard')
REALLOCATE=os.environ.get('CONTINUONET_SECOND')=='1'
UNISSON=os.environ.get('CONTINUONET_UNISSON')=='1'
SUSTAIN=os.environ.get('CONTINUONET_SUSTAIN') in ('1','2')
DECLICK=os.environ.get('CONTINUONET_DECLICK')=='1'
if DECLICK and os.environ.get('CONTINUONET_SUSTAIN')!='2':
    raise ValueError('The G string repair requires the measured SUSTAIN=2 trial')
if SUSTAIN and not SLUR:
    raise ValueError('The recorded sustain trial requires CONTINUONET_SLUR=1')
if UNISSON and not SECOND:
    raise ValueError('Doubled unisons require CONTINUONET_SECOND=guard or 1')
if SECOND and not INSIDE:
    raise ValueError('Second course requires CONTINUONET_INSIDE=1')
if INSIDE and not SLUR:
    raise ValueError('The upper-course trial requires CONTINUONET_SLUR=1')
ENTRANCE=os.environ.get('CONTINUONET_ENTRANCE') in ('1','2')
LAST_RESORT=os.environ.get('CONTINUONET_ENTRANCE')=='2'
REPRISE=os.environ.get('CONTINUONET_REPRISE')=='1'
if REPRISE and not LAST_RESORT:
    raise ValueError('Pickup recall requires CONTINUONET_ENTRANCE=2')
if ENTRANCE and not WRITTEN:
    raise ValueError('The entrance proposal is only for the R120 speaking study')
if SLUR and not BOW_RHYTHM:
    raise ValueError('Use the recorded slur trial with CONTINUONET_BOW_RHYTHM=1')
if BOW_RHYTHM and not WRITTEN:
    raise ValueError('Use the bowed timing study with CONTINUONET_ROUND=120 CONTINUONET_SPEAK=2')
if SPEAK and not NATIVE_PASSAGES:
    raise ValueError('The chord renewal trial requires CONTINUONET_ROUND=120')
if PASSAGGI and ROUND!='115':
    raise ValueError('The open-note trial requires CONTINUONET_ROUND=115')


def instruments(files):
    edit = serve.edit
    files['practice/pedal.py']=(HERE/'pedal.py').read_bytes()
    call='p = reader.chains(**c, school=school, florid=florid, light=sorted(light), projection=project)'
    modules = ['hands.py','viol_gesture.py','bow_return.py','meter_profile.py','opportunity.py','string_player.py',
               'hands.json','time.json','rhythm.json','divisions.json']
    if UPBEAT:
        modules.extend(['pedal_improv.py','pedal_prior.json'])
        if PASSAGGI:
            modules.extend(['passaggi.py','passaggio_model.json','cell_timing.json'])
        if SPEAK:
            modules.append('speaking.py')
        if WRITTEN:
            modules.append('written_pedal.py')
        if FIGURE:
            modules.append('figure_support.py')
        if HANDOFF:
            modules.extend(['handoff.py','handoff_levels.json'])
        if PLACEMENT:
            modules.append('placement.py')
        if STRAIN_PLACEMENT:
            modules.append('strain_placement.py')
        if BALANCE:
            modules.extend(['inner_balance.py','intent_hold.py'])
        if PAIRED:
            modules.append('paired_balance.py')
        if ANCHOR_BASS:
            modules.append('bass_anchor.py')
        if EXCHANGE or RESOUND:
            modules.extend(['exchange.py','exchange_levels.py','exchange_levels.json'])
        if RESOUND:
            modules.append('resound.py')
        if FORECAST:
            modules.extend(['forecast.py','forecast.json'])
        if PAIRED_THIRD:
            modules.append('paired_third.py')
        if BOW_BARS:
            modules.append('bow_bars.py')
        if INSIDE:
            modules.extend(['inside_return.py','inside_phase.py','inside_weights.json'])
        if SECOND:
            modules.extend(['second_course.py','second_guard.py','second_rank.py','second_weights.json'])
        if UNISSON:
            modules.extend(['unisson.py','unisson_levels.json'])
        edit(files,'bridge.py',call,
             'p = pedal_improv.read(c, school, florid, light, project, hands, silent, section)')
    else:
        edit(files,'bridge.py',call,'''with pedal.support(dict(c, hands=hands, silent=silent, section=section)) as occupied:
                p = reader.chains(**c, school=school, florid=florid,
                                  light=sorted(light | occupied), projection=project)''')
    for name in modules:
        files['practice/'+name]=(STUDY/name).read_bytes()
    modules.append('pedal.py')
    if ENTRANCE:
        files['practice/suspension.py']=(HERE/'suspension.py').read_bytes()
        modules.append('suspension.py')
    # Load the extra projection modules alongside the unchanged, verified reader.
    marker="py.FS.writeFile('/player/bridge.py', await (await bridge).text());"
    edit(files,'worker.js',marker,marker+"""
  await Promise.all("""+json.dumps(modules)+""".map(async name => {
    const file = await fetch(new URL('./practice/' + name, import.meta.url));
    if (!file.ok) throw new Error('Cannot load ' + name);
    py.FS.writeFile('/player/' + name, await file.text());
  }));""")
    files['bridge.py'] += b"""
import string_player
import pedal
_keyboard = realize

def realize(config):
    return string_player.realize(config, _keyboard)
"""
    if UPBEAT:
        edit(files,'bridge.py','import pedal\n','import pedal\nimport pedal_improv\n')
        if BOW_BARS:
            import bow_clock
            bow_clock.install(files,edit)
            if BOW_REST:
                import viol_transition_patch
                viol_transition_patch.install(files,edit)
        edit(files,'bridge.py','return string_player.realize(config, _keyboard)',
             'return pedal_improv.realize(config, string_player.realize, _keyboard)')
        if BOW_RHYTHM:
            edit(files,'bridge.py','import string_player\n','import string_player\nfrom functools import partial\n')
            edit(files,'bridge.py','pedal_improv.realize(config, string_player.realize, _keyboard)',
                 'pedal_improv.realize(config, partial(string_player.realize, bow_rhythm=True), _keyboard)')
        if INSIDE:
            edit(files,'bridge.py','import string_player\n','import string_player, inside_return\n')
            edit(files,'bridge.py','partial(string_player.realize, bow_rhythm=True)',
                 'partial(string_player.realize, bow_rhythm=True, interior=inside_return.refine)')
        if SECOND:
            edit(files,'bridge.py','import string_player, inside_return\n',
                 'import string_player, inside_return, second_course\n')
            scope='project' if REALLOCATE else 'guard'
            edit(files,'bridge.py','interior=inside_return.refine)',
                 f'interior=inside_return.refine, second=second_course.{scope})')
            if UNISSON:
                edit(files,'bridge.py','import string_player, inside_return, second_course\n',
                     'import string_player, inside_return, second_course, unisson\n')
                edit(files,'bridge.py',f'second=second_course.{scope})',
                     f'second=second_course.{scope}, unisson=unisson.offer)')
    if PASSAGGI or NATIVE_PASSAGES:
        edit(files,'bridge.py','p = pedal_improv.read(', 'p = _passage_read(')
        files['bridge.py']+=b"""
import passaggi

def _passage_read(c, school, florid, light, project, hands, silent, section):
    args = c, school, florid, light, project, hands, silent, section
    if (not pedal_improv.KEYBOARD.get() or hands or silent or light or section
            or not .5 <= florid <= 1 or c.get('style') not in ('air', 'unspecified')):
        return pedal_improv.read(*args)
    with passaggi.policy(florid):
        original = pedal_improv.propose
        def spacious(config):
            v = original(config)
            if v is None:
                return None
            # Withdraw only the practice planner's extra light mask. The
            # figures themselves and their obligations remain in the score.
            text, _, changed, src = v
            return text, set(), changed, src
        with pedal_improv.patch.object(pedal_improv, 'propose', spacious):
            return pedal_improv.read(*args)
"""
        if NATIVE_PASSAGES:
            # Only relax our planner's light mask. R120 already implements
            # the long-note policy in its own allocator and hand reader.
            edit(files,'bridge.py','import passaggi\n','')
            edit(files,'bridge.py','with passaggi.policy(florid):','with reader._LOCK:')
            assert 'practice/passaggi.py' not in files
    if SPEAK:
        edit(files,'bridge.py','p = _passage_read(', 'p = _speak_read(')
        files['bridge.py']+=b"""
import speaking

def _speak_read(c, school, florid, light, project, hands, silent, section):
    args = c, school, florid, light, project, hands, silent, section
    if (not pedal_improv.KEYBOARD.get() or hands or silent or light or section
            or c.get('rh_options') or c.get('upper') or c.get('stroke') or c.get('pince')):
        return _passage_read(*args)
    with speaking.policy(florid,c.get('style','unspecified')):
        return _passage_read(*args)
"""
        if WRITTEN:
            edit(files,'bridge.py','import speaking\n','import speaking, written_pedal\n')
            edit(files,'bridge.py',"with speaking.policy(florid,c.get('style','unspecified')):",
                 "with speaking.policy(florid,c.get('style','unspecified')), written_pedal.policy(florid):")
        if FIGURE:
            edit(files,'bridge.py','import speaking, written_pedal\n',
                 'import speaking, written_pedal, figure_support\n')
            edit(files,'bridge.py','written_pedal.policy(florid):',
                 'written_pedal.policy(florid), figure_support.policy(c,florid):')
        if HANDOFF:
            edit(files,'bridge.py','import speaking, written_pedal, figure_support\n',
                 'import speaking, written_pedal, figure_support, handoff\n')
            edit(files,'bridge.py','figure_support.policy(c,florid):',
                 'figure_support.policy(c,florid), handoff.policy(c,florid):')
            files['bridge.py']+=b'\nreader.chains = handoff.guarded(reader.chains)\n'
            if PLACEMENT:
                files['bridge.py']+=b'import placement\nreader.chains = placement.guarded(reader.chains)\n'
            if STRAIN_PLACEMENT:
                files['bridge.py']+=b'import strain_placement\n_form = strain_placement.guarded(_form)\n'
            if BALANCE:
                files['bridge.py']+=b'import inner_balance\nreader.chains = inner_balance.guarded(reader.chains)\n'
            if PAIRED:
                edit(files,'bridge.py','handoff.policy(c,florid):',
                     'handoff.policy(c,florid), paired_balance.policy():')
                files['bridge.py']+=b'import paired_balance\n'
            if ANCHOR_BASS:
                files['bridge.py']+=b'import bass_anchor\nreader.chains = bass_anchor.guarded(reader.chains)\n'
            if EXCHANGE:
                files['bridge.py']+=b'import exchange\nreader.chains = exchange.guarded(reader.chains)\n'
            if PAIRED_THIRD:
                files['bridge.py']+=b"import resound, forecast, paired_third\nresound.METHOD = 'pair'\nreader.chains = paired_third.guarded(reader.chains)\n"
            elif FORECAST:
                files['bridge.py']+=b'import resound, forecast\nreader.chains = resound.guarded(reader.chains,forecast)\n'
            elif RESOUND:
                files['bridge.py']+=b'import resound\nreader.chains = resound.guarded(reader.chains)\n'
        if LAST_RESORT:
            edit(files,'bridge.py','        r = json.loads(_read(part, section=True))',
                 '        r = _with_resolution(part)')
            files['bridge.py']+=b'''

def _with_resolution(part):
    from copy import deepcopy
    import suspension
    # Preserve every successful ordinary retry and its exact return history.
    # _read consumes configuration fields. Keep the incoming hand untouched.
    ordinary = json.loads(_read(deepcopy(part), section=True))
    if ('continued hand' not in ordinary.get('error','')
            or not (part.get('continuation') or {}).get('after')):
        return ordinary
    with reader._LOCK, suspension.entrance():
        resolved = json.loads(_read(deepcopy(part), section=True))
    return ordinary if 'error' in resolved else resolved
'''
        elif ENTRANCE:
            entry = ("def _speak_read(c, school, florid, light, project, hands, silent, section):\n"
                     "    args = c, school, florid, light, project, hands, silent, section\n")
            edit(files,'bridge.py',entry,entry+'''    if section and (c.get('continuation') or {}).get('after'):
        import suspension
        with reader._LOCK, suspension.entrance():
            return _passage_read(*args)
''')
    if HANDOFF:
        levels=json.loads(files['practice/handoff_levels.json'])
        if (serve.sha(files['instrument.json']) != levels['mapping'] or
                any(serve.sha(files[f'samples/{name}.mp3']) != fingerprint
                    for name,fingerprint in levels['samples'].items())):
            raise ValueError('The handoff study requires the measured keyboard bank and mapping')
    compile(files['bridge.py'],'bridge.py','exec')
    edit(files,'address.js',"instrument: params.get('i') === 'harpsichord'",
         "instrument: params.get('i') === 'viol' ? 'viol' : params.get('i') === 'harpsichord'")
    files['strings.js']=(HERE/'strings.js').read_bytes()
    if UPBEAT:
        files['control-strings.js']=files['strings.js']
        original=files['strings.js'].decode()
        release=original[original.index('function releaseAt'):original.index('export class Strings')]
        edit(files,'strings.js',release,(HERE/'release.js').read_text()+'\n')
        edit(files,'strings.js','const [tail, correlation] = releaseAt(',
             'const [tail, correlation, scale] = releaseAt(')
        edit(files,'strings.js','right[j] = gain*f;', 'right[j] = gain*f*scale;')
        if SPEAK:
            import bow_patch
            bow_patch.install(files,edit)
            if SLUR:
                bow_patch.slur(files,edit)
            if UNISSON:
                levels=json.loads(files['practice/unisson_levels.json'])
                helper=(HERE/'unisson_balance.js').read_text()
                edit(files,'strings.js','export class Strings',
                     'const unissonLevels = '+json.dumps(levels['pairs'])+';\n'+helper+'\nexport class Strings')
                edit(files,'strings.js','contact.connect(bus);',
                     'contact.connect(bus);\n    unissonBalance.call(this, bus, contact, key, tag, on, row);')
    files['baseline.js']=files['plain/audio.js']
    for prefix in ('','plain/'):
        audio=prefix+'audio.js'
        edit(files,prefix+'index.html','<title>', '<title>Practice · ')
        files[audio]=b"import { Strings, chamber } from './strings.js';\n"+files[audio]
        edit(files,audio,'into.connect(dry).connect(squeeze);','chamber(c, into, dry, squeeze);')
        edit(files,audio,'this.out.connect(finish(context));',"""this.out.connect(finish(context));
    if (instrument === 'viol') {
      this.input = this.out;
      this.strings = new Strings(context, instrument, this.input);
    }""")
        edit(files,audio,'async load(keys, octaves = true) {',"""async load(keys, octaves = true) {
    if (this.strings) return this.strings.load(keys);""")
        edit(files,audio,'note(m, on, off, octave, bus = this.input) {',"""note(m, on, off, octave, bus = this.input) {
    if (this.strings) return this.strings.note(m, on, off, bus, octave);""")
        edit(files,prefix+'script.js','steps.forEach((chord, i) => chord.forEach',
             'if (!board.strings) steps.forEach((chord, i) => chord.forEach')
    files['checkpoint.js']=files['checkpoint.js'].replace(b'reading.trace?.sections ?',b'(reading.trace?.sections || reading.trace?.grips) ?')


def snapshot(site=SITE):
    files,adapter,info=serve.snapshot(site,PLAYER,None,whole=True)
    assert adapter is None and info['checkpoint']==candidate['checkpoint']
    files['presets.js']=(HERE/'presets.js').read_bytes()
    form_patch.install(files,serve.edit)
    if UPBEAT:
        import upbeat_bridge
        assert info.get('upbeat')
        upbeat_bridge.install(files,serve.edit)
        files['presets.js']+=b'\n'+(HERE/'pickup_dances.js').read_bytes()
        if NATIVE_PASSAGES:
            files['presets.js']+=b'\n'+(HERE/'courante.js').read_bytes()
        serve.edit(files,'form.js',"sections[k]).join(' | ')", "sections[k]).join(preset.form.pickup ? ' ' : ' | ')")
    source_patch.install(files,serve.edit)
    instruments(files)
    if UPBEAT:
        info['pedalPrior']=serve.sha(files['practice/pedal_prior.json'])
    info["recordings"]=recordings.install(files,serve.edit)
    files['bridge.py']+=recordings.position_index(files)
    if UNISSON:
        if info['recordings'].get('viol')!=json.loads(files['practice/unisson_levels.json'])['bank']:
            raise ValueError('The doubled strings require the measured viol recordings')
        files['bridge.py']+=recordings.unisson_index(files)
    if HANDOFF:
        levels=json.loads(files['practice/handoff_levels.json'])
        if (serve.sha(files['instrument.json']) != levels['mapping'] or
                any(serve.sha(files[f'samples/{name}.mp3']) != fingerprint
                    for name,fingerprint in levels['samples'].items())):
            raise ValueError('The handoff study requires the measured keyboard bank and mapping')
    if SUSTAIN:
        import sustain_patch
        soften=os.environ.get('CONTINUONET_SUSTAIN')=='2'
        sustain_patch.install(files,serve.edit,soften)
        if DECLICK:
            import allemanda_click
            allemanda_click.install(files,serve.edit)
        if soften:
            info['sustainRepair']=serve.sha(files['strings.js'])
        info['sustain']=sustain_patch.INDEX
    if EXCHANGE or RESOUND:
        reference=json.loads(files['practice/exchange_levels.json'])
        if any(serve.sha(files[path])!=digest for path,digest in reference['sources'].items()):
            raise ValueError('The exchange trial requires the calibrated room and instrument')
        info['exchange' if EXCHANGE else 'resound']=serve.sha(files['practice/exchange_levels.json'])
        if FORECAST and json.loads(files['practice/forecast.json'])['parent']!=info['resound']:
            raise ValueError('Long key measurements refer to a different calibration')
    if REPRISE:
        import reprise_patch
        reprise_patch.install(files,serve.edit)
    compile(files['bridge.py'],'bridge.py','exec')
    info.update(baseSession=info.pop('session'),practice=True,
                transportBridge=serve.sha(files['bridge.py']),catalog=serve.sha(files['presets.js']))
    del files['checkpoint.json']
    info['session']=serve.fingerprint(files | {'identity':json.dumps(info,sort_keys=True).encode()})
    files['checkpoint.json']=json.dumps(info,indent=2).encode()
    return files,info


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port',type=int,default=8850)
    args=parser.parse_args()
    files,info=snapshot()
    with serve.Server(('127.0.0.1',args.port),serve.Handler) as server:
        server.host='127.0.0.1:'+str(server.server_port)
        server.files,server.adapter,server.info=files,None,info
        print(f"http://{server.host}{serve.LAB}  {info['session']}",flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__=='__main__':
    main()
