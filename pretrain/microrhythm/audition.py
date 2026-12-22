"""Build a self-contained listening page from public playlist fields and blind WAVs.

Usage: python -B pretrain/microrhythm/audition.py local/rhythm/micro-02
Requires ffmpeg with libmp3lame. Only playlist.json and the two listen files
per exercise are read. Output is listen.html. No review key is needed.
"""
import argparse
import base64
import json
import math
from pathlib import Path
import re
import subprocess
import tempfile


def playlist(folder):
    items = json.loads((folder / 'playlist.json').read_text(encoding='utf-8'))
    if not isinstance(items, list) or not items:
        raise ValueError('Expected at least one exercise')
    seen = set()
    for item in items:
        key = str(item['id'])
        if not re.fullmatch(r'[A-Za-z0-9_-]+', key) or key in seen:
            raise ValueError('Each exercise needs a unique directory name')
        seen.add(key)
        safe = {k: str(item.get(k, '')) for k in ('title', 'subtitle', 'focus')}
        if not safe['title'].strip():
            raise ValueError('An exercise needs a title')
        safe['cues'] = []
        for c in item.get('cues', []):
            start, end = float(c['start']), float(c['end'])
            if not 0 <= start < end or not math.isfinite(end):
                raise ValueError('Each cue needs a nonnegative start and a later end')
            safe['cues'].append(dict(label=str(c['label']), start=start, end=end))
        yield folder / key / 'review/listen', safe


def encode(wav, target):
    # A seekable destination lets LAME write the delay and padding information.
    # Strip source metadata and chapter fields from both sides identically.
    subprocess.run([
        'ffmpeg', '-nostdin', '-loglevel', 'error', '-y', '-i', str(wav),
        '-map', '0:a:0', '-map_metadata', '-1', '-map_chapters', '-1',
        '-ar', '44100', '-ac', '2', '-c:a', 'libmp3lame', '-b:a', '256k',
        '-write_xing', '1', '-id3v2_version', '0', '-write_id3v1', '0',
        '-fflags', '+bitexact', '-flags:a', '+bitexact', str(target),
    ], check=True)


def build(folder):
    items = list(playlist(folder))
    public = json.dumps([item for _, item in items], ensure_ascii=False,
                        allow_nan=False, separators=(',', ':')).replace('<', r'\u003c')
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        path = Path(tmp) / 'listen.html'
        encoded = Path(tmp) / 'clip.mp3'
        with path.open('wb') as page:
            page.write(HEADER.encode('utf-8'))
            for i, (source, _) in enumerate(items):
                for side in ('A', 'B'):
                    encode(source / (side + '.wav'), encoded)
                    page.write(f'<script type="application/octet-stream" id="clip{i}{side}">'.encode())
                    page.write(base64.b64encode(encoded.read_bytes()))
                    page.write(b'</script>\n')
            page.write(APP.replace('__PLAYLIST__', public).encode('utf-8'))
        path.replace(folder / 'listen.html')
    print(f'Built {folder / "listen.html"} with {len(items)} exercise(s)')


HEADER = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>Schulenberg · Listening study</title>
<style>
*{box-sizing:border-box}
:root{--bg:#faf8f1;--ink:#202721;--dim:#63675e;--line:#cccfc2;--accent:#235c51;--pale:#e0eae1;--mono:ui-monospace,'SFMono-Regular',Consolas,monospace}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.45 -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif}
main{max-width:930px;margin:auto;padding:clamp(18px,5vw,54px) clamp(17px,4vw,40px) 30px}
header,footer,.row,.controls,.sides,.cue,.pair{display:flex;align-items:center;gap:10px}
header,footer,.row{justify-content:space-between;flex-wrap:wrap}
header{border-top:2px solid var(--ink);padding:13px 0;color:var(--dim)}
.tag{font-weight:600;text-transform:uppercase;letter-spacing:.14em;font-size:11px}
small,.muted,footer{font-size:13px;color:var(--dim)}
h1,h2,p{margin:0}
h1,h2{font-family:Georgia,serif;font-weight:normal;line-height:1.12;letter-spacing:-.035em}
h1{font-size:clamp(37px,5vw,52px)}
h2{font-size:26px}
button{color:var(--ink);background:transparent;border:1px solid #acb2a7;border-radius:6px;font:inherit;font-weight:500;line-height:1.3;cursor:pointer;min-height:42px;padding:8px 14px}
button:disabled{opacity:.52;cursor:default}
button:enabled:hover{background:#edece3}
button:focus-visible,input:focus-visible{outline:3px solid #ce813c;outline-offset:3px}
nav{display:flex;gap:8px;flex-wrap:wrap;margin:8px 0 26px}
nav button{min-height:36px;font-size:14px}
nav button[aria-current=true]{border-color:var(--accent);background:var(--pale);color:#183f38}
#subtitle{font-size:15px;margin:4px 0 10px;color:var(--dim)}
#focus{max-width:69ch;font-size:16px;line-height:1.5}
.player{margin:22px 0 23px;border-block:1px solid var(--line);padding:18px 0 15px}
.controls{justify-content:space-between;align-items:center;flex-wrap:wrap}
#play{display:flex;align-items:center;justify-content:center;gap:9px;background:var(--ink);color:#fff;border-color:var(--ink);min-width:111px;min-height:48px;font-size:16px}
#play:enabled:hover{background:var(--accent)}
#symbol{font:15px var(--mono)}
.pair{gap:7px}
.sides{gap:0}
.sides button{min-width:83px;min-height:48px;font:bold 21px var(--mono)}
#A{border-radius:6px 0 0 6px}
#B{border-radius:0 6px 6px 0;border-left:0}
.sides button[aria-pressed=true],#loop[aria-pressed=true]{color:#fff;background:var(--accent);border-color:var(--accent)}
#tip{flex:1;max-width:225px;text-align:right}
#track{height:114px;position:relative;margin-top:18px}
#track canvas,#seek{display:block;position:absolute;inset:0;width:100%;height:100%;margin:0}
#seek{appearance:none;-webkit-appearance:none;cursor:pointer;background:transparent}
#seek::-webkit-slider-runnable-track{height:100%;background:transparent}
#seek::-webkit-slider-thumb{appearance:none;-webkit-appearance:none;background:var(--ink);height:114px;width:2px;border:0}
#seek::-moz-range-track{background:transparent}
#seek::-moz-range-thumb{background:var(--ink);height:114px;width:2px;border:0;border-radius:0}
.times{margin-top:7px;font:14px var(--mono)}
#status{font:13px/1.4 -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;color:var(--dim);text-align:center;flex:1}
#cueList{margin-top:13px;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(218px,100%),1fr));gap:9px}
.cue{align-items:flex-start;gap:6px;flex-direction:column;text-align:left;padding:13px;line-height:1.4}
.cue span{font:13px var(--mono);color:var(--dim)}
.cue[aria-pressed=true]{background:var(--pale);border-color:var(--accent)}
#cueNote{margin-top:6px}
footer{margin-top:26px;padding-top:15px;border-top:1px solid var(--line)}
kbd{font:12px var(--mono);border:1px solid var(--line);background:#f4f2ea;padding:2px 5px;border-radius:4px}
.keys{display:flex;flex-wrap:wrap;gap:11px}
[hidden]{display:none!important}
@media(max-width:610px){
 main{padding-top:18px}
 header{gap:2px}
 nav{margin:6px 0 18px;gap:6px}
 nav button{font-size:13px;padding:8px 10px}
 .player{margin:18px 0}
 .controls{gap:8px}
 #tip{order:3;max-width:none;flex-basis:100%;text-align:left}
 #play{min-width:91px}
 #restart{padding-inline:10px}
 .sides button{min-width:56px}
 #cueList{grid-template-columns:1fr}
 .cue{flex-direction:row;justify-content:space-between;align-items:center}
 .cue span{white-space:nowrap}
 #status{font-size:12px}
 .times{font-size:12px;gap:5px}
 #track{margin-top:11px}
 .keys{display:none}
}
@media(max-width:355px){#restart{font-size:12px;padding-inline:6px}.sides button{min-width:43px}}
</style>
</head>
<body>
<main>
<header><span class="tag">Schulenberg &nbsp; / &nbsp; Listening study</span><small>Each exercise is shuffled separately.</small></header>
<nav id="exercises" aria-label="Exercises"></nav>
<h1 id="title"></h1>
<p id="subtitle"></p>
<p id="focus"></p>
<section class="player" aria-label="Compare performances">
 <div class="controls">
  <div class="pair">
   <button id="play" disabled><span id="symbol" aria-hidden="true">▶</span><span id="action">Play</span></button>
   <button id="restart" disabled>From start</button>
  </div>
  <p id="tip" class="muted">Switch A and B at any point. Both keep the same place.</p>
  <div class="sides" role="group" aria-label="Performance">
   <button id="A" aria-pressed="true" aria-keyshortcuts="A">A</button>
   <button id="B" aria-pressed="false" aria-keyshortcuts="B">B</button>
  </div>
 </div>
 <div id="track">
  <canvas id="wave" aria-hidden="true"></canvas>
  <input aria-label="Playback position" id="seek" type="range" min="0" max="1" step="0.001" value="0" disabled>
 </div>
 <div class="row times"><span id="time">0:00.0</span><span id="status" role="status"></span><span id="duration">0:00.0</span></div>
</section>
<section id="phrases" aria-label="Phrase cues">
 <div class="row">
  <h2>Play from a cue</h2>
  <button id="loop" aria-pressed="false" aria-keyshortcuts="L" disabled>Loop phrase</button>
 </div>
 <p class="muted" id="cueNote">Choose a cue to hear it in context. Loop repeats just the selected phrase.</p>
 <div id="cueList"></div>
</section>
<footer>
 <div class="keys">
  <span><kbd>Space</kbd> Play or pause</span><span><kbd>A</kbd> <kbd>B</kbd> Switch</span>
  <span><kbd>←</kbd> <kbd>→</kbd> 5 seconds</span><span id="loopKey"><kbd>L</kbd> Loop</span>
 </div>
 <span>Offline audio · No choices are saved.</span>
</footer>
<noscript>Open this file in a browser with JavaScript enabled to play the comparison.</noscript>
</main>
"""

APP = r"""<script>
'use strict'
const items=__PLAYLIST__
const $=id=>document.getElementById(id)
const sides=['A','B']
let ctx, buffers, live, selected=0, index=0, generation=0, raf, busy=false
let offset=0, duration=0, cue=null, looping=false, peaks=[], dragging=false, wasPlaying=false
function clock(t){
 const tenths=Math.round(10*t)
 return Math.floor(tenths/600)+':'+String(Math.floor(tenths/10)%60).padStart(2,'0')+'.'+tenths%10
}
function position(){
 if(!live)return offset
 const t=live.at+Math.max(0,ctx.currentTime-live.when)
 return looping && t>=cue.end ? cue.start+(t-cue.start)%(cue.end-cue.start) : Math.min(duration,t)
}
function setSide(i){
 selected=i
 sides.forEach((s,j)=>{
  $(s).setAttribute('aria-pressed',i===j)
  if(!live)return
  const gain=live.gains[j].gain, now=ctx.currentTime, previous=gain.value
  if(gain.cancelAndHoldAtTime)gain.cancelAndHoldAtTime(now)
  else{gain.cancelScheduledValues(now);gain.setValueAtTime(previous,now)}
  gain.linearRampToValueAtTime(Number(i===j),now+.026)
 })
}
function controls(){
 $('action').textContent=live?'Pause':'Play'
 $('symbol').textContent=live?'Ⅱ':'▶'
 $('loop').setAttribute('aria-pressed',looping)
 $('loop').textContent=looping?'Looping phrase':'Loop phrase'
 $('loop').disabled=!buffers||!cue
 for(const el of $('cueList').children)el.setAttribute('aria-pressed',Number(el.dataset.cue)===items[index].cues.indexOf(cue))
 $('status').textContent=looping?'Loop '+clock(cue.start)+' – '+clock(cue.end):'Drag to seek'
}
function tick(){
 const t=position()
 $('time').textContent=clock(t)
 $('seek').value=t
 $('seek').setAttribute('aria-valuetext',clock(t))
 if(live){
  if(!looping && t>=duration){halt();offset=duration}
  else raf=requestAnimationFrame(tick)
 }
}
function halt(){
 cancelAnimationFrame(raf)
 if(!live)return
 offset=position()
 const now=ctx.currentTime, g=live.master.gain
 g.cancelScheduledValues(now);g.setValueAtTime(g.value,now);g.linearRampToValueAtTime(0,now+.009)
 for(const node of live.nodes)node.stop(now+.012)
 live=null
 controls()
}
function start(){
 if(!buffers)return
 if(ctx.state!=='running')ctx.resume().catch(()=>{$('status').textContent='Press Play to resume audio'})
 if(live)halt()
 if(offset>=duration)offset=0
 if(looping&&(offset<cue.start||offset>=cue.end))offset=cue.start
 const master=ctx.createGain(), gains=[], nodes=[]
 master.connect(ctx.destination)
 for(let i=0;i<2;i++){
  const node=ctx.createBufferSource(), g=ctx.createGain()
  node.buffer=buffers[i]
  if(looping){node.loop=true;node.loopStart=cue.start;node.loopEnd=cue.end}
  g.gain.value=Number(i===selected)
  node.connect(g).connect(master)
  gains.push(g);nodes.push(node)
 }
 const when=ctx.currentTime+.02
 master.gain.setValueAtTime(0,when);master.gain.linearRampToValueAtTime(1,when+.009)
 live={nodes,gains,master,when,at:offset}
 for(const node of nodes)node.start(when,offset)
 controls();tick()
}
function jump(t,resume=!!live){
 halt()
 offset=Math.max(0,Math.min(duration,t))
 if(looping&&(offset<cue.start||offset>=cue.end))looping=false
 if(resume&&offset<duration)start()
 else{controls();tick()}
 draw()
}
function loop(){
 if(!cue||!buffers)return
 const resume=!!live
 halt()
 looping=!looping
 if(looping&&(offset<cue.start||offset>=cue.end))offset=cue.start
 if(resume)start()
 else{controls();tick()}
 draw()
}
function envelope(){
 const values=new Float32Array(1100)
 for(const b of buffers){
  for(let c=0;c<b.numberOfChannels;c++){
   const x=b.getChannelData(c)
   for(let j=0;j<values.length;j++){
    let max=0
    const end=Math.floor((j+1)*x.length/values.length)
    for(let k=Math.floor(j*x.length/values.length);k<end;k++)max=Math.max(max,Math.abs(x[k]))
    values[j]+=max/(2*b.numberOfChannels)
   }
  }
 }
 const scale=Math.max(.001,...values)
 peaks=values.map(v=>Math.sqrt(v/scale))
}
function draw(){
 const canvas=$('wave'), w=canvas.clientWidth, h=canvas.clientHeight, scale=window.devicePixelRatio||1
 canvas.width=Math.round(w*scale);canvas.height=Math.round(h*scale)
 const c=canvas.getContext('2d')
 c.scale(scale,scale)
 if(!duration||!peaks.length)return
 if(cue){
  c.fillStyle=looping?'#c7e0d1':'#e1e9dd'
  c.fillRect(w*cue.start/duration,0,w*(cue.end-cue.start)/duration,h)
 }
 c.fillStyle='#60685e';c.font='11px monospace'
 const step=[1,2,5,10,15,30,60,120,300,600].find(v=>v*w/duration>=68)||1200
 for(let t=0;t<duration;t+=step){
  const x=w*t/duration
  c.fillStyle='#c9cdc0';c.fillRect(x,0,1,h-16)
  c.fillStyle='#60685e'
  if(x+40<w)c.fillText(clock(t).slice(0,-2),x+4,h-3)
 }
 const count=Math.max(1,Math.floor(w/3))
 for(let i=0;i<count;i++){
  const x=(i+.5)*w/count, t=x*duration/w
  let y=0
  for(let j=Math.floor(i*peaks.length/count);j<Math.ceil((i+1)*peaks.length/count);j++)y=Math.max(y,peaks[j])
  c.fillStyle=cue&&t>=cue.start&&t<cue.end?'#22574b':'#707d73'
  c.fillRect(x-1,49-y*44,2,Math.max(1,88*y))
 }
 for(const q of items[index].cues){
  c.fillStyle='#235c51';c.fillRect(w*q.start/duration,0,2,8)
 }
}
async function decode(id){
 const raw=atob($(id).textContent), bytes=new Uint8Array(raw.length)
 for(let i=0;i<bytes.length;i++)bytes[i]=raw.charCodeAt(i)
 return ctx.decodeAudioData(bytes.buffer)
}
async function choose(i){
 const token=++generation, item=items[i]
 halt()
 index=i;cue=null;looping=false;dragging=false;offset=0;duration=0;peaks=[];buffers=null
 setSide(0)
 for(const [j,button] of Array.from($('exercises').children).entries())button.setAttribute('aria-current',i===j)
 for(const field of ['title','subtitle','focus'])$(field).textContent=item[field]
 $('phrases').hidden=$('loopKey').hidden=!item.cues.length
 $('cueList').replaceChildren()
 $('duration').textContent='–:––'
 for(const id of ['play','seek','restart','loop'])$(id).disabled=true
 $('status').textContent='Preparing audio…'
 draw();tick()
 try{
  ctx??=new (window.AudioContext||window.webkitAudioContext)()
  const pair=await Promise.all(sides.map(s=>decode('clip'+i+s)))
  if(token!==generation)return
  const n=Math.max(...pair.map(b=>b.length))
  // Preserve both complete takes. Pad the shorter tail for a shared loop.
  buffers=pair.map(b=>{
   if(b.length===n)return b
   const padded=ctx.createBuffer(b.numberOfChannels,n,b.sampleRate)
   for(let j=0;j<b.numberOfChannels;j++)padded.copyToChannel(b.getChannelData(j),j)
   return padded
  })
  duration=buffers[0].duration
  $('duration').textContent=clock(duration);$('seek').max=duration
  for(const id of ['play','seek','restart'])$(id).disabled=false
  item.cues.forEach((q,j)=>{
   const b=document.createElement('button'), when=document.createElement('span')
   b.className='cue';b.dataset.cue=j
   b.disabled=q.end>duration+.01||q.start>=duration
   if(!b.disabled){q.end=Math.min(q.end,duration);cue??=q}
   when.textContent=clock(q.start)+' – '+clock(q.end)
   b.append(document.createTextNode(q.label),when)
   b.onclick=()=>{halt();cue=q;jump(q.start,true)}
   $('cueList').append(b)
  })
  envelope();draw();controls();tick()
 }catch(e){
  if(token===generation)$('status').textContent='Audio unavailable. Open the saved page in a browser.'
 }
}
items.forEach((item,i)=>{
 const b=document.createElement('button')
 b.textContent=item.title;b.onclick=()=>choose(i)
 $('exercises').append(b)
})
$('exercises').hidden=items.length<2
$('play').onclick=()=>live?halt():start()
$('restart').onclick=()=>{halt();looping=false;jump(0,true)}
$('loop').onclick=loop
sides.forEach((s,i)=>$(s).onclick=()=>setSide(i))
$('seek').oninput=()=>{
 if(!dragging){wasPlaying=!!live;dragging=true}
 jump(Number($('seek').value),false)
}
$('seek').onchange=()=>{
 if(dragging&&wasPlaying&&offset<duration)start()
 dragging=false
}
window.addEventListener('keydown',e=>{
 if(e.altKey||e.ctrlKey||e.metaKey||!buffers)return
 if(e.key==='ArrowLeft'||e.key==='ArrowRight'){
  e.preventDefault();jump(position()+(e.key==='ArrowLeft'?-5:5));return
 }
 const k=e.key.toLowerCase()
 if(![' ','a','b','l'].includes(k))return
 e.preventDefault()
 if(e.repeat)return
 if(k===' ')$('play').click()
 else if(k==='l')loop()
 else setSide(k==='a'?0:1)
})
window.addEventListener('resize',draw)
choose(0)
</script>
</body>
</html>
"""

if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('directory', type=Path)
    build(cli.parse_args().directory)
