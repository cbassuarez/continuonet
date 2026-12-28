// node dev/practice/bow_test.mjs 8856 8857
// node dev/practice/bow_test.mjs --inspect    # recheck saved WAVs offline
// Use the same issued R115 viol contacts in two independently mounted samplers.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile, writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const root = fileURLToPath(new URL('../../', import.meta.url));
const out = resolve(root, 'local/instrument_practice/bow_contact');
const site = process.env.CONTINUONET_SITE || resolve(root, '../cbassuarez.github.io');
const digest = bytes => createHash('sha256').update(bytes).digest('hex');
const input = await readFile(resolve(out, 'issued.json'));
const source = JSON.parse(input);
const audit = JSON.parse(await readFile(resolve(out, 'contact.json')));
assert.equal(digest(input), audit.issuedSHA256);
assert.equal(source.source, audit.control);
const fs = 44100;
const tests = audit.rows.filter(r => r.kind === 'close');
const changed = new Set(tests.map(r => r.piece + '/' + r.i));
assert.equal(tests.length, audit.altered);
// Negative controls whose preceding attack is itself unchanged.
for (const kind of ['slur', 'detached', 'other']) {
  tests.push(...audit.rows.filter(r => r.kind === kind &&
    !changed.has(r.piece + '/' + r.prev)).slice(0, 10));
}
const phrases = [
  ['Gaillarde', 'Gaillarde', 73, 82],
  ['Leonarda', 'Isabella Leonarda, Sonata duodecima', 0, 3],
  ['Siciliana', 'Siciliana', 117, 124]
].map(([name, piece, start, stop]) => {
  const notes = source.readings[piece].notes.slice(start, stop);
  const turns = tests.filter(r => r.piece === piece && r.kind === 'close' && r.i >= start && r.i < stop);
  assert.ok(turns.length && turns.every(r => r.prev >= start));
  const begin = notes[0][1], end = Math.max(...notes.map(n => n[2]));
  return {name, piece, start, stop, begin, end, notes, turns:[...new Set(turns.map(r => r.on - begin))]};
});
const cases = tests.map(r => {
  const list = source.readings[r.piece].notes;
  assert.equal(list[r.i][1], r.on);
  // Include the prior stroke's own predecessor. A second reversal in a
  // chain must hear the first one's adjusted body, even in a dry check.
  const prior = list.slice(0, r.prev).findLast(n => ((n[3] >> 1) & 7) === r.course);
  const notes = [prior, list[r.prev], list[r.i]].filter(Boolean);
  return {notes, file:r.file};
});
async function mounted(port, expected) {
  assert.ok(Number.isInteger(port) && port >= 8850 && port <= 8859);
  const base = 'http://127.0.0.1:' + port + '/labs/continuonet/';
  async function get(name) {
    const response = await fetch(base + name, {redirect:'error'});
    assert.ok(response.ok, name);
    return Buffer.from(await response.arrayBuffer());
  }
  const info = JSON.parse(await get('checkpoint.json'));
  assert.ok(info.practice && info.recordings.viol && info.checkpoint);
  const js = digest(await get('strings.js'));
  assert.equal(js, expected);
  return {base, session:info.session, checkpoint:info.checkpoint, js, audio:digest(await get('audio.js')), bank:info.recordings.viol};
}

// Executes inside a muted page on its own origin. Only OfflineAudioContext is used.
async function render({cases, phrases, fs}) {
  const {Strings} = await import('./strings.js');
  const {Keyboard} = await import('./audio.js');
  const all = [...cases,...phrases].flatMap(r => r.notes.map(n => n[0]));
  const bank = new Strings(new OfflineAudioContext(1, 1, fs), 'viol');
  await bank.load(new Set(all));
  const use = board => Object.assign(board, {ready:bank.ready, notes:bank.notes});
  const encode = buf => {
    const bytes = new Uint8Array(buf);
    let s = '';
    for (let i=0; i<bytes.length; i+=16384) s += String.fromCharCode(...bytes.subarray(i,i+16384));
    return btoa(s);
  };
  const dry = [];
  for (const {notes, file} of cases) {
    const [,on] = notes.at(-1), priorOff = notes.at(-2)[2];
    const start = Math.floor(notes[0][1]*fs) / fs;
    const c = new OfflineAudioContext(1, Math.ceil((on-start+.11)*fs), fs);
    const board = use(new Strings(c,'viol'));
    const files = notes.map(([m,a,b,tag]) => board.note(m,a-start,b-start,c.destination,tag));
    if (files.at(-1) !== file) throw Error('Unexpected bow recording');
    const x = (await c.startRendering()).getChannelData(0);
    function db(t, seconds) {
      const i = Math.round((t-start)*fs), n = Math.floor(seconds*fs);
      if (i < 0 || i+n > x.length) throw Error('Incomplete window');
      let power = 0;
      for (let j=i; j<i+n; j++) power += x[j]**2;
      return 10*Math.log10(power/n);
    }
    const reference = db(priorOff-.115,.060);
    const dip = Math.min(...Array.from({length:21}, (_,i) => db(on-.020+i*.005,.020))) - reference;
    const slice = x.slice(Math.round((priorOff-start-.115)*fs),Math.round((on-start+.10)*fs));
    const sha = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',slice.buffer)),
      n => n.toString(16).padStart(2,'0')).join('');
    dry.push({files, reference, dip, sha});
  }
  const wet = [];
  for (const {notes, begin, end} of phrases) {
    const n = Math.ceil((end-begin+1.4)*fs);
    const c = new OfflineAudioContext(2,n,fs);
    const voice = new Keyboard(c,'viol');
    use(voice.strings);
    const files = notes.map(([m,a,b,tag]) => voice.note(m,a-begin,b-begin,tag));
    const y = await c.startRendering();
    let peak = 0;
    const pcm = new Int16Array(2*n);
    for (let channel=0; channel<2; channel++) {
      const x = y.getChannelData(channel);
      for (let i=0; i<n; i++) {
        peak = Math.max(peak,Math.abs(x[i]));
        const fade = Math.min(1,(n-i-1)/(.09*fs));
        pcm[2*i+channel] = Math.round(x[i]*32767*fade);
      }
    }
    wet.push({files, peak, pcm:encode(pcm.buffer)});
  }
  return {dry, wet};
}

function wav(pcm) {
  const h = Buffer.alloc(44);
  h.write('RIFF'); h.writeUInt32LE(36+pcm.length,4); h.write('WAVEfmt ',8);
  h.writeUInt32LE(16,16); h.writeUInt16LE(1,20); h.writeUInt16LE(2,22);
  h.writeUInt32LE(fs,24); h.writeUInt32LE(fs*4,28);
  h.writeUInt16LE(4,32); h.writeUInt16LE(16,34); h.write('data',36);
  h.writeUInt32LE(pcm.length,40);
  return Buffer.concat([h,pcm]);
}

// Apply the same dry contact windows to the complete stereo room mix.
// Simultaneous turns with the same prior release share one measurement.
function inspect(clip, data) {
  assert.equal(digest(data),clip.sha256);
  assert.deepEqual(wav(data.subarray(44)).subarray(0,44),data.subarray(0,44));
  const second = Math.round(fs*clip.second);
  const n = second-Math.round(.65*fs);
  assert.equal(data.length,44+4*(second+n));
  assert.ok(data.subarray(44+4*n,44+4*second).every(x => x===0));
  function db(base,start=0,length=n) {
    const k = Math.round(start*fs);
    assert.ok(k>=0 && k+length<=n);
    let power = 0;
    for (let i=44+(base+k)*4, end=i+length*4; i<end; i+=2)
      power += data.readInt16LE(i)**2;
    assert.ok(power>0);
    return 10*Math.log10(power/(2*length*32768**2));
  }
  const rmsDbfs = [db(0),db(second)];
  const notes = source.readings[clip.piece].notes;
  const turns = [];
  for (const row of audit.rows) {
    if (row.kind!=='close' || row.piece!==clip.piece || row.i<clip.start || row.i>=clip.stop) continue;
    const on = row.on-clip.begin;
    const priorOff = notes[row.prev][2]-clip.begin;
    if (turns.some(t => t.on===on && t.priorOff===priorOff)) continue;
    const dipDb = [0,second].map(base => {
      const ref = db(base,priorOff-.115,Math.floor(.060*fs));
      return Math.min(...Array.from({length:21},(_,i) =>
        db(base,on-.020+i*.005,Math.floor(.020*fs)))) - ref;
    });
    turns.push({on,priorOff,dipDb});
  }
  assert.deepEqual([...new Set(turns.map(t=>t.on))],clip.turns);
  return {rmsDbfs, turns};
}

const report = resolve(out,'browser.json');
if (process.argv[2]==='--inspect') {
  const prior = JSON.parse(await readFile(report));
  assert.equal(prior.issued,audit.issuedSHA256);
  assert.equal(prior.fs,fs);
  for (const clip of prior.clips) {
    assert.ok(phrases.some(p => p.name+'-bow-pair.wav'===clip.file));
    clip.room = inspect(clip,await readFile(resolve(out,clip.file)));
    console.log(clip.file,JSON.stringify(clip.room));
  }
  await writeFile(report,JSON.stringify(prior,null,2)+'\n');
  process.exit(0);
}

const control = await mounted(Number(process.argv[2] || 8856), audit.control);
const trial = await mounted(Number(process.argv[3] || 8857), audit.candidate);
// Both previews must match. Replay the original issued contacts directly,
// even when the current preview has a newer inference checkpoint.
assert.equal(control.checkpoint, trial.checkpoint);
assert.equal(control.audio, trial.audio);
assert.equal(control.bank, trial.bank);
const pup = createRequire(resolve(site, 'package.json'))('puppeteer-core');
const browser = await pup.launch({headless:true,pipe:true,executablePath:process.env.CHROME_PATH ||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  args:['--mute-audio','--disable-background-networking','--disable-extensions']});
const renders = [], errors = [];
try {
  for (const {base} of [control,trial]) {
    const page = await browser.newPage();
    page.on('pageerror', e => errors.push(String(e)));
    await page.goto(base+'checkpoint.json');
    renders.push(await page.evaluate(render,{cases,phrases,fs}));
    await page.close();
  }
} finally {
  await browser.close();
}
assert.deepEqual(errors,[]);
const [before,after] = renders;
const checked = tests.map((row,i) => {
  const a = before.dry[i], b = after.dry[i];
  assert.deepEqual(a.files,b.files);
  assert.ok(Number.isFinite(a.dip) && Number.isFinite(b.dip));
  assert.equal(a.sha !== b.sha, row.kind === 'close', row.piece + '/' + row.i);
  return {piece:row.piece, index:row.i, kind:row.kind, before:a, after:b,
    discrepancyDb:Math.max(Math.abs(row.before.dip-a.dip),Math.abs(row.after.dip-b.dip))};
});
const close = checked.filter(r => r.kind === 'close');
const stats = ['before','after'].map(which => {
  const dips = close.map(t => t[which].dip).sort((a,b) => a-b);
  return {median:dips[Math.floor(dips.length/2)], belowMinus12:dips.filter(db => db < -12).length};
});
const errorDb = Math.max(...checked.map(t => t.discrepancyDb));
console.log({changed:close.length, controls:checked.length-close.length, stats, errorDb});
assert.ok(stats[1].belowMinus12 < stats[0].belowMinus12 && stats[1].median > stats[0].median);
const clips = [];
for (const [i,{notes,...phrase}] of phrases.entries()) {
  const a = before.wet[i], b = after.wet[i];
  assert.deepEqual(a.files,b.files);
  assert.ok(a.files.every(Boolean));
  const x = Buffer.from(a.pcm,'base64'), y = Buffer.from(b.pcm,'base64');
  assert.ok(a.peak>0 && b.peak>0 && Math.max(a.peak,b.peak)<1 && x.length===y.length);
  const gap = Buffer.alloc(4*Math.round(.65*fs));
  const file = phrase.name+'-bow-pair.wav';
  const data = wav(Buffer.concat([x,gap,y]));
  let first, energy = 0, difference = 0;
  for (let j=0;j<x.length;j+=2) {
    const t = Math.floor(j/4)/fs;
    const sample = x.readInt16LE(j), delta = y.readInt16LE(j)-sample;
    if (first==null && Math.abs(delta)>1) first=t;
    if (phrase.turns.some(at => t>=at && t<at+.20)) {
      energy += sample*sample;
      difference += delta*delta;
    }
  }
  // Difference signal energy relative to the control, not a volume change.
  const changeDb = 10*Math.log10(difference/energy);
  assert.ok(first>=phrase.turns[0]-1/fs && first<phrase.turns[0]+.035 && Number.isFinite(changeDb));
  await writeFile(resolve(out,file),data);
  const second = (x.length+gap.length)/(4*fs);
  const clip = {...phrase,file,second,first,changeDb,peak:[a.peak,b.peak],files:a.files,sha256:digest(data)};
  clip.room = inspect(clip,data);
  clips.push(clip);
  console.log(file,{second,first,changeDb});
}
await writeFile(report, JSON.stringify({control,trial,issued:audit.issuedSHA256,
  issuedCheckpoint:source.checkpoint, fs, stats, errorDb, clips, checked},null,2)+'\n');
