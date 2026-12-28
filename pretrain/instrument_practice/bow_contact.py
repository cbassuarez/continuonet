"""Audit same-course bow contacts emitted by the R115 practice bridge."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
DEV = ROOT / "dev/practice"
HERE = Path(__file__).resolve().parent
OUT = ROOT / "local/instrument_practice/bow_contact"
sys.path.insert(0, str(DEV))


def capture():
    if os.environ.get("CONTINUONET_ROUND") != "115":
        raise ValueError("Capture requires CONTINUONET_ROUND=115")
    from passage_audit import load
    api, info = load(None)
    forms = json.loads(subprocess.check_output(
        ["node", DEV / "form_test.mjs", "--context"], cwd=ROOT,
        input=json.dumps(dict(instrument="viol", modules=api["modules"])), text=True))
    airs = json.loads(subprocess.check_output(
        ["node", DEV / "catalog_test.mjs", "--scores"], cwd=ROOT))
    readings = {}
    for name, req in (forms | airs).items():
        spec = dict(req, instrument="viol", seed=71102)
        r = json.loads(api["realize"](json.dumps(spec)))
        assert "error" not in r and r["seed"] == spec["seed"], (name, r.get("error"))
        readings[name] = dict(seed=r["seed"], sha256=r["sha256"], notes=r["notes"],
                              grips=r["trace"]["grips"])
        print(name, r["seed"], len(r["notes"]), flush=True)
    source = api["modules"]["strings.js"]
    payload = dict(**info, source=sha256(source.encode()).hexdigest(), readings=readings)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "issued.json").write_text(json.dumps(payload, separators=(",", ":")))


# Run the actual R115 module and selector with the prior dry source emulator.
# The original harness isolates every note. Keep a player/bus per performance
# instead, so the gain on a retiring course receives the next contact.
PLAYER = r"""
  return ([m,on,off,tag])=>{
    const first=voices.length;
    const name=player.note(m,on,off,ctx,tag);
    const contact=player.ringing.get(ctx).get((tag>>1)&7);
    return {name,contact,voices:voices.slice(first)};
  }
}
"""
WORKER = r"""
const source = JSON.parse(readFileSync(resolve(local,'bow_contact/issued.json')));
assert.equal(digest(alternate), source.source);
const helper = readFileSync(resolve(root,'dev/practice/bow_contact.js'),'utf8');
let modified=alternate;
for (const [a,b] of [
  ['export class Strings',helper+'\nexport class Strings'],
  ['const contact = c.createGain();','let previous; const contact = c.createGain();'],
  ['const previous = same.get(g.course);','previous = same.get(g.course);'],
  ['const offset = g.legato', 'const baseOffset = g.legato'],
  ['const [v,amp] = voice(on,offset);',
   'const offset = bowContact(previous, contact, key, tag, on, off, row, rate, baseOffset);\n    const [v,amp] = voice(on,offset);']
]){
  assert.equal(modified.split(a).length,2);
  modified=modified.replace(a,b);
}
const candidate=await load(modified);
function sound(stroke, t) {
  const g=stroke.contact.gain;
  const damp=t>g.damp?Math.exp(-(t-g.damp)/g.tau):1;
  return damp*(frame(stroke.voices[0],t)+frame(stroke.voices[1],t));
}
function db(energy) {
  return 10*Math.log10(Math.max(energy,1e-20));
}
function rms(x,t,w){
  const n=Math.floor(fs*w);
  let p=0;
  for(let i=0;i<n;i++) p+=sound(x,t+i/fs)**2;
  return db(p/n);
}
function compare(x,y,b,d,on){
  // Twenty ms bins measured every 5 ms, including the recorded decay and
  // actual contact muting. Do not mistake the incoming source for the mix.
  let dip=Infinity, crest=-Infinity, aa=0,ab=0,bb=0;
  for(let j=-4;j<=16;j++){
    const t=on+j*.005;
    let p=0;
    for(let i=0;i<882;i++){
      const k=t+i/fs;
      p+=(sound(x,k)+sound(y,k))**2;
    }
    dip=Math.min(dip,db(p/882));crest=Math.max(crest,db(p/882));
  }
  for(let i=0;i<4410;i++){
    const a=sound(x,b+i/fs), c=sound(y,on+i/fs);
    aa+=a*a; ab+=a*c; bb+=c*c;
  }
  const before=rms(x,d-.115,.060);
  return {dip:dip-before,crest:crest-before,before,early:rms(y,on,.025)-before,
          after:rms(y,on+.025,.060)-before,similarity:ab/Math.sqrt(aa*bb)};
}
let altered=0, count=0, rows=[];
for(const [piece,reading]of Object.entries(source.readings)){
  const {notes}=reading;
  const control=notes.map(strokes(trial,bank)), treatment=notes.map(strokes(candidate,bank));
  let last={};
  for(const [i,[key,on,off,tag]] of notes.entries()){
    const course=(tag>>1)&7, prev=last[course], old=control[i], next=treatment[i];
    const offset=old.voices[0].offset, now=next.voices[0].offset;
    assert.equal(old.name,next.name);
    assert.equal(JSON.stringify(old.contact.gain),JSON.stringify(next.contact.gain));
    for(const j of [0,1]){
      const a=old.voices[j], b=next.voices[j];
      for(const prop of ['buffer','time','stopAt'])assert.equal(a[prop],b[prop]);
      assert.equal(a.playbackRate.value,b.playbackRate.value);
      assert.equal(a.gain.level,b.gain.level);
      if(offset===now){
        assert.equal(a.offset,b.offset);
        assert.equal(JSON.stringify(a.gain),JSON.stringify(b.gain));
      }
    }
    count++;
    last[course]=i;
    if(prev===undefined){assert.equal(offset,now);continue;}
    const [m,b,d,t]=notes[prev], gap=on-d;
    const slur=!!(tag&64);
    const close=key===m && gap>=0 && gap<=.035 && !slur && ((tag^t)&1) && off-on>=.24;
    if(offset!==now){
      assert.ok(close && now>offset && now-offset<=.150001*next.voices[0].playbackRate.value);
      altered++;
    }
    if (gap>.13 || d-b<.115)continue;
    const kind=slur?'slur':close?'close':key===m?'detached':'other';
    const within=reading.grips.some(g=>g.strokes.slice(1).some(s=>Math.abs(s.on-on)<.000001));
    const before=compare(control[prev],old,b,d,on);
    const after=compare(treatment[prev],next,b,d,on);
    rows.push({piece,i,prev,key,tag,course,on,off,gap,within,kind,file:old.name,
               same:old.name===control[prev].name,offset,now,before,after});
  }
}
console.log(JSON.stringify({count,altered,files:samples.size,helper:digest(helper),
   control:digest(alternate),candidate:digest(modified),rows}));
}
"""


def measure():
    js = (HERE / "viol_signal.mjs").read_text()
    js = js[:js.index("function compare(")]
    js = js.replace("function sources(lib,m,d,tag,notes){", "function strokes(lib,notes){")
    js = js[:js.index("  const name=player.note")] + PLAYER + js[js.index("function frame("):]
    return json.loads(subprocess.check_output(
        ["node", "--input-type=module", "-e", js+WORKER], cwd=HERE))


def stats(rows):
    trough = np.array([[r[side]["dip"] for side in ("before", "after")] for r in rows])
    absolute = trough + np.array([[r[side]["before"] for side in ("before", "after")] for r in rows])
    correlation = np.array([[r[side]["similarity"] for side in ("before", "after")] for r in rows])
    return dict(contacts=len(rows), changed=sum(r["offset"] != r["now"] for r in rows),
                medianDb=np.median(trough, axis=0).round(3).tolist(),
                belowMinus12=(trough < -12).sum(axis=0).tolist(),
                minimumAbsoluteChangeDb=round(float(min(absolute[:, 1] - absolute[:, 0])), 3),
                identicalAttacks=(correlation > .99999).sum(axis=0).tolist(),
                worseByTwoDb=[(r["piece"], r["i"]) for r, pair in zip(rows, trough, strict=True)
                              if pair[1] < pair[0] - 2])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", action="store_true", help="Reissue all 19 readings from R115")
    args = parser.parse_args()
    if args.capture or not (OUT / "issued.json").exists():
        capture()
    result = measure()
    issued = (OUT / "issued.json").read_bytes()
    result["session"] = json.loads(issued)["session"]
    result["issuedSHA256"] = sha256(issued).hexdigest()
    rows = result["rows"]
    assert result["count"] == sum(len(r["notes"]) for r in json.loads(issued)["readings"].values())
    selected = [r for r in rows if r["kind"] == "close"]
    assert len(selected) == result["altered"] > 0
    groups = {"close": selected, "within": [r for r in selected if r["within"]],
              "between": [r for r in selected if not r["within"]]}
    groups.update({k: [r for r in rows if r["kind"] == k] for k in ("slur", "detached", "other")})
    result["groups"] = {k: stats(v) for k, v in groups.items() if v}
    (OUT / "contact.json").write_text(json.dumps(result, separators=(",", ":")))
    print(result["session"], result["count"], "contacts,", result["altered"], "changed")
    for name, values in result["groups"].items():
        print(name, values)


if __name__ == "__main__":
    main()
