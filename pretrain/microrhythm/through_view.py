"""Bundle the three public recordings for a synchronized, offline listening study."""
import argparse
import base64
from pathlib import Path
from tempfile import TemporaryDirectory


def build(root):
    root = root.resolve()
    listen = root/'review/listen'
    paths = [listen/'A.mp3',listen/'B.mp3',root/'previous.mp3']
    for path in paths:
        if not path.resolve().is_relative_to(root) or not path.is_file():
            raise ValueError(f'Expected a local recording at {path}')
    with TemporaryDirectory(dir=root) as tmp:
        path = Path(tmp)/'listen.html'
        with path.open('wb') as page:
            page.write(HTML.encode('utf-8'))
            for i,mp3 in enumerate(paths):
                page.write(f'<script type="application/octet-stream" id="clip{i}">'.encode())
                page.write(base64.b64encode(mp3.read_bytes()))
                page.write(b'</script>\n')
            page.write(APP.encode('utf-8'))
        path.replace(root/'listen.html')
    print(f"Built {root/'listen.html'} with three synchronized recordings")


HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>Does the line carry through?</title>
<style>
*{box-sizing:border-box}
:root{--paper:#faf8f0;--ink:#202822;--dim:#59635b;--sage:#225b50;--rust:#9e4327;--rule:#cecec1;--mono:ui-monospace,'SFMono-Regular',Consolas,monospace}
body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.48 -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif}
main{max-width:950px;padding:clamp(16px,4vw,45px) clamp(15px,4vw,40px) 26px;margin:auto}
header{border-top:2px solid;padding:13px 0 22px}
h1,h2,p{margin:0}
h1,h2{font:normal 28px/1.08 Georgia,serif;letter-spacing:-.035em}
h1{font-size:clamp(36px,5vw,54px);margin:16px 0 8px}
h2{font-size:24px}
p{max-width:80ch}
#subtitle,.small,footer{font-size:13px;color:var(--dim)}
.tag{font-size:11px;font-weight:600;color:var(--sage);letter-spacing:.15em;text-transform:uppercase}
.row,.flex,.controls,footer{display:flex;align-items:center;flex-wrap:wrap;gap:9px}
.row,footer{justify-content:space-between}
button,input{cursor:pointer;color:inherit;font:inherit}
button{padding:9px 13px;border-radius:5px;border:1px solid #b6b9af;min-height:43px;background:transparent;font-size:14px;line-height:1.32}
button:disabled{opacity:.5;cursor:default}
button:enabled:hover{background:#efefe2;border-color:var(--sage)}
button:focus-visible,input:focus-visible{outline:3px solid #b96128;outline-offset:3px}

#takes{border-top:1px solid var(--rule);padding:18px 0;display:grid;grid-template-columns:1fr 1fr 1.2fr;gap:8px}
#takes button{min-height:52px;font-size:18px}
#takes button[aria-pressed=true]{background:var(--sage);border-color:var(--sage);color:white}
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

#status{font-size:13px;color:var(--dim)}
#sections{padding-top:18px}
#cues{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:9px;margin-top:13px}
.cue{display:flex;justify-content:space-between;gap:8px;align-items:center;text-align:left;padding:10px 14px}
.cue strong{font:26px Georgia,serif;color:var(--sage)}
.cue .clock{color:var(--dim)}
.cue[aria-pressed=true]{background:#e3ece2;border-color:var(--sage)}
footer{margin-top:25px;padding-top:15px;border-top:1px solid var(--rule)}
kbd{font:12px var(--mono);padding:2px 5px;border:1px solid var(--rule);border-radius:4px}
@media(max-width:670px){
header{padding:11px 0 16px}
header .row{gap:4px}
#takes{padding:12px 0;gap:6px;grid-template-columns:1fr 1fr 1.5fr}
#takes button{font-size:16px;min-height:45px;padding-inline:5px}
#player{padding:12px 0}
.controls{display:grid;grid-template-columns:1fr 1fr;gap:6px}
.controls button{padding-inline:6px}
#loop{margin-left:0}
.cue{flex-direction:column;align-items:flex-start;padding:9px 10px;gap:3px}
.cue .clock{font-size:12px}
#waveform{margin-top:10px}
#times .clock{font-size:12px}
#keys{display:none}
}
</style>
</head>
<body>
<main>
<header>
 <div class="row"><span class="tag">Continuo · Listening study</span><span id="subtitle">D minor · 3/4 · Harpsichord</span></div>
 <h1>Does the line carry through?</h1>
 <p>A and B are two new readings in D minor. Switch as you listen to keep your place. The earlier take is here for reference.</p>
</header>
<div id="takes" role="group" aria-label="Recordings">
 <button id="A" aria-pressed="true" aria-keyshortcuts="A">A</button>
 <button id="B" aria-pressed="false" aria-keyshortcuts="B">B</button>
 <button id="earlier" aria-pressed="false" aria-keyshortcuts="E">Earlier take</button>
</div>
<section id="player" aria-label="Playback">
 <div class="controls">
  <button id="play" disabled>▶ Play</button>
  <button id="replay" disabled>Play from lead-in</button>
  <button id="full" disabled>Play full from start</button>
  <button id="loop" aria-pressed="false" disabled>Loop passage</button>
 </div>
 <div id="waveform">
  <canvas id="wave" aria-hidden="true"></canvas>
  <input type="range" id="seek" min="0" max="1" step=".001" value="0" disabled aria-label="Playback position">
 </div>
 <div class="row" id="times">
  <div class="clock"><span id="elapsed">0:00.0</span> / <span id="length"></span></div>
  <div class="small">Passage · 0:08.22 – 0:19.12</div>
 </div>
 <p id="status" role="status">Preparing the recordings…</p>
</section>
<section id="sections">
 <div class="row"><h2>Bass arrivals</h2><span class="small">Select a note to hear its approach.</span></div>
 <div id="cues"></div>
</section>
<footer>
 <div id="keys" class="flex">
  <span><kbd>Space</kbd> Play or pause</span>
  <span><kbd>A</kbd> <kbd>B</kbd> <kbd>E</kbd> Switch</span>
  <span><kbd>R</kbd> Lead-in</span>
  <span><kbd>L</kbd> Loop</span>
  <span><kbd>←</kbd> <kbd>→</kbd> 5 seconds</span>
 </div>
 <span>Offline audio · No choices are saved.</span>
</footer>
<noscript>Open this page with JavaScript enabled to hear the performances.</noscript>
</main>
"""

APP = r"""<script>
'use strict'
const $=id=>document.getElementById(id),seek=$('seek')
const takes=['A','B','earlier']
const arrivals=[['A',12.48],['D',14.70],['B♭',17.07]]
const lead=8.22,tail=19.12
let selected=0,ctx,buffers,live=null,offset=0,duration=29.494
let peaks=[],raf,looping=false,drag=false,wasPlaying=false,activeCue=null
function clock(t){
 const n=Math.round(10*t)
 return Math.floor(n/600)+':'+String(Math.floor(n/10)%60).padStart(2,'0')+'.'+n%10
}
function choose(i){
 selected=i
 takes.forEach((key,k)=>$(key).setAttribute('aria-pressed',i===k))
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
 $('loop').textContent=looping?'Stop loop':'Loop passage'
 $('status').textContent=looping?'Looping the shaded passage. Switch takes at any time.':'Drag across the waveform to seek. The shaded passage includes all three bass arrivals.'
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
 c.fillStyle=looping?'#d4e6dc':'#e4ece1'
 c.fillRect(x(lead),0,x(tail-lead),101)
 for(const [note,t] of arrivals){
  c.fillStyle='#994124';c.fillRect(x(t),18,1,83)
  c.font='bold 13px Georgia,serif';c.textAlign='center';c.fillText(note,x(t),14)
 }
 c.textAlign='left'
 const step=[1,2,5,10,15,20,30,45,60,120,300].find(n=>x(n)>48)||600
 for(let t=0;t<duration;t+=step){
  c.fillStyle='#6e746329';c.fillRect(x(t),7,1,94)
  c.fillStyle='#646b60';c.font='11px monospace'
  if(x(t)<w-40)c.fillText(clock(t).slice(0,-2),x(t)+3,116)
 }
 const bars=Math.max(1,Math.floor(w/3)),values=peaks
 for(let i=0;i<bars;i++){
  const t=(i+.5)*duration/bars
  let p=0
  for(let j=Math.floor(i*values.length/bars);j<Math.ceil((i+1)*values.length/bars);j++)p=Math.max(p,values[j]||0)
  c.fillStyle=t>=lead&&t<tail?'#225b50':'#768477'
  const y=Math.max(1,p*39);c.fillRect(x(t)-1,59-y,2,2*y)
 }
}
async function setup(){
 try{
  ctx=new (window.AudioContext||window.webkitAudioContext)()
  const sources=await Promise.all(takes.map((_,i)=>{
   const raw=atob($('clip'+i).textContent),bytes=new Uint8Array(raw.length)
   for(let j=0;j<raw.length;j++)bytes[j]=raw.charCodeAt(j)
   return ctx.decodeAudioData(bytes.buffer)
  }))
  if(sources.some(b=>b.length!==sources[0].length))throw Error('Recordings must be the same length')
  buffers=sources;duration=buffers[0].duration
  seek.max=duration;$('length').textContent=clock(duration)
  for(const k of ['play','replay','loop','full','seek'])$(k).disabled=false
  arrivals.forEach(([note,t],i)=>{
   const b=document.createElement('button'),pitch=document.createElement('strong'),when=document.createElement('span')
   b.className='cue';pitch.textContent=note;when.className='clock';when.textContent='0:'+t.toFixed(2)
   b.append(pitch,when);b.onclick=()=>jump(t-1.3,true,looping,i)
   $('cues').append(b)
  })
  // One shared timeline keeps the blind comparison visually unchanged during switches.
  const raw=buffers.map(envelope)
  const mean=raw[0].map((_,i)=>raw.reduce((sum,x)=>sum+x[i],0)/raw.length)
  const scale=Math.max(.001,...mean)
  peaks=mean.map(v=>Math.pow(v/scale,.63))
  controls();tick();draw()
 }catch(e){$('status').textContent='Audio unavailable. Try another browser with MP3 support.'}
}
takes.forEach((id,i)=>$(id).onclick=()=>choose(i))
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
 const k=e.key.toLowerCase(),action=({' ':'play',a:'A',b:'B',e:'earlier',l:'loop',r:'replay'})[k]
 if(k==='arrowleft'||k==='arrowright'){e.preventDefault();jump(position()+(k==='arrowleft'?-5:5));return}
 if(action){e.preventDefault();if(!e.repeat)$(action).click()}
})
window.addEventListener('resize',draw)
setup()
</script>
</body>
</html>"""


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    build(parser.parse_args().root)
