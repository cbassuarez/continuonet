"""Build the four-way, sample-aligned listening page from close.json."""
import argparse
import base64
from itertools import product
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory


def build(root):
    root = root.resolve()
    source = json.loads((root/'close.json').read_text(encoding='utf-8'))
    data = {k: source[k] for k in ('title','subtitle','detail','seconds','dominant','arrival')}
    data['cues'] = [{k:c[k] for k in ('label','start','end')} for c in source['cues']]
    seconds = float(data['seconds'])
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError('Expected a positive duration')
    for start,end in [data['dominant'],data['arrival'],*((c['start'],c['end']) for c in data['cues'])]:
        if not 0 <= start < end <= seconds+.1:
            raise ValueError('Invalid time span')
    paths, data['takes'] = [], []
    for take in source['takes']:
        path = (root/take['mp3']).resolve()
        if not path.is_relative_to(root) or not path.is_file() or path.suffix.lower()!='.mp3':
            raise ValueError('Each recording must be a local MP3')
        paths.append(path)
        data['takes'].append({k:take[k] for k in ('third','side','detail')})
    choices = {(t['third'],t['side']) for t in data['takes']}
    if len(paths)!=4 or choices!=set(product(['minor','raised'],['dominant','arrival'])):
        raise ValueError('Expected all four combinations of third and ornament site')
    payload = json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('<',r'\u003c')
    with TemporaryDirectory(dir=root) as tmp:
        path = Path(tmp)/'listen.html'
        with path.open('wb') as page:
            page.write(HTML.encode('utf-8'))
            for i,mp3 in enumerate(paths):
                page.write(f'<script type="application/octet-stream" id="clip{i}">'.encode())
                page.write(base64.b64encode(mp3.read_bytes()))
                page.write(b'</script>\n')
            page.write(APP.replace('__SCORE__',payload).encode('utf-8'))
        path.replace(root/'listen.html')
    print(f"Built {root/'listen.html'} with {len(paths)} synchronized recordings")


HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>Continuo · An interior close</title>
<style>
*{box-sizing:border-box}
:root{--paper:#faf8f0;--ink:#202822;--dim:#59635b;--sage:#225b50;--rust:#9e4327;--rule:#cecec1;--mono:ui-monospace,'SFMono-Regular',Consolas,monospace}
body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.48 -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif}
main{max-width:1000px;padding:clamp(16px,4vw,45px) clamp(15px,4vw,40px) 26px;margin:auto}
header{border-top:2px solid;padding:13px 0 22px}
h1,h2,p{margin:0}
h1,h2{font:normal 28px/1.08 Georgia,serif;letter-spacing:-.035em}
h1{font-size:clamp(36px,5vw,54px);margin:16px 0 8px}
h2{font-size:24px}
p{max-width:80ch}
#subtitle,.small,footer{font-size:13px;color:var(--dim)}
.tag{font-size:11px;font-weight:600;color:var(--sage);letter-spacing:.15em;text-transform:uppercase}
.row,.flex,.controls,.legend,footer{display:flex;align-items:center;flex-wrap:wrap;gap:9px}
.row,footer{justify-content:space-between}
button,input{cursor:pointer;color:inherit;font:inherit}
button{padding:9px 13px;border-radius:5px;border:1px solid #b6b9af;min-height:43px;background:transparent;font-size:14px;line-height:1.32}
button:disabled{opacity:.5;cursor:default}
button:enabled:hover{background:#efefe2;border-color:var(--sage)}
button:focus-visible,input:focus-visible,a:focus-visible{outline:3px solid #b96128;outline-offset:3px}
.options{border-top:1px solid var(--rule);padding:17px 0 14px;display:grid;grid-template-columns:1fr 1fr;gap:clamp(20px,4vw,51px)}
.option{min-width:0}
.option h2{margin-bottom:10px}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:5px}
.pair button{font-size:16px;position:relative;min-height:47px}
.pair [aria-pressed=true]{border-color:var(--sage);background:var(--sage);color:white}
#arrival[aria-pressed=true]{border-color:var(--rust);background:var(--rust)}
#reading{font-size:16px;min-height:3em;line-height:1.5;margin:1px 0 13px}
#player{border-block:1px solid var(--rule);padding:16px 0}
#play,#loop[aria-pressed=true]{color:white;border-color:var(--ink);background:var(--ink)}
#play{font-size:16px;min-width:105px}
#play:hover,#loop[aria-pressed=true]:hover{background:var(--sage)}
#replay{background:#e3ece2;color:#184e43;border-color:#729289}
#loop{margin-left:auto}
#waveform{position:relative;margin:16px 0 5px;height:122px}
canvas,#seek{display:block;position:absolute;inset:0;margin:0;width:100%;height:100%;background:transparent}
#seek{appearance:none;-webkit-appearance:none}
#seek::-webkit-slider-runnable-track{height:100%;background:transparent}
#seek::-webkit-slider-thumb{appearance:none;-webkit-appearance:none;width:2px;height:122px;border:0;background:var(--ink)}
#seek::-moz-range-track{background:transparent}
#seek::-moz-range-thumb{width:2px;height:122px;border:0;border-radius:0;background:var(--ink)}
.clock{font:13px/1.4 var(--mono);white-space:nowrap}
#elapsed{color:var(--sage)}
#times{gap:7px}
.legend{gap:15px}
.legend span{display:inline-flex;align-items:center;gap:5px;font-size:13px}
.legend span:before{content:'';height:11px;width:11px;border-radius:2px;background:var(--sage)}
.legend span:last-child:before{background:var(--rust)}
#status{padding-top:7px}
#sections{padding-top:19px}
#cues{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(175px,100%),1fr));gap:8px;margin-top:12px}
#cues:has(button:nth-child(6)){grid-template-columns:repeat(3,minmax(0,1fr))}
.cue{display:flex;gap:4px;flex-direction:column;text-align:left;align-items:flex-start;padding:12px}
.cue .clock{margin-top:auto;font-size:12px;color:var(--dim)}
.cue[aria-pressed=true]{border-color:var(--sage);background:#e2ebdf}
footer{margin-top:24px;padding-top:14px;border-top:1px solid var(--rule)}
a{color:var(--sage);text-underline-offset:4px;font-weight:500}
kbd{font:12px var(--mono);padding:2px 5px;border:1px solid var(--rule);border-radius:4px}
[hidden]{display:none!important}
@media(max-width:670px){
header{padding:11px 0 16px}
header .row{gap:4px}
.options{gap:12px;padding:12px 0;grid-template-columns:1fr}
.option{display:grid;grid-template-columns:95px minmax(0,1fr);align-items:center;gap:7px}
.option h2{font-size:20px;margin:0}
.pair button{font-size:14px;min-height:42px;padding:7px 4px}
#reading{font-size:15px}
#player{padding:12px 0}
.controls{display:grid;grid-template-columns:1fr 1fr;gap:6px}
.controls button{padding-inline:6px}
#loop{margin-left:0}
#cues,#cues:has(button:nth-child(6)){grid-template-columns:repeat(2,minmax(0,1fr))}
.cue:last-child:nth-child(odd){grid-column:1/-1}
.cue{padding:10px 8px}
.cue .clock{font-size:11px}
#waveform{margin-top:10px}
#times .clock{font-size:12px}
.legend{gap:8px}
.legend span{font-size:12px}
#keys{display:none}
}
@media(max-width:350px){.option{grid-template-columns:80px minmax(0,1fr)}.option h2{font-size:18px}.cue .clock{font-size:10px}}
</style>
</head>
<body>
<main>
<header>
 <div class="row"><span class="tag">Continuo · At the cadence</span><span id="subtitle"></span></div>
 <h1 id="title"></h1>
 <p id="description"></p>
</header>
<section aria-label="Compare the same passage">
 <div class="options">
  <div class="option">
   <h2 id="thirdLabel">Third</h2>
   <div class="pair" role="group" aria-labelledby="thirdLabel">
    <button id="minor" aria-pressed="false" aria-keyshortcuts="M">Minor</button>
    <button id="raised" aria-pressed="true" aria-keyshortcuts="R">Raised</button>
   </div>
  </div>
  <div class="option">
   <h2 id="sideLabel">Ornament</h2>
   <div class="pair" role="group" aria-labelledby="sideLabel">
    <button id="dominant" aria-pressed="true" aria-keyshortcuts="D">Dominant</button>
    <button id="arrival" aria-pressed="false" aria-keyshortcuts="A">Arrival</button>
   </div>
  </div>
 </div>
 <p id="reading" aria-live="polite"></p>
</section>
<section id="player" aria-label="Playback">
 <div class="controls">
  <button id="play" disabled>▶ Play</button>
  <button id="replay" disabled>Replay the close</button>
  <button id="full" disabled>Play full from start</button>
  <button id="loop" aria-pressed="false" disabled>Loop the close</button>
 </div>
 <div id="waveform">
  <canvas id="wave" aria-hidden="true"></canvas>
  <input type="range" id="seek" min="0" max="1" step=".001" value="0" disabled aria-label="Playback position">
 </div>
 <div class="row" id="times">
  <div class="clock"><span id="elapsed">0:00.0</span> / <span id="length"></span></div>
  <div class="legend"><span id="dTime">Dominant</span><span id="aTime">Arrival</span></div>
 </div>
 <p class="small" id="status" role="status">Preparing the recordings…</p>
</section>
<section id="sections">
 <h2>Play from a phrase</h2>
 <div id="cues"></div>
</section>
<footer>
 <div id="keys" class="flex">
  <span><kbd>Space</kbd> Play</span>
  <span><kbd>M</kbd> <kbd>R</kbd> Third</span>
  <span><kbd>D</kbd> <kbd>A</kbd> Ornament</span>
  <span><kbd>C</kbd> Replay</span>
  <span><kbd>L</kbd> Loop</span>
 </div>
 <a href="readings.html">Full style readings ↗</a>
</footer>
<noscript>Open this page with JavaScript enabled to hear the performances.</noscript>
</main>
"""

APP = r"""<script>
'use strict'
const score=__SCORE__
const $=id=>document.getElementById(id),seek=$('seek')
let third='raised',side='dominant',selected=0,ctx,buffers,live=null,offset=0,duration=score.seconds
let peaks=[],raf,looping=false,drag=false,wasPlaying=false,activeCue=null
const lead=Math.max(0,score.dominant[0]-3)
let tail=Math.min(duration,score.arrival[1]+2)
function clock(t){
 const n=Math.round(10*t)
 return Math.floor(n/600)+':'+String(Math.floor(n/10)%60).padStart(2,'0')+'.'+n%10
}
function updateChoice(){
 for(const k of ['minor','raised','dominant','arrival'])$(k).setAttribute('aria-pressed',k===third||k===side)
 selected=score.takes.findIndex(x=>x.third===third&&x.side===side)
 $('reading').textContent=score.takes[selected].detail
 if(buffers)draw()
 if(!live)return
 const now=ctx.currentTime
 live.gains.forEach((g,i)=>{
  const p=g.gain,previous=p.value
  if(p.cancelAndHoldAtTime)p.cancelAndHoldAtTime(now)
  else{p.cancelScheduledValues(now);p.setValueAtTime(previous,now)}
  p.linearRampToValueAtTime(Number(i===selected),now+.027)
 })
}
function position(){
 if(!live)return offset
 const t=live.at+Math.max(0,ctx.currentTime-live.when)
 return looping&&t>=tail?lead+(t-lead)%(tail-lead):Math.min(duration,t)
}
function tick(){
 const t=position();seek.value=t;$('elapsed').textContent=clock(t)
 seek.setAttribute('aria-valuetext',clock(t))
 if(live)raf=requestAnimationFrame(tick)
}
function controls(){
 $('play').textContent=live?'Ⅱ Pause':'▶ Play'
 $('loop').setAttribute('aria-pressed',looping)
 $('loop').textContent=looping?'Stop loop':'Loop the close'
 $('status').textContent=looping?'Looping '+clock(lead)+' – '+clock(tail)+' · Change either setting as you listen.'
  :'Switch either setting without losing your place. Drag the waveform to seek.'
 for(const [i,b] of Array.from($('cues').children).entries())b.setAttribute('aria-pressed',activeCue===i)
}
function halt(){
 cancelAnimationFrame(raf)
 if(!live)return
 offset=position()
 const now=ctx.currentTime,p=live.master.gain
 p.cancelScheduledValues(now);p.setValueAtTime(p.value,now);p.linearRampToValueAtTime(0,now+.008)
 for(const n of live.nodes){n.onended=null;n.stop(now+.01)}
 live=null;controls();tick()
}
function play(){
 if(!buffers)return
 if(live)halt()
 if(ctx.state!=='running')ctx.resume().catch(()=>{$('status').textContent='Press Play to resume audio.'})
 if(offset>=duration)offset=0
 if(looping&&(offset<lead||offset>=tail))offset=lead
 const master=ctx.createGain(),nodes=[],gains=[]
 master.connect(ctx.destination)
 buffers.forEach((buffer,i)=>{
  const node=ctx.createBufferSource(),gain=ctx.createGain()
  node.buffer=buffer
  if(looping){node.loop=true;node.loopStart=lead;node.loopEnd=tail}
  gain.gain.value=Number(i===selected)
  node.connect(gain).connect(master)
  nodes.push(node);gains.push(gain)
 })
 const when=ctx.currentTime+.02
 master.gain.setValueAtTime(0,when);master.gain.linearRampToValueAtTime(1,when+.008)
 live={at:offset,when,master,nodes,gains}
 nodes[0].onended=()=>{
  if(!live||live.nodes!==nodes)return
  cancelAnimationFrame(raf);live=null;offset=duration;activeCue=null;controls();tick()
 }
 nodes.forEach(node=>node.start(when,offset))
 controls();tick()
}
function jump(t,resume=!!live,loop=looping,cue=null){
 if(!buffers)return
 halt();activeCue=cue;offset=Math.max(0,Math.min(duration,t))
 looping=loop&&offset>=lead&&offset<tail
 if(resume&&offset<duration)play()
 else{controls();tick()}
 draw()
}
function toggleLoop(){
 if(!buffers)return
 const t=position()
 if(looping)jump(t,!!live,false)
 else jump(t>=lead&&t<tail?t:lead,true,true)
}
function envelope(buffer){
 const a=buffer.getChannelData(0),step=Math.ceil(a.length/1500),values=[]
 for(let i=0;i<a.length;i+=step){
  let peak=0
  for(let j=i;j<Math.min(a.length,i+step);j++)peak=Math.max(peak,Math.abs(a[j]))
  values.push(peak)
 }
 return values
}
function draw(){
 const el=$('wave'),w=el.clientWidth,h=el.clientHeight,scale=window.devicePixelRatio||1
 el.width=w*scale;el.height=h*scale
 if(!buffers||!w)return
 const c=el.getContext('2d'),x=t=>t*w/duration
 c.scale(scale,scale)
 if(looping){c.fillStyle='#e7e6d9';c.fillRect(x(lead),0,x(tail-lead),101)}
 const regions=[[score.dominant,'#d4e6dc','#225b50'],[score.arrival,'#f4dfcc','#9e4327']]
 for(const [[a,b],fill,line] of regions){
  c.fillStyle=fill;c.fillRect(x(a),0,x(b-a),101)
  c.fillStyle=line;c.fillRect(x(a),0,Math.max(2,x(b-a)),5)
 }
 const step=[1,2,5,10,15,20,30,45,60,120,300].find(n=>x(n)>48)||600
 for(let t=0;t<duration;t+=step){
  c.fillStyle='#6e746329';c.fillRect(x(t),7,1,94)
  c.fillStyle='#646b60';c.font='11px monospace'
  if(x(t)<w-40)c.fillText(clock(t).slice(0,-2),x(t)+3,116)
 }
 const bars=Math.max(1,Math.floor(w/3)),values=peaks[selected]
 for(let i=0;i<bars;i++){
  const t=(i+.5)*duration/bars
  let p=0
  for(let j=Math.floor(i*values.length/bars);j<Math.ceil((i+1)*values.length/bars);j++)p=Math.max(p,values[j]||0)
  c.fillStyle=regions.find(([[a,b]])=>t>=a&&t<b)?.[2]||'#768477'
  const y=Math.max(1,p*43);c.fillRect(x(t)-1,54-y,2,2*y)
 }
}
async function setup(){
 try{
  ctx=new (window.AudioContext||window.webkitAudioContext)()
  const sources=await Promise.all(score.takes.map((_,i)=>{
   const raw=atob($('clip'+i).textContent),bytes=new Uint8Array(raw.length)
   for(let j=0;j<raw.length;j++)bytes[j]=raw.charCodeAt(j)
   return ctx.decodeAudioData(bytes.buffer)
  }))
  const length=Math.max(...sources.map(b=>b.length))
  buffers=sources.map(b=>{
   if(b.length===length)return b
   const pad=ctx.createBuffer(b.numberOfChannels,length,b.sampleRate)
   for(let i=0;i<b.numberOfChannels;i++)pad.copyToChannel(b.getChannelData(i),i)
   return pad
  })
  duration=buffers[0].duration;tail=Math.min(duration,score.arrival[1]+2)
  seek.max=duration;$('length').textContent=clock(duration)
  for(const k of ['play','replay','loop','full','seek'])$(k).disabled=false
  $('sections').hidden=!score.cues.length
  score.cues.forEach((q,i)=>{
   const b=document.createElement('button'),when=document.createElement('span')
   b.className='cue';when.className='clock';b.textContent=q.label
   when.textContent=clock(q.start)+' – '+clock(q.end)
   b.append(when);b.onclick=()=>jump(q.start,true,false,i)
   $('cues').append(b)
  })
  const raw=buffers.map(envelope),scale=Math.max(.001,...raw.flat())
  peaks=raw.map(row=>row.map(v=>Math.pow(v/scale,.63)))
  controls();tick();draw()
 }catch(e){$('status').textContent='Audio unavailable. Try another browser with MP3 support.'}
}
$('title').textContent=document.title=score.title
$('subtitle').textContent=score.subtitle;$('description').textContent=score.detail
$('length').textContent=clock(duration)
$('dTime').textContent='Dominant '+clock(score.dominant[0])
$('aTime').textContent='Arrival '+clock(score.arrival[0])
for(const k of ['minor','raised'])$(k).onclick=()=>{third=k;updateChoice()}
for(const k of ['dominant','arrival'])$(k).onclick=()=>{side=k;updateChoice()}
$('play').onclick=()=>live?halt():play()
$('full').onclick=()=>jump(0,true,false)
$('replay').onclick=()=>jump(lead,true)
$('loop').onclick=toggleLoop
seek.oninput=()=>{
 if(!drag){drag=true;wasPlaying=!!live}
 jump(+seek.value,false)
}
seek.onchange=()=>{if(drag&&wasPlaying&&offset<duration)play();drag=false}
window.addEventListener('keydown',e=>{
 if(e.ctrlKey||e.altKey||e.metaKey)return
 const k=e.key.toLowerCase(),action=({' ':'play',m:'minor',r:'raised',a:'arrival',d:'dominant',l:'loop',c:'replay'})[k]
 if(k==='arrowleft'||k==='arrowright'){e.preventDefault();jump(position()+(k==='arrowleft'?-5:5));return}
 if(action){e.preventDefault();if(!e.repeat)$(action).click()}
})
window.addEventListener('resize',draw)
updateChoice();setup()
</script>
</body>
</html>"""


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    build(parser.parse_args().root)
