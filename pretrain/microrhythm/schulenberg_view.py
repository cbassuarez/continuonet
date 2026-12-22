"""Bundle the Schulenberg free-ornament playlist for offline listening.

Run with the directory containing playlist.json and the rendered MP3s.
The output listen.html embeds each recording once, without re-encoding it.
"""
import argparse
import base64
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory


def performance(root, item):
    path = (root/item['mp3']).resolve()
    if not path.is_relative_to(root) or path.suffix.lower()!='.mp3' or not path.is_file():
        raise ValueError('Expected a local MP3 inside the playlist directory')
    row = {k:str(item.get(k,'')) for k in ('id','title','subtitle','detail')}
    if not row['id'] or not row['title']:
        raise ValueError('Each performance needs its own ID and title')
    row['seconds'] = float(item['seconds'])
    if not math.isfinite(row['seconds']) or row['seconds']<=0:
        raise ValueError('Invalid recording duration')
    for field in ['cues','gestures']:
        row[field] = []
        for span in item.get(field,[]):
            start,end = float(span['start']),float(span['end'])
            if not 0<=start<end<=row['seconds']+.1:
                raise ValueError(f"Invalid {field} range in {row['title']}: {start} to {end}")
            entry = dict(start=start,end=end,label=str(span['label']))
            if field=='gestures':
                entry.update(bar=int(span['bar']),note=str(span['note']),detail=str(span['detail']))
            row[field].append(entry)
    return path,row


def build(root):
    root = root.resolve()
    items = json.loads((root/'playlist.json').read_text(encoding='utf-8'))
    if not isinstance(items,list) or not items:
        raise ValueError('Expected a nonempty playlist')
    pieces, media = [], {}
    for i,item in enumerate(items):
        media[str(i)], row = performance(root,item)
        if item.get('other'):
            media[f'{i}alt'], other = performance(root,item['other'])
            if other['id'] != row['id'] or other['title'] != row['title']:
                raise ValueError('Alternate performance should match the exercise ID and title')
            row['other'] = other
        pieces.append(row)
    if len({row['id'] for row in pieces}) != len(pieces):
        raise ValueError('Exercise IDs must be unique')
    payload = json.dumps(pieces,ensure_ascii=False,allow_nan=False,
                         separators=(',',':')).replace('<',r'\u003c')
    with TemporaryDirectory(dir=root) as tmp:
        page = Path(tmp)/'listen.html'
        with page.open('wb') as out:
            out.write(HTML.encode('utf-8'))
            for i,path in media.items():
                out.write(f'<script type="application/octet-stream" id="clip{i}">'.encode())
                out.write(base64.b64encode(path.read_bytes()))
                out.write(b'</script>\n')
            out.write(APP.replace('__ITEMS__',payload).encode('utf-8'))
        page.replace(root/'listen.html')
    print(f"Built {root/'listen.html'} with {len(pieces)} exercises and {len(media)} performances")


HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>Schulenberg · Free ornaments</title>
<style>
:root{--paper:#faf8f0;--ink:#202822;--dim:#5e655e;--rule:#d2d1c5;--sage:#205b50;--mint:#e3ede4;--rust:#994123;--mono:ui-monospace,'SFMono-Regular',Consolas,monospace}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.5 -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif}
main{max-width:1130px;margin:auto;padding:clamp(15px,4vw,46px) clamp(15px,4vw,45px) 28px}
.row,.group,header,footer,.keys,.transport,summary{display:flex;align-items:center;flex-wrap:wrap;gap:10px}
.row,header,footer,summary{justify-content:space-between}
header{border-top:2px solid;padding:19px 0 22px}
h1,h2,h3,p{margin:0}
h1,h2,h3{font:normal 32px/1.1 Georgia,serif;letter-spacing:-.035em}
h1{font-size:clamp(37px,5vw,55px);margin-top:8px}
h2{font-size:clamp(30px,4vw,39px)}
h3{font-size:25px}
.tag{font-size:11px;font-weight:600;color:var(--sage);text-transform:uppercase;letter-spacing:.16em}
.small,footer,.guideText{color:var(--dim);font-size:13px}
.clock,.num,.counter{font:12px/1.3 var(--mono);white-space:nowrap}
button,input,summary{color:inherit;font:inherit;cursor:pointer;margin:0}
button{border:1px solid #b8bcb0;border-radius:5px;min-height:40px;padding:8px 13px;background:transparent;font-size:14px;line-height:1.35}
button:enabled:hover{border-color:var(--sage);background:#efefe4}
button:disabled{opacity:.47;cursor:default}
button:focus-visible,summary:focus-visible,input:focus-visible{outline:3px solid #b4582d;outline-offset:3px}
#all,#play{font-size:15px;min-height:46px;display:flex;justify-content:center;align-items:center;gap:9px;background:var(--sage);border-color:var(--sage);color:white}
#play{min-width:105px;background:var(--ink);border-color:var(--ink)}
#all:enabled:hover,#play:enabled:hover{background:#347467}
#all[aria-pressed=true]{background:var(--mint);color:var(--sage)}
#all .clock{opacity:.9}
#layout{display:grid;grid-template-columns:minmax(188px,24%) minmax(0,1fr);gap:clamp(20px,4vw,48px);border-top:1px solid var(--rule);padding-top:24px}
nav>.row{margin:0 0 14px}
#pieces{display:grid;align-items:start}
.piece{position:relative;border:0;border-radius:0;border-top:1px solid var(--rule);display:grid;align-items:center;grid-template-columns:minmax(0,1fr) auto;text-align:left;gap:5px;padding:16px 10px 16px 13px}
.piece:last-child{border-bottom:1px solid var(--rule)}
.piece[aria-current=true]{background:var(--mint);box-shadow:inset 3px 0 var(--sage);color:var(--sage)}
.piece strong{font:normal 20px Georgia,serif;letter-spacing:-.025em}
.piece .small{grid-column:1/-1}
#mode{margin-top:15px;max-width:25ch}
article{min-width:0}
#subtitle{color:var(--dim);margin:2px 0 8px}
#detail{max-width:70ch}
#player{margin:20px 0;border-block:1px solid var(--rule);padding:14px 0}
.transport{gap:7px}
#prev,#next{min-width:43px;font-size:20px;padding:5px 8px;min-height:46px}
#restart{border-color:transparent;color:var(--sage);text-decoration:underline;text-underline-offset:4px;padding-inline:8px}
#takes{display:flex;align-items:center;gap:5px;margin-bottom:11px}
#takes button{font-size:14px;min-height:38px}
#takes button[aria-pressed=true]{background:var(--sage);color:white;border-color:var(--sage)}
#takes .small{margin-left:6px}
#position{margin-left:auto;font-size:14px}
#clock{color:var(--sage)}
#waveform{position:relative;height:113px;margin:16px 0 3px}
canvas,#seek{position:absolute;inset:0;border:0;display:block;width:100%;height:100%;background:transparent}
#seek{-webkit-appearance:none;appearance:none;cursor:pointer}
#seek::-webkit-slider-runnable-track{background:transparent;height:100%}
#seek::-webkit-slider-thumb{appearance:none;-webkit-appearance:none;height:113px;width:2px;background:var(--rust);border:0}
#seek::-moz-range-track{background:transparent}
#seek::-moz-range-thumb{border:0;border-radius:0;width:2px;height:113px;background:var(--rust)}
#status{min-height:20px}
#loop{color:var(--sage);font-size:13px;min-height:37px;padding:6px 11px}
#loop[aria-pressed=true]{background:var(--sage);border-color:var(--sage);color:white}
#cues{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(170px,100%),1fr));gap:8px;margin-top:12px}
#cues:has(.cue:nth-child(6)){grid-template-columns:repeat(3,minmax(0,1fr))}
.cue{padding:11px 12px;display:flex;flex-direction:column;align-items:flex-start;gap:4px;text-align:left;min-height:71px}
.cue .clock{color:var(--dim);margin-top:auto}
.cue[aria-pressed=true]{background:var(--mint);border-color:var(--sage)}
#guide{margin-top:22px;border-top:1px solid var(--rule)}
summary{padding:15px 0;list-style:none;gap:6px}
summary::-webkit-details-marker{display:none}
summary:after{content:'+';color:var(--sage);font:23px Georgia,serif}
details[open] summary:after{content:'−'}
summary .heading{font:23px Georgia,serif;letter-spacing:-.035em}
.guideText{margin:0 0 14px}
.gesture{border:0;border-top:1px solid var(--rule);border-radius:0;display:grid;width:100%;align-items:baseline;text-align:left;gap:5px 10px;grid-template-columns:26px minmax(0,1fr) auto auto;padding:12px 6px}
.gesture .small{grid-column:2/-1}
.gesture .num{color:var(--rust)}
.gesture strong{font:normal 18px Georgia,serif}
.gesture[aria-pressed=true]{background:#f2ebdf}
.gesture .clock{color:var(--sage)}
footer{border-top:1px solid var(--rule);margin-top:22px;padding-top:16px}
.keys{gap:13px}
kbd{font:12px var(--mono);border:1px solid var(--rule);border-radius:4px;padding:2px 5px}
[hidden]{display:none!important}
@media(max-width:775px){
main{max-width:670px}
header{gap:8px;padding:13px 0 15px}
#takes .small{display:none}
#layout{display:block;padding-top:12px}
nav>.row{display:none}
#pieces{grid-template-columns:repeat(auto-fit,minmax(min(102px,100%),1fr));gap:5px}
#pieces:has(.piece:nth-child(6)){grid-template-columns:repeat(2,minmax(0,1fr))}
#pieces:has(.piece:nth-child(6)) .piece .clock{display:none}
.piece{display:flex;flex-wrap:wrap;justify-content:center;text-align:center;gap:4px 8px;padding:9px 4px;border:1px solid var(--rule);border-radius:4px}
.piece strong{font:500 13px/1.3 -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif}
.piece .small{display:none}
.piece[aria-current=true]{box-shadow:none;border-color:var(--sage)}
#mode{margin:6px 0 16px;max-width:none}
#player{margin:15px 0}
#prev,#next{min-width:39px}
#restart{padding-inline:4px}
#play{min-width:84px}
#position{font-size:12px}
#cues,#cues:has(.cue:nth-child(6)){grid-template-columns:repeat(2,minmax(0,1fr))}
.cue{padding:10px 8px}
.cue .clock{font-size:11px}
.keys{display:none}
}
@media(max-width:485px){
#all{min-height:42px;font-size:14px;padding:7px 10px}
#position{display:flex;gap:3px}
.group{gap:7px}
#restart{font-size:13px}
#waveform{margin-top:9px}
.gesture{grid-template-columns:23px minmax(0,1fr) auto}
.gesture .clock{grid-column:2/-1}
.gesture strong{font-size:17px}
}
@media(max-width:360px){#cues,#cues:has(.cue:nth-child(6)){grid-template-columns:1fr}.cue{min-height:42px;flex-direction:row;align-items:center;justify-content:space-between}.cue .clock{margin:0}}
</style>
</head>
<body>
<main>
<header>
 <div><div class="tag">Schulenberg</div><h1>Free ornaments</h1></div>
 <button type="button" id="all" aria-pressed="false" title="Play the complete set from the beginning"><span id="allText">▶ Play all</span><span id="total" class="clock"></span></button>
</header>
<div id="layout">
<nav aria-label="Complete performances">
 <div class="row"><span class="tag">Performances</span><span id="trackCount" class="counter"></span></div>
 <div id="pieces"></div>
 <p id="mode" class="small"></p>
</nav>
<article aria-labelledby="title">
 <h2 id="title" aria-live="polite"></h2>
 <p id="subtitle"></p>
 <p id="detail"></p>
 <section id="player" aria-label="Playback controls">
  <div id="takes" role="group" aria-label="Performance version" hidden>
   <button id="free" aria-pressed="true">Free</button>
   <button id="earlier" aria-pressed="false">Earlier weights</button>
   <span class="small">Changing versions restarts the exercise.</span>
  </div>
  <div class="transport">
   <button id="prev" title="Previous performance" aria-label="Previous performance">←</button>
   <button id="play" disabled>▶ Play</button>
   <button id="next" title="Next performance" aria-label="Next performance">→</button>
   <button id="restart">Restart</button>
   <div id="position" class="clock"><span id="clock">0:00</span> / <span id="duration">0:00</span></div>
  </div>
  <div id="waveform">
   <canvas id="wave" aria-hidden="true"></canvas>
   <input type="range" id="seek" aria-label="Playback position" min="0" max="1" step=".001" value="0" disabled>
  </div>
  <p id="status" class="small" role="status"></p>
 </section>
 <section id="phrases" aria-label="Phrase cues">
  <div class="row"><h3>Play from a phrase</h3><button id="loop" aria-pressed="false" aria-keyshortcuts="L">Loop phrase</button></div>
  <div id="cues"></div>
 </section>
 <details id="guide">
  <summary><span class="heading">Ornament guide</span><span class="small" id="count"></span></summary>
  <p class="guideText">The count includes melodic ornaments, chord touches and fast alternation in the accompaniment. Ordinary runs are omitted. Choose a gesture to hear its approach. The dots above the waveform mark each start.</p>
  <div id="gestures"></div>
 </details>
</article>
</div>
<footer>
 <div class="keys"><span><kbd>Space</kbd> Play or pause</span><span><kbd>←</kbd> <kbd>→</kbd> 5 seconds</span><span><kbd>P</kbd> <kbd>N</kbd> Previous or next</span><span><kbd>L</kbd> Loop</span></div>
 <span>Offline listening · Embedded audio</span>
</footer>
<noscript>Open this page in a browser with JavaScript enabled to hear the performances.</noscript>
</main>
"""

APP = r"""<script>
'use strict'
const main=__ITEMS__,items=main.slice()
const hasVersions=main.some(x=>x.other)
const $=id=>document.getElementById(id)
const seek=$('seek')
const add=(parent,tag,cls,label='')=>{
 const el=document.createElement(tag);el.className=cls;el.textContent=label;parent.append(el);return el
}
const button=(parent,cls,action,label='')=>{
 const b=add(parent,'button',cls,label);b.type='button';b.onclick=action;return b
}
function clock(t,precise=false){
 const raw=Math.round(t*(precise?10:1)),s=precise?Math.floor(raw/10):raw
 return Math.floor(s/60)+':'+String(s%60).padStart(2,'0')+(precise?'.'+raw%10:'')
}
let ctx,live=null,buffer=null,index=0,offset=0,seconds=0,raf,version=0
let sequence=false,looping=false,cue=null,gesture=null,dragging=false,resumeSeek=false,peaks=[]
const cache=new Map()
function ensureAudio(){
 if(ctx.state!=='running')ctx.resume().catch(()=>{$('status').textContent='Press Play to enable audio.'})
}
function load(i){
 if(!cache.has(i)){
  const bytes=Uint8Array.from(atob($('clip'+i).textContent),c=>c.charCodeAt(0))
  cache.set(i,ctx.decodeAudioData(bytes.buffer))
 }
 return cache.get(i)
}
function prefetch(){
 const next=index+1
 if(sequence&&next<items.length)load(String(next)).catch(()=>cache.delete(String(next)))
}
function position(){
 if(!live)return offset
 const t=live.start+Math.max(0,ctx.currentTime-live.when)
 return looping&&t>=cue.end?cue.start+(t-cue.start)%(cue.end-cue.start):Math.min(seconds,t)
}
function tick(){
 const t=position()
 $('clock').textContent=clock(t,true)
 seek.value=t;seek.setAttribute('aria-valuetext',clock(t,true))
 if(live)raf=requestAnimationFrame(tick)
}
function controls(){
 const enabled=!!buffer,item=items[index]
 $('takes').hidden=!main[index].other
 $('free').setAttribute('aria-pressed',item===main[index])
 $('earlier').setAttribute('aria-pressed',item!==main[index])
 $('all').setAttribute('aria-pressed',sequence)
 $('allText').textContent=sequence?'Stop after this':'▶ Play all'
 $('all').title=sequence?'Finish the current performance only':'Play the complete set from the beginning'
 $('total').hidden=sequence
 $('mode').textContent=sequence?'Playing in order · '+(index+1)+' of '+items.length:hasVersions?'Play all uses the Free performances.':'Select a title to hear it in full.'
 $('play').textContent=live?'Ⅱ Pause':'▶ Play'
 $('play').disabled=$('restart').disabled=seek.disabled=!enabled
 $('prev').disabled=index===0;$('next').disabled=index===items.length-1
 $('loop').disabled=!enabled||!item.cues.length
 $('loop').setAttribute('aria-pressed',looping)
 $('loop').textContent=looping?'Stop loop':'Loop phrase'
 for(const [j,b] of Array.from($('pieces').children).entries())b.setAttribute('aria-current',j===index)
 for(const [j,b] of Array.from($('cues').children).entries())b.setAttribute('aria-pressed',item.cues[j]===cue)
 for(const [j,b] of Array.from($('gestures').children).entries())b.setAttribute('aria-pressed',item.gestures[j]===gesture)
 $('status').textContent=!enabled?'Preparing audio…':looping?'Looping '+cue.label+' · '+clock(cue.start,true)+' – '+clock(cue.end,true)
  :gesture?'Playing from the approach to '+gesture.label+' · bar '+gesture.bar
  :cue?'From '+cue.label+' · Playback continues to the end.':'Drag across the waveform to seek.'
}
function stop(){
 cancelAnimationFrame(raf)
 if(!live)return
 offset=position()
 const {node,gain}=live,now=ctx.currentTime
 live=null;node.onended=null
 gain.gain.cancelScheduledValues(now);gain.gain.setValueAtTime(gain.gain.value,now)
 gain.gain.linearRampToValueAtTime(0,now+.008);node.stop(now+.01)
 controls()
}
function play(){
 if(!buffer)return
 ensureAudio();if(live)stop()
 if(offset>=seconds)offset=0
 if(looping&&(offset<cue.start||offset>=cue.end))offset=cue.start
 const node=ctx.createBufferSource(),gain=ctx.createGain(),when=ctx.currentTime+.015
 node.buffer=buffer;node.connect(gain).connect(ctx.destination)
 if(looping){node.loop=true;node.loopStart=cue.start;node.loopEnd=cue.end}
 gain.gain.setValueAtTime(0,when);gain.gain.linearRampToValueAtTime(1,when+.008)
 live={node,gain,when,start:offset}
 node.onended=()=>{
  if(!live||live.node!==node)return
  live=null;offset=seconds;cancelAnimationFrame(raf)
  if(sequence&&index+1<items.length){select(index+1,true,true);return}
  sequence=false;cue=gesture=null;controls();tick();draw()
  $('status').textContent='End of performance.'
 }
 node.start(when,offset);controls();tick();prefetch()
}
function jump(t,resume=!!live){
 if(!buffer)return
 stop();offset=Math.max(0,Math.min(seconds,t))
 if(cue&&(offset<cue.start||offset>=cue.end)){cue=null;looping=false}
 if(resume&&offset<seconds)play()
 else{controls();tick()}
 draw()
}
function loop(){
 if(!buffer||!items[index].cues.length)return
 const running=!!live
 stop()
 if(!cue)cue=items[index].cues.find(q=>q.start<=offset&&q.end>offset)||items[index].cues[0]
 gesture=null;looping=!looping
 if(looping&&(offset<cue.start||offset>=cue.end))offset=cue.start
 if(running)play()
 else{controls();tick()}
 draw()
}
function envelope(){
 const a=buffer.getChannelData(0),step=Math.ceil(a.length/1300)
 peaks=[]
 for(let i=0;i<a.length;i+=step){
  let v=0
  for(let j=i;j<Math.min(i+step,a.length);j++)v=Math.max(v,Math.abs(a[j]))
  peaks.push(v)
 }
 const peak=Math.max(.001,...peaks)
 peaks=peaks.map(v=>Math.pow(v/peak,.63))
}
function draw(){
 const el=$('wave'),w=el.clientWidth,h=el.clientHeight,scale=window.devicePixelRatio||1
 el.width=w*scale;el.height=h*scale
 if(!buffer||!w)return
 const c=el.getContext('2d');c.scale(scale,scale)
 const x=t=>w*t/seconds
 if(cue){c.fillStyle=looping?'#d3e5d8':'#e6ede1';c.fillRect(x(cue.start),9,x(cue.end-cue.start),85)}
 const shown=$('guide').open
 if(shown&&gesture){c.fillStyle='#f3deca';c.fillRect(x(gesture.start),9,Math.max(3,x(gesture.end-gesture.start)),85)}
 const step=[1,2,5,10,15,30,45,60,120,300,600].find(t=>x(t)>55)||1200
 for(let t=0;t<seconds;t+=step){
  c.fillStyle='#d6d7cb';c.fillRect(x(t),9,1,85)
  c.font='11px monospace';c.fillStyle='#62695f'
  if(x(t)+40<w)c.fillText(clock(t),x(t)+4,109)
 }
 const bars=Math.max(1,Math.floor(w/3))
 for(let i=0;i<bars;i++){
  let v=0
  for(let j=Math.floor(i*peaks.length/bars);j<Math.ceil((i+1)*peaks.length/bars);j++)v=Math.max(v,peaks[j]||0)
  const t=(i+.5)*seconds/bars,y=Math.max(1,41*v)
  c.fillStyle=cue&&(t<cue.start||t>=cue.end)?'#859388':'#32675c'
  c.fillRect(x(t)-1,51-y,2,2*y)
 }
 for(const q of items[index].cues){c.fillStyle='#4c665c';c.fillRect(x(q.start),87,2,7)}
 if(shown)for(const g of items[index].gestures){
  c.fillStyle='#a34727';c.beginPath();c.arc(x(g.start),4,3,0,2*Math.PI);c.fill()
 }
}
function spans(item){
 $('phrases').hidden=!item.cues.length
 $('guide').hidden=!item.gestures.length
 $('count').textContent=item.gestures.length+' '+(item.gestures.length===1?'gesture':'gestures')
 for(const q of item.cues){
  q.end=Math.min(seconds,q.end)
  const b=button($('cues'),'cue',()=>{cue=q;gesture=null;sequence=false;jump(q.start,true)},q.label)
  add(b,'span','clock',clock(q.start,true)+' – '+clock(q.end,true))
 }
 item.gestures.forEach((g,i)=>{
  const b=button($('gestures'),'gesture',()=>{
   gesture=g;cue=null;looping=false;sequence=false
   jump(Math.max(0,g.start-1.15),true)
  })
  add(b,'span','num',String(i+1).padStart(2,'0'))
  add(b,'strong','',g.label)
  add(b,'span','counter','Bar '+g.bar+' · '+g.note)
  add(b,'span','clock','▶ '+clock(g.start,true))
  add(b,'span','small',g.detail)
 })
}
async function select(i,autostart=true,all=false,earlier=false){
 const token=++version,item=earlier?main[i].other:main[i]
 const key=String(i)+(earlier?'alt':'')
 stop();items[index]=main[index];items[i]=item
 sequence=all;index=i;buffer=null;offset=0;seconds=item.seconds
 looping=dragging=false;gesture=cue=null;peaks=[]
 for(const key of ['title','subtitle','detail'])$(key).textContent=item[key]
 $('cues').replaceChildren();$('gestures').replaceChildren()
 $('guide').hidden=$('phrases').hidden=true
 $('duration').textContent=clock(seconds,true);seek.max=seconds
 controls();draw();tick()
 try{
  ctx??=new (window.AudioContext||window.webkitAudioContext)()
  if(autostart)ensureAudio()
  for(const k of cache.keys())if(k!==key&&k!==String(i+1))cache.delete(k)
  const decoded=await load(key)
  if(token!==version)return
  buffer=decoded;seconds=buffer.duration;seek.max=seconds
  $('duration').textContent=clock(seconds,true)
  spans(item);controls();envelope();draw()
  if(autostart)play()
 }catch(e){
  if(token!==version)return
  cache.delete(key);sequence=false;controls()
  $('status').textContent='Audio unavailable. Try opening the saved file in another browser.'
 }
}
items.forEach((item,i)=>{
 const b=button($('pieces'),'piece',()=>select(i))
 add(b,'strong','',item.title);add(b,'span','clock',clock(item.seconds));add(b,'span','small',item.subtitle)
})
$('trackCount').textContent=String(items.length).padStart(2,'0')
$('total').textContent=clock(items.reduce((n,x)=>n+x.seconds,0))
$('all').onclick=()=>{if(sequence){sequence=false;controls()}else select(0,true,true)}
$('free').onclick=()=>select(index)
$('earlier').onclick=()=>select(index,true,false,true)
$('play').onclick=()=>live?stop():play()
$('prev').onclick=()=>select(index-1,true,sequence)
$('next').onclick=()=>select(index+1,true,sequence)
$('restart').onclick=()=>{gesture=cue=null;looping=false;jump(0,true)}
$('loop').onclick=loop
$('guide').ontoggle=()=>{if(!$('guide').open){gesture=null;controls()}draw()}
seek.oninput=()=>{
 if(!dragging){dragging=true;resumeSeek=!!live}
 gesture=null;jump(+seek.value,false)
}
seek.onchange=()=>{if(dragging&&resumeSeek&&offset<seconds)play();dragging=false}
window.addEventListener('keydown',e=>{
 if(e.altKey||e.metaKey||e.ctrlKey)return
 const k=e.key.toLowerCase()
 if(![' ','arrowleft','arrowright','p','n','l'].includes(k))return
 e.preventDefault()
 if(k==='arrowleft'||k==='arrowright'){gesture=null;jump(position()+(k==='arrowleft'?-5:5));return}
 if(e.repeat)return
 if(k===' ')$('play').click()
 if(k==='l')loop()
 if(k==='p')$('prev').click()
 if(k==='n')$('next').click()
})
window.addEventListener('resize',draw)
select(0,false)
</script>
</body>
</html>"""


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    build(parser.parse_args().root)
