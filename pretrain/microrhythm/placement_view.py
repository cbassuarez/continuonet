"""Build the portable explanatory score from map.json and its named MP3 files."""
import argparse
import base64
import json
from pathlib import Path
from tempfile import TemporaryDirectory


def build(root):
    root = root.resolve()
    src = json.loads((root / 'map.json').read_text(encoding='utf-8'))
    data = {k:src[k] for k in 'title description tempo beatsPerBar bars seconds lead'.split()}
    data.update(tracks=[], notes=[])
    for track in src['tracks']:
        path = (root / track['mp3']).resolve()
        if not path.is_relative_to(root) or path.suffix.lower()!='.mp3' or not path.is_file():
            raise ValueError('Expected a local MP3 in this collection')
        data['tracks'].append(dict(name=track['name'], description=track['description'],
                                   audio=base64.b64encode(path.read_bytes()).decode('ascii')))
    fields = 'id voice beat duration key name role detail held layers played'.split()
    for note in src['notes']:
        n = {k:note[k] for k in fields}
        if n['voice'] not in range(4) or n['duration']<=0 or len(n['layers']) not in (0,3):
            raise ValueError(f"Check notes and scores on {n['id']}")
        if len(n['played'])!=len(data['tracks']):
            raise ValueError('One playback flag required per track')
        data['notes'].append(n)
    if not data['tracks'] or not data['notes'] or len({n['id'] for n in data['notes']})!=len(data['notes']):
        raise ValueError('Expected examples and uniquely identified notes')
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(',',':')).replace('<', r'\u003c')
    with TemporaryDirectory(dir=root) as work:
        path = Path(work)/'map.html'
        path.write_text(HTML.replace('__DATA__',payload),encoding='utf-8')
        path.replace(root/'map.html')
    print(f"Built {root/'map.html'} with {len(data['tracks'])} tracks and {len(data['notes'])} notes")


HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; media-src data:">
<title>Continuo · Ornament placement</title>
<style>
:root{--paper:#faf8ef;--ink:#232a25;--muted:#59615a;--green:#1b594f;--rust:#9b3b1f;--rule:#cfcfc0;--small:12px;--mono:ui-monospace,'SFMono-Regular',Consolas,monospace}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);font:15px/1.45 -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;color:var(--ink)}
main{max-width:1160px;margin:auto;padding:clamp(17px,3vw,38px) clamp(15px,4vw,48px)}
p,h1,h2{margin:0}
h1,h2{font:normal 46px/1.05 Georgia,serif;letter-spacing:-.035em}
h1{font-size:clamp(32px,4vw,48px);margin:16px 0 7px}
h2{font-size:clamp(25px,3vw,31px);margin:5px 0 9px}
p{max-width:90ch}
.flex,.pair,.tabs,.keys{display:flex;align-items:center;flex-wrap:wrap;gap:9px}
.pair{justify-content:space-between}
header{border-top:2px solid;padding:10px 0 18px}
.micro,.overline{font:var(--small)/1.35 var(--mono)}
.overline{letter-spacing:.095em;text-transform:uppercase;color:var(--green)}
.muted,.keys,footer{color:var(--muted);font-size:13px}
button,input{font:inherit;color:inherit;accent-color:var(--green);cursor:pointer;margin:0}
button{border:1px solid var(--rule);background:transparent;border-radius:5px;padding:8px 12px;font-size:14px}
button:hover{background:#eeeede;border-color:var(--green)}
button:focus-visible,input:focus-visible{outline:3px solid #a84117;outline-offset:3px;z-index:5}
.tabs{gap:4px}
.tabs button[aria-pressed=true],#play{background:var(--green);border-color:var(--green);color:white}
#play{min-width:92px;white-space:nowrap}
#transport{display:flex;gap:12px;align-items:center;border-block:1px solid var(--rule);padding:12px 0;flex-wrap:wrap}
#progress{flex:1;min-width:180px;display:flex;align-items:center;gap:9px}
#seek{min-width:0;width:100%;height:25px}
#time{white-space:nowrap}
#trackInfo{flex-basis:100%;margin-top:-4px}
#stageRow{padding:18px 0 12px}
#stages button{padding:6px 11px}
#stages button[aria-pressed=true]{background:var(--ink);border-color:var(--ink)}
.keys{gap:14px}
.key{display:inline-flex;gap:5px;align-items:center}
.dot{display:inline-block;width:14px;height:12px;border-radius:2px}
.hi{background:var(--green)}
.lo{background:#d7e3db}
.hatch{background:repeating-linear-gradient(120deg,#e9e4d8,#e9e4d8 4px,#bdb5a1 4px,#bdb5a1 5px)}
.mark{font-size:17px;color:var(--rust);line-height:1}
#score{display:grid;grid-template-columns:72px minmax(0,1fr);--row:61px;--label:28px;border-bottom:1px solid var(--rule)}
#parts{padding-top:var(--label);background:var(--paper)}
.part,.staff{height:var(--row);border-top:1px solid var(--rule);display:flex;align-items:center;position:relative}
.part{font:italic 17px Georgia,serif}
#scroll{overflow:auto;position:relative;overscroll-behavior-x:contain;scrollbar-width:thin}
#roll{position:relative}
#ruler{height:var(--label);position:relative;color:var(--muted)}
.unit{position:absolute;top:0;bottom:0;border-left:1px solid #222b2116;pointer-events:none}
.unit span{display:block;padding:4px 0 0 6px;font:12px var(--mono);white-space:nowrap}
.unit.bar{border-color:#7072608a;color:var(--ink)}
.staff:last-of-type{background:#a1997b0a}
#cursor{position:absolute;width:2px;top:0;bottom:0;background:var(--rust);z-index:6;pointer-events:none}
#cursor:before{content:'';position:absolute;top:0;left:-4px;border:5px solid transparent;border-top-color:var(--rust)}
.note{position:absolute;display:flex;align-items:center;justify-content:center;gap:5px;white-space:nowrap;padding:0 1px;border:0;height:34px;font-weight:600;font-size:13px;line-height:1;border-radius:4px}
.note .ordinal{font:11px var(--mono);opacity:.95}
.note.chosen{outline:2px solid var(--rust);outline-offset:2px;z-index:3}
.note:hover,.note:focus-visible{box-shadow:inset 0 0 0 2px var(--rust)}
.note:focus-visible{outline:3px solid var(--ink)}
.note.related{border-bottom:3px solid var(--rust)}
.note.decorated:after{content:'✦';position:absolute;right:1px;top:-9px;border-radius:50%;font:16px/18px Georgia,serif;width:18px;height:18px;background:var(--rust);color:white}
.note.bass:not(.hatch){background:#e7e1d2;color:#4e4431}
.note.hatch{color:#403d35}
.note.compact{font-size:11px;letter-spacing:-.05em}
.note.compact .ordinal{display:none}
#caption{padding:10px 0 15px;gap:6px}
#caption button,#jump{padding:5px 8px;font-size:13px;color:var(--green)}
#inspect{display:grid;grid-template-columns:1.05fr 1fr;gap:clamp(18px,5vw,62px);border-top:2px solid;padding:16px 0 22px}
#explain{font-size:14px}
#position{color:var(--rust)}
#ledger{margin:12px 0 8px;display:grid;gap:3px}
.ledgerRow{display:grid;grid-template-columns:60px 61px 1fr 72px;align-items:center;gap:7px;font-size:13px}
.barline{background:#ebe9df;height:10px;position:relative}
.barline:after{content:'';width:1px;height:14px;position:absolute;top:-2px;left:50%;background:#878e81}
.delta{height:100%;position:absolute}
.dim{opacity:.46}
#compare{margin-top:10px}
.other{border:0;border-top:1px solid var(--rule);display:grid;grid-template-columns:58px 41px minmax(0,1fr) auto;gap:6px;align-items:center;width:100%;text-align:left;padding:10px 6px;border-radius:0}
.other[aria-pressed=true]{background:#e9ede1;color:var(--green)}
.other .rank{text-align:right;white-space:nowrap}
#warning{color:var(--rust)}
footer{border-top:1px solid var(--rule);padding:12px 0}
@media(max-width:760px){
#score{grid-template-columns:57px minmax(0,1fr);--row:56px}
.part{font-size:15px}
#inspect{grid-template-columns:minmax(0,1fr)}
#tracks{flex-basis:100%;order:-1}
#tracks button{flex:1}
#stageRow{gap:12px;padding-top:13px}
.keys{gap:10px;font-size:12px}
#progress{min-width:130px}
#transport{gap:10px}
#caption .muted{font-size:0}
#caption .muted:after{content:'Swipe the score. Tap a note for its role.';font-size:12px}
#stages button{font-size:13px}
#play{min-width:82px}
}
</style>
</head>
<body>
<main>
<header>
<div class="pair"><div class="overline">Continuo · Ornament placement</div><div class="micro" id="meter"></div></div>
<h1 id="title"></h1>
<p id="description"></p>
</header>
<div id="transport">
<button id="play" type="button">▶ Play</button>
<div class="tabs" id="tracks" role="group" aria-label="Performance"></div>
<div id="progress"><input id="seek" type="range" min="0" step="0.01" value="0" aria-label="Playback position"><span class="micro" id="time"></span></div>
<p class="muted" id="trackInfo"></p>
<p id="warning" hidden role="alert"></p>
</div>
<div class="pair" id="stageRow">
<div class="tabs" id="stages" role="group" aria-label="Cumulative ranking stage"></div>
<div class="keys"><span class="key"><i class="dot hi"></i>Higher rank</span><span class="key"><i class="dot lo"></i>Lower</span><span class="key"><i class="dot hatch"></i>Held</span><span class="key"><b class="mark">✦</b>Decorated</span></div>
</div>
<div id="score">
<div id="parts" aria-hidden="true"></div>
<div id="scroll"><div id="roll"><div id="ruler"></div><div id="cursor" hidden></div></div></div>
</div>
<div id="caption" class="pair">
<div class="muted">Select a note or use the arrow keys. The ranking stage changes the display only.</div>
<div class="flex" id="links"></div>
</div>
<div id="inspect">
<section>
<div class="pair"><div class="micro" id="position"></div><button type="button" id="jump">▶ From here</button></div>
<h2 id="role" aria-live="polite"></h2>
<p id="explain"></p>
<div id="ledger"></div>
<p class="muted" id="hint"></p>
</section>
<section>
<div class="overline">Sounding together</div>
<div id="compare"></div>
<p class="muted" id="summary"></p>
</section>
</div>
<footer>Ranks compare attacks of equal written length in this phrase. Training matched notes within one movement and one voice. Comparing parts here is exploratory. The signed values show how each layer changes the score. A held note has no new attack to decorate.</footer>
</main>
<script>
'use strict';
const data=__DATA__;
const $=id=>document.getElementById(id);
const add=(parent,tag,cls='',text='')=>{let x=document.createElement(tag);x.className=cls;x.textContent=text;parent.append(x);return x};
const btn=(parent,text,fn,cls='')=>{let b=add(parent,'button',cls,text);b.type='button';b.onclick=fn;return b};
const parts=['Bass','Lower','Middle','Upper'],layers=['Meter','Figure','Line'];
const notes=data.notes.slice().sort((a,b)=>a.beat-b.beat||b.voice-a.voice),beats=data.bars*data.beatsPerBar;
const frac=b=>Math.round(b*1000)/1000, pct=b=>b/beats*100+'%',clock=s=>Math.floor(s/60)+':'+String(Math.floor(s%60)).padStart(2,'0');
const same=(x,y)=>Math.abs(x-y)<1e-6, at=b=>notes.filter(n=>n.beat<=b+1e-6&&n.beat+n.duration>b+1e-6);
const when=b=>'Bar '+(1+Math.floor(b/data.beatsPerBar))+' · beat '+frac(1+b%data.beatsPerBar);
const eligible=notes.filter(n=>n.layers.length);
for(const n of eligible){
 const peers=eligible.filter(x=>same(x.duration,n.duration));
 const score=(x,i)=>x.layers.slice(0,i+1).reduce((s,v)=>s+v,0);
 n.count=peers.length;n.ranks=layers.map((_,i)=>1+peers.filter(x=>score(x,i)>score(n,i)+1e-8).length);
}
const peak=Math.max(.001,...eligible.flatMap(n=>n.layers.map(Math.abs)));
const arrival=at(7.5).filter(n=>same(n.beat,7.5)&&n.layers.length);
let selected=arrival.find(n=>n.played.some(Boolean))||arrival[0]||eligible[0]||notes[0],stage=2,track=0;
$('title').textContent=document.title=data.title;
$('description').textContent=data.description;
$('meter').textContent=data.bars+' bars · '+data.beatsPerBar+'/4 · ♩ = '+data.tempo;
const audio=data.tracks.map((t,i)=>{
 let a=new Audio('data:audio/mpeg;base64,'+t.audio);a.preload='auto';
 a.onended=()=>{if(track===i)paint()};
 a.onerror=()=>{if(track===i)warn()};return a;
});
const seek=$('seek');seek.max=data.seconds;
function warn(){$('warning').hidden=false;$('warning').textContent='Playback could not start. Try Play again.'}
function play(){const a=audio[track];$('warning').hidden=true;a.play().catch(e=>{if(e.name!=='AbortError')warn()});paint()}
function toggle(){const a=audio[track];if(a.paused){if(a.ended)a.currentTime=0;play()}else{a.pause();paint()}}
function switchTo(i){
 const prev=audio[track],t=prev.currentTime,running=!prev.paused;prev.pause();track=i;audio[i].currentTime=t;
 if(running)play();refresh();paint();
}
$('play').onclick=toggle;
seek.oninput=()=>{audio[track].currentTime=+seek.value;paint()};
$('jump').onclick=()=>{audio[track].currentTime=Math.max(0,data.lead+selected.beat*60/data.tempo-.13);play()};
const trackTabs=data.tracks.map((t,i)=>btn($('tracks'),t.name,()=>switchTo(i)));
const stageTabs=['1  Meter','2  + Figure','3  + Line'].map((name,i)=>btn($('stages'),name,()=>{stage=i;refresh()}));
let frame;
function paint(){
 cancelAnimationFrame(frame);
 const a=audio[track],t=a.currentTime,b=(t-data.lead)*data.tempo/60;
 seek.value=t;$('time').textContent=clock(t)+' / '+clock(data.seconds);
 $('play').textContent=a.paused?'▶ Play':'Ⅱ Pause';
 $('cursor').hidden=b<0||b>=beats;$('cursor').style.left=pct(Math.max(0,Math.min(b,beats-.02)));
 if(!a.paused){reveal(b);frame=requestAnimationFrame(paint)}
}
function reveal(b){
 const sc=$('scroll'),x=$('roll').clientWidth*b/beats;
 if(x<sc.scrollLeft||x>sc.scrollLeft+sc.clientWidth-12)sc.scrollLeft=Math.max(0,x-sc.clientWidth*.32)
}
const voices=[3,2,1,0],roll=$('roll');
const minBeat=Math.max(50,Math.min(124,32/Math.min(...notes.map(n=>n.duration))));
roll.style.minWidth=Math.ceil(minBeat*beats)+'px';
for(let j=0;j<beats;j++){
 const start=j%data.beatsPerBar===0;
 let line=add($('ruler'),'div','unit'+(start?' bar':''));
 line.style.left=pct(j);line.style.height='calc(100% + 4 * var(--row))';
 add(line,'span','',start?'Bar '+(j/data.beatsPerBar+1):String(j%data.beatsPerBar+1));
}
function move(n,e){
 if(!['ArrowRight','ArrowLeft','ArrowDown','ArrowUp'].includes(e.key))return;
 e.preventDefault();
 const direction=['ArrowRight','ArrowUp'].includes(e.key)?1:-1;
 const horizontal=['ArrowLeft','ArrowRight'].includes(e.key);
 const list=notes.filter(x=>horizontal?x.voice===n.voice&&(x.beat-n.beat)*direction>0:x.voice===n.voice+direction);
 const dist=x=>!horizontal&&at(n.beat).includes(x)?-1:Math.abs(x.beat-n.beat);
 const dest=list.sort((a,b)=>dist(a)-dist(b))[0];if(dest)select(dest,true)
}
for(let v of voices){
 add($('parts'),'div','part',parts[v]);const lane=add(roll,'div','staff');
 const row=notes.filter(n=>n.voice===v),lo=Math.min(...row.map(n=>n.key)),hi=Math.max(...row.map(n=>n.key));
 for(let n of row){
  const x=btn(lane,'',()=>select(n,false),'note');n.el=x;
  x.onkeydown=e=>move(n,e);
  x.style.left='calc('+pct(n.beat)+' + 3px)';
  x.style.width='calc('+pct(n.duration)+' - 6px)';
  x.style.marginTop=(hi===lo?0:12-24*(n.key-lo)/(hi-lo))+'px';
  add(x,'span','',n.name);n.ord=add(x,'span','ordinal');
 }
}
function fit(){
 for(let n of notes)n.el.classList.toggle('compact',n.el.offsetWidth<61);
 const sc=$('scroll');
 if(sc.scrollWidth>sc.clientWidth){
  const start=Math.floor(selected.beat/data.beatsPerBar)*data.beatsPerBar;
  sc.scrollLeft=roll.clientWidth*start/beats;
  reveal(selected.beat);
 }
}
window.addEventListener('resize',fit);
function select(n,focus){selected=n;refresh();reveal(n.beat);if(focus)n.el.focus({preventScroll:true})}
if(arrival.length){
 const prep=at(6).find(n=>n.held)||at(6).find(n=>n.voice===selected.voice);
 if(prep)btn($('links'),'Held fourth',()=>select(prep,true));
 btn($('links'),'Resolution',()=>select(arrival.find(n=>n.played.some(Boolean))||arrival[0],true))
}
const rank=n=>n.layers.length?'#'+n.ranks[stage]+' / '+n.count:n.held?'Held':'Bass';
function refresh(){
 const n=selected,group=at(n.beat),active=data.tracks[track];
 trackTabs.forEach((b,i)=>b.setAttribute('aria-pressed',String(i===track)));
 stageTabs.forEach((b,i)=>b.setAttribute('aria-pressed',String(i===stage)));
 $('trackInfo').textContent=active.description;
 for(let x of notes){
  const b=x.el;
  b.classList.toggle('decorated',!!x.played[track]);b.classList.toggle('chosen',x===n);
  b.classList.toggle('related',x!==n&&group.includes(x));
  b.classList.toggle('hatch',x.held);b.classList.toggle('bass',x.voice===0);
  b.tabIndex=x===n?0:-1;
  if(x.layers.length){
   const q=(x.ranks[stage]-1)/Math.max(1,x.count-1);
   b.style.background=['#1b594f','#367366','#9abfb1','#d7e3db'][Math.min(3,Math.floor(q*4))];
   b.style.color=q<.5?'white':'#162a22';x.ord.textContent='#'+x.ranks[stage];
  }
  b.title=[parts[x.voice],x.name,when(x.beat),x.role,rank(x),x.played[track]?'decorated':''].filter(Boolean).join(' · ');
  b.setAttribute('aria-label',b.title);b.setAttribute('aria-pressed',String(x===n))
 }
 $('position').textContent=when(n.beat)+' · '+parts[n.voice]+' · '+n.name;
 $('role').textContent=n.role;$('explain').textContent=n.detail;
 const ledger=$('ledger');ledger.replaceChildren();
 n.layers.forEach((v,i)=>{
  const r=add(ledger,'div','ledgerRow'+(i>stage?' dim':''));
  add(r,'span','',layers[i]);add(r,'span','micro',(v>0?'+':'')+v.toFixed(2));
  const line=add(r,'div','barline'),fill=add(line,'div','delta');
  fill.style.width=Math.abs(v)/peak*50+'%';fill.style.left=50+Math.min(v,0)/peak*50+'%';
  fill.style.background=v<0?'var(--rust)':'var(--green)';
  add(r,'span','micro','#'+n.ranks[i]+' / '+n.count)
 });
 $('hint').textContent=(n.layers.length?'Layer contribution and cumulative rank. ':'')+
   (n.played[track]?'✦ Decorated in this performance.':n.held?'The sound continues across this point.':n.voice?'Left plain here.':'The bass supplies the harmonic context.');
 const compare=$('compare');compare.replaceChildren();
 group.sort((a,b)=>b.voice-a.voice).forEach(x=>{
  const b=btn(compare,'',()=>select(x,true),'other');b.setAttribute('aria-pressed',String(n===x));
  add(b,'span','muted',parts[x.voice]);add(b,'strong','',x.name);add(b,'span','',x.role);
  add(b,'span','rank micro',(x.played[track]?'✦ ':'')+(x.beat<n.beat-1e-6?'Held':rank(x)));
 });
 $('summary').textContent='Ranks include the full phrase. ✦ marks the sites heard in '+active.name+'.';
}
refresh();fit();paint();
</script>
</body>
</html>"""


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    build(parser.parse_args().root)
