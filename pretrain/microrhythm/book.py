"""Make the portable listening book. Input MP3s are embedded byte for byte.

Run with the directory containing book.json. Python standard library only.
ffmpeg, when available, supplies a waveform for each complete performance.
"""
import argparse
from array import array
import base64
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


def envelope(path):
    if not shutil.which('ffmpeg'):
        return []
    audio = subprocess.check_output([
        'ffmpeg', '-nostdin', '-v', 'error', '-i', str(path),
        '-map', '0:a:0', '-ar', '8000', '-ac', '1', '-f', 's16le', '-'])
    samples = array('h', audio)
    if sys.byteorder != 'little':
        samples.byteswap()
    size = max(1, (len(samples)+1199)//1200)
    peaks = [max(map(abs, samples[i:i+size])) for i in range(0, len(samples), size)]
    high = max([1, *peaks])
    return [round(100 * (p/high)**.6) for p in peaks]


def build(root):
    root = root.resolve()
    book = json.loads((root/'book.json').read_text(encoding='utf-8'))
    media = {}
    public = {}
    for key, fields in [
        ('readings', 'id title subtitle description duration cues'),
        ('examples', 'id source school label page family note duration events url')
    ]:
        public[key] = []
        for r in book[key]:
            path = (root/r['mp3']).resolve()
            if not path.is_relative_to(root) or path.suffix.lower()!='.mp3' or not path.is_file():
                raise ValueError(f'Invalid MP3 for {r["id"]}')
            row = {k:r[k] for k in fields.split()}
            if not float(row['duration'])>0:
                raise ValueError(f'Invalid duration for {r["id"]}')
            row['audio'] = media.setdefault(path, len(media))
            if key=='readings':
                row['peaks'] = envelope(path)
                row['cues'] = [{k:c.get(k,'') for k in ('label','start','end','detail')} for c in row['cues']]
            public[key].append(row)
    if not public['readings'] or not public['examples']:
        raise ValueError('The book needs at least one reading and example')
    payload=json.dumps(public, separators=(',', ':'), ensure_ascii=False, allow_nan=False).replace('<',r'\u003c')
    with TemporaryDirectory(dir=root) as stage:
        out = Path(stage)/'book.html'
        with out.open('wb') as f:
            f.write(HTML.encode())
            for path,i in media.items():
                f.write(f'<script id="audio{i}" type="application/octet-stream">'.encode())
                f.write(base64.b64encode(path.read_bytes()))
                f.write(b'</script>\n')
            f.write(JS.replace('__PAYLOAD__',payload).encode())
        out.replace(root/'book.html')
    print(f'Built {root / "book.html"} with {len(media)} embedded recordings')


HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; media-src blob:; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>Ornaments at the keyboard · Continuo</title>
<style>
:root{--bg:#faf8f0;--ink:#222720;--soft:#62655d;--sage:#225a50;--mint:#e0ebe3;--ochre:#9b4124;--rule:#d2d2c5;--mono:ui-monospace,'SFMono-Regular',Consolas,monospace}
*{box-sizing:border-box}body{margin:0;color:var(--ink);background:var(--bg);font:15px/1.48 -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif}
main{max-width:1110px;margin:auto;padding:clamp(16px,4vw,42px) clamp(16px,5vw,54px)}
h1,h2,h3,p{margin:0}
h1,h2,h3{font:normal 45px/1.12 Georgia,serif;letter-spacing:-.035em}
h1{font-size:clamp(36px,5vw,54px);margin:19px 0 5px}
h2{font-size:clamp(29px,4vw,36px)}
h3{font-size:clamp(22px,3vw,29px)}
.row,.group,.bar,.rate,.stamp{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.row{justify-content:space-between}
header,#index{border-top:2px solid var(--ink);padding-top:12px}
a{color:var(--sage);text-underline-offset:.22em}
header a,small,.small,label{font-size:13px}
small,.small,label{color:var(--soft)}
.kicker{font-size:11px;letter-spacing:.135em;text-transform:uppercase;font-weight:600}
button,input,select{font:inherit;color:inherit;background:transparent;border:1px solid #b5b7a9;border-radius:5px;padding:8px 12px;min-height:39px;max-width:100%;min-width:0}
button,select{cursor:pointer}
button:hover,select:hover{background:#eeecdf}
button:disabled{opacity:.48;cursor:default}
:focus-visible{outline:3px solid #c57e39;outline-offset:3px}
[hidden]{display:none!important}
nav{display:flex;gap:7px;flex-wrap:wrap;margin:20px 0 15px}
nav button{font-size:14px;text-align:left}
nav button[aria-current=true]{color:#fff;background:var(--ink);border-color:var(--ink)}
#description{max-width:76ch;margin:6px 0 16px}
#subtitle{font:normal 22px/1.28 Georgia,serif}
.deck{padding:13px 0 6px;border-top:1px solid var(--rule)}
.bar{justify-content:space-between}
.play{color:#fff;background:var(--sage);border-color:var(--sage);display:flex;align-items:center;justify-content:center;gap:9px;min-width:113px;min-height:45px;font-weight:600}
.play:hover{background:#16413a}
.symbol{font:14px var(--mono)}
.rate{gap:0}
.rate button{font-size:13px;padding:6px 10px;min-height:35px;border-radius:0}
.rate button:first-child{border-radius:5px 0 0 5px}
.rate button:last-child{border-radius:0 5px 5px 0;border-left:0}
.rate button[aria-pressed=true]{background:var(--mint);color:var(--sage);font-weight:600;box-shadow:inset 0 0 0 1px #73988c}
.stamp{font:13px var(--mono);gap:5px}
.stamp span+span{color:var(--soft)}
.graph{position:relative;margin-top:10px;--pad:0px;--end:0px}
.graph svg{width:100%;display:block;overflow:visible}
.graph text{font:11px var(--mono);fill:var(--soft)}
.scrub{position:absolute;inset:0 var(--end) 18px var(--pad);height:calc(100% - 18px);width:calc(100% - var(--pad) - var(--end));appearance:none;-webkit-appearance:none;cursor:pointer;border:0;padding:0;margin:0;background:transparent}
.scrub::-webkit-slider-runnable-track{height:100%;background:transparent}
.scrub::-webkit-slider-thumb{height:100%;width:2px;background:var(--ochre);border:none;appearance:none;-webkit-appearance:none}
.scrub::-moz-range-thumb{height:100%;width:2px;background:var(--ochre);border:none}
.scrub::-moz-range-track{background:transparent}
#detail{border-left:2px solid var(--ochre);padding-left:11px;margin:9px 0;font-size:14px}
#cueArea{margin-top:12px}
#cues{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(235px,100%),1fr));gap:7px;margin:9px 0}
#cues button{font-size:14px;text-align:left;display:flex;align-items:baseline;gap:10px}
#cues button[aria-current=true]{background:var(--mint);border-color:var(--sage)}
#cues span{font:12px var(--mono);color:var(--sage)}
#index{margin-top:29px;padding-top:19px}
#index .row p{max-width:53ch}
.filters{display:grid;grid-template-columns:minmax(160px,1.1fr) 1fr .84fr auto;gap:13px;margin:18px 0 9px;align-items:end}
.filters select,.filters input[type=search]{display:block;width:100%;font-size:14px;margin-top:4px;padding-inline:9px}
.filters label{min-width:0}
#glosaField{display:flex;align-items:center;gap:7px;min-height:40px}
#glosas{width:17px;height:17px;margin:0;min-height:auto;accent-color:var(--sage)}
#clear{padding:3px;min-height:24px;font-size:13px;border:none;text-decoration:underline;text-underline-offset:.2em;color:var(--sage)}
.library{display:grid;grid-template-columns:minmax(235px,31%) minmax(0,1fr);gap:clamp(17px,3vw,34px);border-top:1px solid var(--rule);margin-top:9px}
#list{max-height:480px;overflow-y:auto;overscroll-behavior:contain;scrollbar-width:thin}
#list button{display:block;text-align:left;border:none;border-bottom:1px solid var(--rule);border-radius:0;width:100%;padding:10px 9px 10px 29px;position:relative;overflow-wrap:anywhere;font-size:14px}
#list button:before{content:'▶';position:absolute;left:9px;top:14px;color:var(--sage);font-size:11px}
#list button[aria-current=true]{background:var(--mint);box-shadow:inset 3px 0 var(--sage)}
#list button:focus-visible{outline-offset:-3px}
#list small{display:block;margin-top:2px}
#card{min-width:0;padding:16px 0 11px;scroll-margin-top:8px}
#card h3{margin:6px 0 5px;overflow-wrap:anywhere}
#place{font-size:13px;font-family:var(--mono);color:var(--soft)}
#credit{font-size:14px}
#note{margin:10px 0 14px;font-size:14px;max-width:70ch;overflow-wrap:anywhere}
#egGraph{--pad:43px;--end:12px}
#egGraph svg text{font-size:11.5px}
.pager{display:flex;gap:6px}
.pager button{min-height:35px;padding:4px 12px;font-size:19px}
footer{border-top:1px solid var(--rule);margin-top:19px;padding-top:16px}
#notice{color:var(--ochre);font-size:14px}
@media(max-width:730px){
 .library{display:flex;flex-direction:column;gap:5px}
 #card{order:-1}
 #list{max-height:255px;border-block:1px solid var(--rule)}
 .filters{grid-template-columns:1fr 1fr;gap:9px}
 nav button{padding:7px 10px}
 #summary{max-width:52ch}
 .bar{gap:7px}
 .play{min-width:88px;padding:9px;gap:6px}
 .stamp{font-size:12px}
 .rate button{padding:6px 8px}
 .rate,.play{flex-shrink:0}
 #subtitle{font-size:20px}
 #cues{grid-template-columns:1fr;gap:5px}
}
@media(max-width:370px){.stamp{font-size:11px;gap:2px}.rate button{padding-inline:6px}.play{min-width:77px;font-size:14px}}
</style>
</head>
<body><main>
<header class="row"><span class="kicker">Continuo &nbsp; / &nbsp; Listening book</span><a href="#index">Browse ornaments ↓</a></header>
<h1>Ornaments at the keyboard</h1>
<p class="small" id="summary"></p>
<section aria-label="Whole performances">
<nav id="works" aria-label="Choose a performance"></nav>
<h2 id="subtitle"></h2>
<p id="description"></p>
<div class="deck" id="full"></div>
<div id="cueArea">
 <div class="row"><strong>Play from a cue</strong><small>The performance continues after the cue.</small></div>
 <div id="cues"></div>
 <p id="detail"></p>
</div>
</section>
<div id="notice" role="status"></div>
<section id="index">
 <div class="row"><h2>Ornament index</h2><p class="small" id="counts"></p></div>
 <div class="filters">
  <label>Find an ornament<input type="search" id="query" placeholder="Name, author or ID"></label>
  <label>Source<select id="source"><option value="">All sources</option></select></label>
  <label>Family<select id="family"><option value="">All families</option></select></label>
  <label id="glosaField"><input id="glosas" type="checkbox"><span id="glosaLabel">Include glosas</span></label>
 </div>
 <div class="row"><p class="small" role="status" id="matches"></p><button id="clear">Reset filters</button></div>
 <div class="library">
  <div id="list" role="group" aria-label="Play an example"></div>
  <article id="card">
   <div class="row"><span class="kicker" id="tags"></span>
    <div class="pager"><button id="prev" aria-label="Previous example" title="Previous example">←</button><button id="next" aria-label="Next example" title="Next example">→</button></div>
   </div>
   <h3 id="name"></h3>
   <div class="row"><span id="credit"></span><span id="place"></span></div>
   <p id="note"></p>
   <div class="deck" id="eg"></div>
   <p class="small">Each dark edge is an attack. The bar lasts until the key lifts. Drag across the notes to seek. The pitch names follow the meantone keyboard.</p>
  </article>
 </div>
</section>
<footer class="small">Harpsichord · A = 415 Hz · Quarter-comma meantone. The player and audio work offline. The slower setting preserves pitch where supported. Each source link opens the scan or edition online.
<details style="margin-top:9px"><summary style="cursor:pointer">About the studies and credits</summary>
<p>The cards show 290 transcribed cells and 15 additional illustrations, transposed and timed for comparison. Some authors give the same figure. The index contains 281 distinct performances. The continuous readings use a smaller selection. On the first track the ornament positions were composed. The other four are automatic performances.</p>
<p>Exercise 3.8 comes from David Schulenberg’s <a href="https://schulenbergmusic.org/figured-bass-practice/">Figured Bass Practice</a>. The keyboard parts are new. Harpsichord samples from Versilian Studios’ <a href="https://versilian-studios.com/vcsl/">Community Sample Library</a>. Timing adaptations and generated examples under <a href="https://creativecommons.org/licenses/by-nc-sa/4.0/">CC BY-NC-SA 4.0</a> incorporate <a href="https://hdl.handle.net/11234/1-5963">ACoRD</a> by Adam Štefunko, Suhit Chiruthapudi, Carlos Eduardo Cancino-Chacón and Jan Hajič jr. and DCMLab’s Couperin <a href="https://doi.org/10.5281/zenodo.14984598">keyboard studies</a> and <a href="https://doi.org/10.5281/zenodo.15027239">concerts</a> by Johannes Hentschel, Yannis Rammos, Markus Neuwirth and Martin Rohrmeier. The source editions retain their own terms.</p>
</details></footer>
<noscript>Open this page with JavaScript enabled to listen.</noscript>
</main>
"""
JS=r"""<script>
'use strict'
const data=__PAYLOAD__
const $=id=>document.getElementById(id)
const clean=s=>String(s??'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase()
const clock=s=>Math.floor(s/60)+':'+String(Math.floor(s)%60).padStart(2,'0')
const cueClock=s=>clock(Math.round(s*10)/10)+'.'+Math.round(s*10)%10
const label=k=>['C','C♯','D','E♭','E','F','F♯','G','G♯','A','B♭','B'][k%12]+(Math.floor(k/12)-1)
const button=(txt,fn)=>{const b=document.createElement('button');b.textContent=txt;b.onclick=fn;return b}
const decks=[]
let focusCue=null, view=[], chosen, speed=1
function rate(v){
 speed=v
 for(const d of decks){
  d.audio.preservesPitch=true
  d.audio.webkitPreservesPitch=true
  d.audio.defaultPlaybackRate=v;d.audio.playbackRate=v
  for(const b of $(d.id).querySelectorAll('.rate button'))b.setAttribute('aria-pressed',Number(b.value)===v)
 }
}
function panel(id,title,graphic){
 const el=$(id)
 el.innerHTML=`<div class="bar"><button type="button" class="play" aria-label="Play ${title}"><span class="symbol" aria-hidden="true">▶</span><span>Play</span></button>
 <div class="stamp"><span></span><span></span></div>
 <div class="rate" role="group" aria-label="Playback speed"><button value="1">1×</button><button value=".7">0.7×</button></div></div>
 <div class="graph" id="${id}Graph"><div class="picture"></div><input class="scrub" type="range" min="0" max="1" step=".001" value="0" aria-label="Seek ${title}"></div>`
 const audio=new Audio(), seek=el.querySelector('.scrub'), play=el.querySelector('.play')
 const picture=el.querySelector('.picture'), stamp=el.querySelector('.stamp')
 const show=t=>id==='full'?clock(t):t.toFixed(2)+'s'
 let row=null, url, frame, dragging=false, resume=false
 audio.preload='metadata'
 const d={audio,id}
 decks.push(d)
 function controls(){
  const action=audio.paused?'Play':'Pause'
  play.children[0].textContent=audio.paused?'▶':'Ⅱ'
  play.children[1].textContent=action
  play.setAttribute('aria-label',action+' '+title)
 }
 function tick(){
  cancelAnimationFrame(frame)
  if(!dragging){
   seek.value=audio.currentTime
   stamp.firstElementChild.textContent=show(audio.currentTime)
   seek.setAttribute('aria-valuetext',show(audio.currentTime))
  }
  if(!audio.paused)frame=requestAnimationFrame(tick)
 }
 d.draw=()=>{
  if(!row||!picture.clientWidth)return
  picture.innerHTML=graphic(row,picture.clientWidth)
 }
 d.load=r=>{
  audio.pause();cancelAnimationFrame(frame);dragging=false
  if(url)URL.revokeObjectURL(url)
  row=r
  const raw=atob($('audio'+row.audio).textContent)
  const bytes=new Uint8Array(raw.length)
  for(let i=0;i<raw.length;i++)bytes[i]=raw.charCodeAt(i)
  url=URL.createObjectURL(new Blob([bytes],{type:'audio/mpeg'}))
  audio.src=url
  seek.max=Number(row.duration)
  stamp.lastElementChild.textContent='/ '+show(Number(row.duration))
  controls();rate(speed);tick();d.draw()
 }
 d.start=(t=null)=>{
  $('notice').textContent=''
  for(const other of decks)if(other!==d)other.audio.pause()
  if(t!==null||audio.ended)audio.currentTime=t??0
  audio.play().catch(e=>{if(e.name!=='AbortError')$('notice').textContent='Could not play this clip. Try opening the saved page in a browser.'})
 }
 play.onclick=()=>audio.paused?d.start():audio.pause()
 audio.onplay=audio.onpause=audio.onended=()=>{controls();tick()}
 audio.onseeked=tick
 seek.oninput=()=>{
  if(!dragging){resume=!audio.paused;dragging=true;audio.pause()}
  const t=Number(seek.value)
  stamp.firstElementChild.textContent=show(t);seek.setAttribute('aria-valuetext',show(t))
  audio.currentTime=t
 }
 seek.onchange=()=>{dragging=false;if(resume&&Number(seek.value)<Number(seek.max))d.start();else tick();resume=false}
 for(const b of el.querySelectorAll('.rate button'))b.onclick=()=>rate(Number(b.value))
 return d
}
function svg(w,h,contents){
 return `<svg viewBox="0 0 ${w} ${h}" aria-hidden="true" xmlns="http://www.w3.org/2000/svg">${contents}</svg>`
}
function rect(x,y,w,h,c){
 return `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${c}"/>`
}
function text(x,y,v,anchor='end'){
 return `<text x="${x}" y="${y}" text-anchor="${anchor}">${v}</text>`
}
function overview(r,w){
 const x=t=>w*t/r.duration, h=96, center=39, count=Math.floor(w/3)
 let s=''
 if(focusCue)s+=rect(x(focusCue.start),0,x(focusCue.end-focusCue.start),h-18,'#d6e6db')
 const step=[1,2,5,10,15,20,30,60,120,300,600].find(t=>x(t)>58)||1200
 for(let t=0;t<r.duration;t+=step){
  s+=rect(x(t),0,1,h-18,'#d5dbd0')
  if(x(t)+38<w)s+=text(x(t)+4,h-3,clock(t),'start')
 }
 s+=rect(0,center,w,1,'#b5c2ba')
 if(r.peaks.length)for(let i=0;i<count;i++){
  const v=Math.max(...r.peaks.slice(Math.floor(i*r.peaks.length/count),Math.ceil((i+1)*r.peaks.length/count)))*.32
  const t=r.duration*(i+.5)/count
  s+=rect(x(t)-1,center-v,2,Math.max(1,2*v),focusCue&&t>=focusCue.start&&t<=focusCue.end?'#16483f':'#536e63')
 }
 for(const q of r.cues)s+=rect(x(q.start),0,2,7,'#9b4124')
 return svg(w,h,s)
}
function roll(r,w){
 const notes=r.events.filter(e=>Array.isArray(e)&&e.length>=3&&e.every(Number.isFinite))
 if(!notes.length)return svg(w,55,text(10,30,'No isolated key events','start'))
 const pitches=[...new Set(notes.map(e=>e[0]))].sort((a,b)=>b-a)
 const row=Math.max(17,Math.min(39,222/pitches.length)), bottom=row*pitches.length+6
 const x=t=>43+(w-55)*Math.min(1,Math.max(0,t/r.duration))
 const y=p=>6+row*(pitches.indexOf(p)+.5)
 let s=''
 const step=[.05,.1,.2,.25,.5,1,2,5,10,20,30].find(v=>x(v)-43>54)||60
 for(let t=0;t<r.duration;t+=step){
  s+=rect(x(t),4,1,bottom-2,'#dddcd0')
  if(x(t)<w-28)s+=text(x(t),bottom+17,Number(t.toFixed(2))+'s','middle')
 }
 for(const p of pitches){
  s+=text(34,y(p)+4,label(p))+rect(43,y(p),w-55,1,'#d7d7c9')
 }
 const h=Math.min(row*.64,19)
 for(const [p,on,off] of notes){
  const width=Math.max(.75,x(off)-x(on))
  s+=`<g><title>${label(p)} · ${on.toFixed(3)}–${off.toFixed(3)} s</title>`+
    rect(x(on),y(p)-h/2,width,h,'#679786')+
    rect(x(on),y(p)-h/2,Math.min(3,width),h,'#173d34')+'</g>'
 }
 return svg(w,bottom+23,s)
}
const full=panel('full','performance',overview), eg=panel('eg','example',roll)
function reading(r){
 eg.audio.pause()
 for(const [i,b] of [...$('works').children].entries())b.setAttribute('aria-current',r===data.readings[i])
 $('subtitle').textContent=r.subtitle||r.title
 $('description').textContent=r.description
 $('cueArea').hidden=!r.cues.length
 $('cues').replaceChildren();focusCue=null
 $('detail').hidden=true
 for(const cue of r.cues){
  const b=button(cue.label,()=>{
   focusCue=cue
   for(const el of $('cues').children)el.setAttribute('aria-current',b===el)
   $('detail').textContent=cue.detail
   $('detail').hidden=!cue.detail
   full.draw();full.start(Number(cue.start))
  })
  const t=document.createElement('span');t.textContent=cueClock(cue.start);b.prepend(t)
  $('cues').append(b)
 }
 full.load(r)
}
function select(r,play=false){
 const changed=chosen!==r
 chosen=r
 $('card').hidden=!r
 if(!r){eg.audio.pause();return}
 $('name').textContent=r.label
 $('tags').textContent=[r.school,r.family].filter(Boolean).join(' · ')
 $('note').textContent=r.note
 $('place').textContent=r.id
 const credit=$('credit')
 credit.replaceChildren()
 const s=[r.source,r.page?'PDF p. '+r.page:''].filter(Boolean).join(' · ')
 if(/^https?:\/\//i.test(r.url)){
  const a=document.createElement('a')
  a.href=r.url+(r.page&&!r.url.includes('#')?'#page='+encodeURIComponent(r.page):'')
  a.target='_blank';a.rel='noopener noreferrer';a.textContent=s+' ↗';credit.append(a)
 }else credit.textContent=s
 const i=view.indexOf(r)
 $('prev').disabled=i<=0;$('next').disabled=i>=view.length-1
 const list=$('list')
 for(const [j,b] of [...list.children].entries())b.setAttribute('aria-current',j===i)
 const item=list.children[i]
 if(item){
  const top=item.getBoundingClientRect().top-list.getBoundingClientRect().top
  if(top<0)list.scrollTop+=top
  else if(top+item.offsetHeight>list.clientHeight)list.scrollTop+=top+item.offsetHeight-list.clientHeight
 }
 if(changed)eg.load(r)
 if(play)eg.start(0)
}
const glosa=r=>clean(r.family)==='division'&&['iberian','spanish'].includes(clean(r.school))
const total=data.examples.length, hidden=data.examples.filter(glosa).length
const authors=new Set(data.examples.map(r=>r.source))
$('summary').textContent='Hear the complete performances, then explore the figures one at a time. All audio is generated.'
$('counts').textContent=total+' illustrations from '+authors.size+' sources. Select a name to listen.'
$('glosaField').hidden=!hidden
$('glosaLabel').textContent='Include '+hidden+' glosas'
for(const key of ['source','family']){
 const set=new Set(data.examples.map(r=>r[key]))
 for(const v of set)if(v)$(key).add(new Option(v,v))
}
function filter(){
 const q=clean($('query').value.trim()), source=$('source').value, family=$('family').value
 const all=data.examples.filter(r=>(!source||r.source===source)&&(!family||r.family===family)&&
   (!q||clean([r.label,r.id,r.source,r.school,r.family].join(' ')).includes(q)))
 view=all.filter(r=>$('glosas').checked||!glosa(r))
 const extra=all.length-view.length
 $('matches').textContent=(view.length?view.length+' of '+total+' shown':'No matches')+
   (extra?' · '+extra+' glosas hidden':'')
 const list=$('list');list.replaceChildren()
 for(const r of view){
  const b=button(r.label,()=>{
   select(r,true)
   if($('card').getBoundingClientRect().top<0)$('card').scrollIntoView()
  })
  const ref=document.createElement('small')
  ref.textContent=r.source+' · '+r.id
  b.append(ref);list.append(b)
 }
 select(view.includes(chosen)?chosen:view[0])
}
$('prev').onclick=()=>select(view[view.indexOf(chosen)-1],true)
$('next').onclick=()=>select(view[view.indexOf(chosen)+1],true)
for(const id of ['source','family','query','glosas'])$(id).oninput=filter
$('clear').onclick=()=>{
 for(const id of ['source','family','query'])$(id).value=''
 $('glosas').checked=false;filter()
}
for(const r of data.readings)$('works').append(button(r.title,()=>reading(r)))
window.addEventListener('resize',()=>{full.draw();eg.draw()})
reading(data.readings[0]);filter()
</script>
</body>
</html>
"""

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    build(parser.parse_args().directory)
