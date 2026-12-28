"""Mount the continuity experiment without rewriting the original samples."""
from hashlib import sha256
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
CALIBRATION=HERE.parents[1]/'local/instrument_practice/sustain/calibration'
INDEX='7cca7574d03a0e57b37fb467055ca121ec8263e796e9b9685309b45c70885dd5'


def install(files, edit, soften=False):
    prefix='recorded/viol/'
    original=json.loads(files[prefix+'manifest.json'])
    data=(CALIBRATION/'sustain.json').read_bytes()
    audio=(CALIBRATION/'sustain.wav').read_bytes()
    if sha256(data).hexdigest()!=INDEX:
        raise ValueError('Rebuild the calibrated bow joins from the verified recordings')
    mapping=json.loads(data)
    strokes={r['file']:r['sha256'] for rows in original['notes'].values() for r in rows}
    if (strokes!={k:v['sample'] for k,v in mapping['files'].items()}
            or sha256(audio).hexdigest()!=mapping['audio'] or original['license']!=mapping['license']):
        raise ValueError('The bow restorations require the measured bass viol bank')
    files[prefix+'sustain.json']=data
    files[prefix+'sustain.wav']=audio
    helper=(HERE/'sustain.js').read_text()
    # Save rounds both endpoints relative to the performance start. Passing
    # the span here avoids depending on the current device's arbitrary clock.
    for audio_path in ('audio.js','plain/audio.js'):
        edit(files,audio_path,'note(m, on, off, octave, bus = this.input) {',
             'note(m, on, off, octave, bus = this.input, savedSpan) {')
        edit(files,audio_path,'this.strings.note(m, on, off, bus, octave);',
             'this.strings.note(m, on, off, bus, octave, savedSpan);')
        edit(files,audio_path,'this.start + off, octave, this.bus);',
             'this.start + off, octave, this.bus, (Math.round(off*200)-Math.round(on*200))/200);')
    for old,new in (
        ('export class Strings',helper+'\nexport class Strings'),
        ('this.notes = (await this.manifest).notes;',
         'this.notes = (await Promise.all([this.manifest,loadSustain(this)]))[0].notes;'),
        ('const row = sample(this.notes[key], g);','let row = sample(this.notes[key], g);'),
        ('const buffer = this.ready.get(row.file);','let buffer = this.ready.get(row.file);'),
        ('note(m, on, off, bus, tag=0) {',
         'note(m, on, off, bus, tag=0, savedSpan=(Math.round(off*200)-Math.round(on*200))/200) {'),
        ('const body = {buffer, row, offset, rate, level, on, off, duration, tag, key};',
         '''const held = sustainStroke(this.sustain, c, row, buffer, offset, rate, duration, savedSpan);
    if (held) ({row, buffer} = held);
    const body = {buffer, row, offset, rate, level, on, off, duration, tag, key};''')
    ):
        edit(files,'strings.js',old,new)
    if soften:
        edit(files,'strings.js','const continuous = new WeakMap();',
             (HERE/'sustain_soften.js').read_text()+'\nconst continuous = new WeakMap();')
        edit(files,'strings.js','    if (splice) {',
             '    softenTransient(meta.sample, src, x, fs);\n    if (splice) {')
