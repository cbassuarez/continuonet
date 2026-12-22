"""Bundle a timed listening comparison from voices.json and the available MP3s."""
import argparse
import base64
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory


def manifest(root):
    source = json.loads((root/'voices.json').read_text(encoding='utf-8'))
    seconds = float(source['seconds'])
    if not math.isfinite(seconds) or seconds<=0:
        raise ValueError('Expected a positive duration')
    cues = []
    for row in source['cues']:
        cue = {k:float(row[k]) for k in ('start','end','arrival')}
        if not 0<=cue['start']<=cue['arrival']<cue['end']<=seconds+.05:
            raise ValueError('Invalid cue bounds')
        cue.update(label=str(row['label']),notes=[])
        for n in row['notes']:
            note = dict(start=float(n['start']),end=float(n['end']),voice=n['voice'],label=str(n['label']))
            if note['voice'] not in ('upper','lower') or not note['start']<note['end']:
                raise ValueError('Check the voice and sounding span')
            if note['start']<cue['end'] and note['end']>cue['start']:
                cue['notes'].append(note)
        cue['notes'].sort(key=lambda n:n['start'])
        cues.append(cue)
    if len(cues)!=3:
        raise ValueError('Expected three passages')
    paths = [root/'full.mp3',root/'earlier.mp3']
    names = ['New reading','Earlier B']
    if (root/'plain.mp3').is_file():
        paths.append(root/'plain.mp3')
        names.append('Same unornamented line')
    if any(not p.resolve().is_relative_to(root) or not p.is_file() for p in paths):
        raise ValueError('Expected local MP3 recordings')
    return paths,dict(seconds=seconds,cues=cues,names=names)


def build(root):
    root = root.resolve()
    paths,data = manifest(root)
    payload=json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('<',r'\u003c')
    with TemporaryDirectory(dir=root) as tmp:
        path = Path(tmp)/'listen.html'
        with path.open('wb') as page:
            page.write(HTML.encode('utf-8'))
            for i,p in enumerate(paths):
                page.write(f'<script type="application/octet-stream" id="clip{i}">'.encode())
                page.write(base64.b64encode(p.read_bytes()))
                page.write(b'</script>\n')
            page.write(APP.replace('__DATA__',payload).encode('utf-8'))
        path.replace(root/'listen.html')
    print(f"Built {root/'listen.html'} with {len(paths)} recordings")


HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>Through the cadence</title>
<style>
*{box-sizing:border-box}
:root{--paper:#faf8f0;--ink:#202822;--dim:#59635b;--sage:#225b50;--rust:#964123;--rule:#cecec1;--mono:ui-monospace,'SFMono-Regular',Consolas,monospace}
body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.48 -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif}
main{max-width:970px;padding:clamp(16px,4vw,42px) clamp(15px,4vw,40px) 26px;margin:auto}
header{border-top:2px solid;padding:13px 0 19px}
h1,h2,p{margin:0}
h1,h2{font:normal 25px/1.1 Georgia,serif;letter-spacing:-.035em}
h1{font-size:clamp(35px,5vw,52px);margin:14px 0 7px}
.small,footer{font-size:13px;color:var(--dim)}
.tag{font-size:11px;font-weight:600;color:var(--sage);letter-spacing:.15em;text-transform:uppercase}
.row,.flex,.controls,footer{display:flex;align-items:center;flex-wrap:wrap;gap:9px}
.row,footer{justify-content:space-between}
button,input{cursor:pointer;color:inherit;font:inherit}
button{padding:9px 13px;border-radius:5px;border:1px solid #b6b9af;min-height:43px;background:transparent;font-size:14px;line-height:1.32}
button:disabled{opacity:.5;cursor:default}
button:enabled:hover{background:#efefe2;border-color:var(--sage)}
button:focus-visible,input:focus-visible{outline:3px solid #b96128;outline-offset:3px}
#takes{border-block:1px solid var(--rule);padding:15px 0;display:flex;gap:7px}
#takes button{min-height:46px;font-size:16px;flex:1}
#takes button[aria-pressed=true]{background:var(--sage);border-color:var(--sage);color:white}
#cues{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:16px 0 12px}
.cue{display:flex;gap:4px 10px;align-items:baseline;justify-content:space-between;flex-wrap:wrap;padding:12px 13px}
.cue strong{font:20px Georgia,serif;letter-spacing:-.025em}
.cue[aria-pressed=true]{background:#e1ece2;color:#194b40;border-color:var(--sage)}
.clock{font:12px/1.4 var(--mono);white-space:nowrap}
#play,#loop[aria-pressed=true]{color:white;border-color:var(--ink);background:var(--ink)}
#play{font-size:16px;min-width:106px}
#play:hover,#loop[aria-pressed=true]:hover{background:var(--sage)}
#loop{margin-left:auto}
#times{margin-top:9px;display:flex;align-items:center;gap:10px}
#seek{flex:1;width:0;min-width:0;height:25px;margin:0;accent-color:var(--sage)}
#status{font-size:13px;color:var(--dim);min-height:21px}
#chart,#other{border-top:1px solid var(--rule);padding-top:16px;margin-top:17px}
#notation{display:grid;grid-template-columns:80px minmax(0,1fr);--height:78px;--ruler:28px;margin:12px 0 8px}
#names{padding-top:var(--ruler)}
#names>div,.lane{height:var(--height);border-block-start:1px solid var(--rule);position:relative}
#names>div{padding-top:15px;font:italic 17px Georgia,serif}
#names b{display:block;color:var(--sage);font:16px/1.75 var(--mono)}
#names #nowLower{color:var(--rust)}
#pitchNames{font-size:13px;margin:4px 0 9px}
#pitchNames p{display:grid;grid-template-columns:58px minmax(0,1fr);gap:2px}
#pitchNames b{color:var(--sage)}
#pitchNames p:last-child b{color:var(--rust)}
#scroll{overflow-x:auto;overscroll-behavior-x:contain;scrollbar-width:thin}
#lines{position:relative;isolation:isolate;overflow:hidden}
#ruler{height:var(--ruler);color:var(--dim);font:11px var(--mono)}
.grid{position:absolute;top:0;bottom:0;padding:6px 0 0 4px;border-left:1px solid #293b291d;z-index:-1}
#arrival{position:absolute;top:0;bottom:0;border-left:1px dashed #814025;z-index:1;pointer-events:none}
#arrival span{display:block;background:var(--paper);font:italic 15px Georgia,serif;color:#88402a;white-space:nowrap;padding:2px 6px;transform:translateX(-50%)}
#cursor{position:absolute;top:0;bottom:0;width:2px;pointer-events:none;background:#13241d;z-index:4}
#cursor:before{content:'';position:absolute;top:0;left:-4px;border:5px solid transparent;border-top-color:#13241d}
.pitch{position:absolute;height:23px;min-width:2px;border-radius:3px;background:#b7d7ca;color:#12362e;white-space:nowrap;display:flex;align-items:center;justify-content:center;font:600 13px/1 -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;box-shadow:inset -1px 0 var(--paper)}
#lower .pitch{background:#eccab4;color:#67321d}
.pitch.now{background:var(--sage);color:white;z-index:2}
#lower .pitch.now{background:var(--rust);color:white;z-index:2}
#upper,#lower{pointer-events:none}
#local{position:absolute;inset:0;margin:0;width:100%;height:100%;opacity:0;z-index:5;cursor:crosshair}
#lines:focus-within{box-shadow:inset 0 0 0 2px var(--sage)}
footer{margin-top:20px;padding-top:14px;border-top:1px solid var(--rule)}
kbd{font:12px var(--mono);padding:2px 5px;border:1px solid var(--rule);border-radius:4px}
[hidden]{display:none!important}
@media(max-width:660px){
header{padding:11px 0 13px}
#takes{padding:12px 0;flex-wrap:wrap}
#takes button{font-size:15px;min-height:41px;padding-inline:6px}
#takes button:nth-child(3){flex-basis:100%}
#cues{gap:5px;margin:12px 0}
.cue{padding:9px 6px;justify-content:center;align-items:center;flex-direction:column}
.cue strong{font-size:16px}
.clock{font-size:11px}
.controls{display:grid;grid-template-columns:1fr 1fr;gap:6px}
.controls button{padding-inline:6px}
#loop{margin-left:0}
#notation{grid-template-columns:55px minmax(0,1fr);--height:72px}
#names>div{font-size:15px}
#names b{font-size:14px}
#keys{display:none}
}
</style>
</head>
<body>
<main>
<header>
 <div class="row"><span class="tag">Continuo · Listening study</span><span class="small">D minor · Harpsichord</span></div>
 <h1>Through the cadence</h1>
 <p>Choose a passage or play the whole piece. Switch readings as you listen to keep your place.</p>
</header>
<div id="takes" role="group" aria-label="Readings"></div>
<div id="cues" role="group" aria-label="Play a passage"></div>
<section aria-label="Playback">
 <div class="controls">
  <button id="play" disabled>▶ Play</button>
  <button id="replay" disabled>Replay passage</button>
  <button id="whole" disabled>Play whole piece</button>
  <button id="loop" aria-pressed="false" disabled>Loop passage</button>
 </div>
 <div id="times">
  <span id="elapsed" class="clock"></span>
  <input type="range" id="seek" min="0" max="1" step=".001" value="0" disabled aria-label="Position in the whole piece">
  <span id="length" class="clock"></span>
 </div>
 <p id="status" role="status">Preparing recordings…</p>
</section>
<section id="chart" aria-label="Note timing in the new reading">
 <div class="row"><h2 id="passage"></h2><span class="small">Note timing · New reading</span></div>
 <div id="notation">
  <div id="names"><div>Upper<b id="nowUpper"></b></div><div>Lower<b id="nowLower"></b></div></div>
  <div id="scroll">
   <div id="lines">
    <div id="ruler"></div>
    <div class="lane" id="upper"></div>
    <div class="lane" id="lower"></div>
    <div id="arrival"><span>Arrival</span></div>
    <div id="cursor"></div>
    <input type="range" id="local" aria-label="Position in this passage" step=".001" disabled>
   </div>
  </div>
 </div>
 <div id="pitchNames" hidden></div>
 <p class="small">The two outer parts of the right hand are shown. The middle part holds A across each arrival. Select a point to hear it.</p>
</section>
<p class="small" id="other" hidden>The timing display follows the new reading. Switch back to see it.</p>
<footer>
 <div id="keys" class="flex">
  <span><kbd>Space</kbd> Play or pause</span>
  <span id="shortcuts"></span>
  <span><kbd>R</kbd> Replay</span>
  <span><kbd>L</kbd> Loop</span>
  <span><kbd>←</kbd> <kbd>→</kbd> 5 seconds</span>
 </div>
 <span>Offline listening</span>
</footer>
<noscript>Open this page with JavaScript enabled to hear the performances.</noscript>
</main>
"""

APP = r"""<script>
'use strict'
const {seconds,cues,names}=__DATA__
const $=id=>document.getElementById(id),seek=$('seek'),local=$('local')
const add=(parent,tag,cls='',text='')=>{
 const el=document.createElement(tag);el.className=cls;el.textContent=text;parent.append(el);return el
}
const clamp=(n,a,b)=>Math.max(a,Math.min(b,n))
const clock=t=>{const n=Math.round(10*t);return Math.floor(n/600)+':'+String(Math.floor(n/10)%60).padStart(2,'0')+'.'+n%10}
let selected=0,ctx,buffers,live=null,duration=seconds,raf,looping=false,whole=false,drag=false,resume=false
let passage=1,cue=cues[1],offset=cue.start,blocks=[]
function height(label){
 const match=/^([A-Ga-g])([♯♭#b♮]*)(-?\d+)$/.exec(label)
 if(!match)return 0
 const [,letter,accidental,octave]=match
 return (+octave)*12+({C:0,D:2,E:4,F:5,G:7,A:9,B:11})[letter.toUpperCase()]
   +Array.from(accidental).reduce((sum,a)=>sum+('♯#'.includes(a)?1:'♭b'.includes(a)?-1:0),0)
}
const pct=t=>100*(t-cue.start)/(cue.end-cue.start)+'%'
function chart(){
 $('passage').textContent=cue.label
 local.min=cue.start;local.max=cue.end
 const span=cue.end-cue.start
 $('arrival').style.left=pct(cue.arrival)
 $('ruler').replaceChildren()
 const step=[.5,1,2,3,5,10,15,30].find(s=>s*$('lines').clientWidth/span>=54)||30
 for(let t=Math.ceil(cue.start/step)*step;t<cue.end;t+=step){
  const show=Math.abs(t-cue.arrival)*$('lines').clientWidth/span>49
  const g=add($('ruler'),'span','grid',show?t+'s':'');g.style.left=pct(t)
 }
 blocks=[]
 for(const voice of ['upper','lower']){
  const notes=cue.notes.filter(n=>n.voice===voice),lane=$(voice)
  const y=notes.map(n=>height(n.label)),lo=Math.min(...y),hi=Math.max(...y)
  lane.replaceChildren()
  notes.forEach((n,i)=>{
   const start=Math.max(n.start,cue.start),end=Math.min(n.end,cue.end)
   const el=add(lane,'span','pitch',n.label)
   el.style.left=pct(start);el.style.width=100*(end-start)/span+'%'
   el.style.top='calc('+(hi===lo?50:25+50*(hi-y[i])/(hi-lo))+'% - 11px)'
   el.setAttribute('aria-label',n.label+' · '+clock(n.start)+' – '+clock(n.end))
   blocks.push({el,n})
  })
 }
 const key=$('pitchNames')
 key.replaceChildren();key.hidden=true
 for(const {el,n} of blocks){
  if(el.clientWidth<9*n.label.length+7){el.textContent='';key.hidden=false}
 }
 if(!key.hidden)for(const [voice,title] of [['upper','Upper'],['lower','Lower']]){
  const line=add(key,'p')
  add(line,'b','',title)
  add(line,'span','',cue.notes.filter(n=>n.voice===voice).map(n=>n.label).join(' · '))
 }
 mark(position())
}
function mark(t){
 if(selected!==0)return
 const within=t>=cue.start&&t<=cue.end
 $('cursor').hidden=!within
 $('cursor').style.left=pct(clamp(t,cue.start,cue.end))
 local.value=clamp(t,cue.start,cue.end)
 const labels={upper:[],lower:[]}
 for(const {el,n} of blocks){
  const on=within&&t>=n.start&&t<n.end
  el.classList.toggle('now',on)
  if(on)labels[n.voice].push(n.label)
 }
 for(const v of ['Upper','Lower']){
  const text=labels[v.toLowerCase()].join(' ')||'–'
  const el=$('now'+v)
  if(el.textContent!==text)el.textContent=text
 }
}
function choose(i){
 selected=i
 Array.from($('takes').children).forEach((b,j)=>b.setAttribute('aria-pressed',i===j))
 $('chart').hidden=i!==0;$('other').hidden=i===0
 if(!i)chart()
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
 return looping&&t>=cue.end?cue.start+(t-cue.start)%(cue.end-cue.start):Math.min(whole?duration:cue.end,t)
}
function tick(){
 const t=position();seek.value=t;$('elapsed').textContent=clock(t)
 seek.setAttribute('aria-valuetext',clock(t))
 if(whole){
  let j=0
  cues.forEach((q,i)=>{if(q.start<=t)j=i})
  if(j!==passage){passage=j;cue=cues[j];if(!selected)chart();controls()}
 }
 mark(t)
 if(live)raf=requestAnimationFrame(tick)
}
function controls(){
 $('play').textContent=live?'Ⅱ Pause':'▶ Play'
 $('loop').setAttribute('aria-pressed',looping)
 $('loop').textContent=looping?'Stop loop':'Loop passage'
 $('status').textContent=(looping?'Looping ':whole?'Whole piece · ':'Passage · ')+cue.label+' · '+clock(cue.start)+' – '+clock(cue.end)
 Array.from($('cues').children).forEach((b,i)=>b.setAttribute('aria-pressed',passage===i))
}
function halt(){
 cancelAnimationFrame(raf)
 if(!live)return
 offset=position()
 const now=ctx.currentTime,p=live.master.gain
 p.cancelScheduledValues(now);p.setValueAtTime(p.value,now);p.linearRampToValueAtTime(0,now+.008)
 for(const n of live.nodes){n.onended=null;n.stop(now+.01)}
 live=null;controls()
}
function play(){
 if(!buffers)return
 if(live)halt()
 if(ctx.state!=='running')ctx.resume().catch(()=>{$('status').textContent='Press Play to resume audio.'})
 if(whole&&offset>=duration)offset=0
 if(!whole&&(offset<cue.start||offset>=cue.end))offset=cue.start
 const master=ctx.createGain(),nodes=[],gains=[]
 master.connect(ctx.destination)
 buffers.forEach((buffer,i)=>{
  const node=ctx.createBufferSource(),gain=ctx.createGain()
  node.buffer=buffer
  if(looping){node.loop=true;node.loopStart=cue.start;node.loopEnd=cue.end}
  gain.gain.value=Number(i===selected)
  node.connect(gain).connect(master)
  nodes.push(node);gains.push(gain)
 })
 const when=ctx.currentTime+.02
 master.gain.setValueAtTime(0,when);master.gain.linearRampToValueAtTime(1,when+.008)
 live={at:offset,when,master,nodes,gains}
 nodes[0].onended=()=>{
  if(!live||live.nodes!==nodes)return
  cancelAnimationFrame(raf);live=null;offset=whole?duration:cue.end;controls();tick()
 }
 for(const node of nodes){
  if(looping||whole)node.start(when,offset)
  else node.start(when,offset,cue.end-offset)
 }
 controls();tick()
}
function jump(t,start,all=false,repeat=false,i=passage){
 if(!buffers)return
 halt();passage=i;cue=cues[i];whole=all;looping=repeat
 offset=clamp(t,0,duration)
 if(!selected)chart()
 if(start)play()
 else{controls();tick()}
}
async function setup(){
 try{
  ctx=new (window.AudioContext||window.webkitAudioContext)()
  const sources=await Promise.all(names.map((_,i)=>{
   const raw=atob($('clip'+i).textContent),bytes=new Uint8Array(raw.length)
   for(let j=0;j<raw.length;j++)bytes[j]=raw.charCodeAt(j)
   return ctx.decodeAudioData(bytes.buffer)
  }))
  if(sources.some(b=>b.length!==sources[0].length))throw Error('Recordings must be the same length')
  buffers=sources;duration=buffers[0].duration
  seek.max=duration;$('length').textContent=clock(duration)
  for(const q of cues)q.end=Math.min(q.end,duration)
  for(const k of ['play','replay','loop','whole','seek','local'])$(k).disabled=false
  for(const b of $('cues').children)b.disabled=false
  controls();tick();chart()
 }catch(e){$('status').textContent='Audio unavailable. Check the recording lengths or try another browser.'}
}
names.forEach((name,i)=>{
 const b=add($('takes'),'button','',name)
 b.onclick=()=>choose(i);b.setAttribute('aria-keyshortcuts',String(i+1))
 add($('shortcuts'),'kbd','',String(i+1))
})
$('shortcuts').append(' Switch')
cues.forEach((q,i)=>{
 const b=add($('cues'),'button','cue')
 add(b,'strong','',q.label);add(b,'span','clock',clock(q.start))
 b.disabled=true;b.onclick=()=>jump(q.start,true,false,looping,i)
})
$('play').onclick=()=>live?halt():play()
$('whole').onclick=()=>jump(0,true,true,false,0)
$('replay').onclick=()=>jump(cue.start,true,false,looping)
$('loop').onclick=()=>{
 const t=position(),inside=cue.start<=t&&t<cue.end
 jump(inside?t:cue.start,!looping||!!live,false,!looping)
}
for(const slider of [seek,local]){
 slider.oninput=()=>{
  if(!drag){drag=true;resume=!!live||slider===local}
  const t=+slider.value
  jump(t,false,slider===seek,slider===local&&looping)
 }
 slider.onchange=()=>{if(drag&&resume&&offset<duration)play();drag=false}
}
window.addEventListener('keydown',e=>{
 if(e.ctrlKey||e.altKey||e.metaKey)return
 const k=e.key.toLowerCase(),action=({' ':'play',l:'loop',r:'replay',w:'whole'})[k]
 if(k==='arrowleft'||k==='arrowright'){e.preventDefault();jump(position()+(k==='arrowleft'?-5:5),!!live,true);return}
 if(action){e.preventDefault();if(!e.repeat)$(action).click()}
 if(/^[123]$/.test(k)&&+k<=names.length)choose(+k-1)
})
window.addEventListener('resize',()=>{if(!selected)chart()})
choose(0);setup()
</script>
</body>
</html>"""


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    build(parser.parse_args().root)
