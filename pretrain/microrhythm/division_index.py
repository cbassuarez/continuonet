"""Generate the local MR10 listening page. The playlist and MP3s stay untouched."""
import argparse
from html import escape
import json
from math import isfinite
from pathlib import Path
from urllib.parse import quote

DEFAULT=Path(__file__).resolve().parents[2]/'local/rhythm/micro-10'


def timecode(t):
    tenth=int(t*10+.5)
    return f'{tenth//600}:{tenth//10%60:02d}.{tenth%10}'


def build(root=DEFAULT):
    root=Path(root)
    playlist=json.loads((root/'playlist.json').read_text())
    def audio(name):
        if not name.endswith('.mp3') or Path(name).is_absolute() or '..' in Path(name).parts:
            raise ValueError(f'Expected a relative MP3 path, got {name!r}')
        if not (root/name).is_file():raise FileNotFoundError(root/name)
        return quote(name,safe='/')
    def second(t):
        if not isinstance(t,(int,float)) or not isfinite(t) or t<0:
            raise ValueError(f'Invalid time {t!r}')
        return t
    long=[]
    pairs=[]
    for i,row in enumerate(playlist['long'],1):
        title,desc=escape(row['title']),escape(row['description'])
        unit=escape(row.get('unit','Stage'))
        first=int(row.get('first',1))
        stages=[]
        landmarks=[]
        last=-1
        for index,item in enumerate(row.get('stages',[]),first):
            t=second(item['start'])
            if t<=last:raise ValueError(f'Unordered stages in {title}')
            last=t
            label=escape(str(item['label']).strip() or '—')
            name=label.split(' · ')[0]
            if name in ('Minor','Major','Tonic','Dominant'):
                landmarks.append((name,t))
            elif unit=='Stage' and len(row['stages'])>16 and index>first and (index-first)%8==0:
                landmarks.append((f'{unit} {index}',t))
            stages.append(f'<button data-start="{t}" class="stage"><span>{label}</span><small>{timecode(t)}</small></button>')
        links=''.join(f'<button data-start="{t}" title="{timecode(t)}">{name}</button>' for name,t in landmarks)
        jumps=f'<div class="jumps">Start at {links}</div>' if links else ''
        strip=(f'<div class="strip" role="group" aria-label="{title} · {unit}s">{"".join(stages)}</div>'
               if stages else '')
        long.append(f'''<article data-src="{audio(row['mp3'])}" data-unit="{unit}" data-first="{first}">
<div class="line"><h3><span>{i:02}</span>{title}</h3>
<button class="play" data-start="0" data-title="{title}" aria-label="Play {title}"><i></i><span>Play</span></button></div>
<p>{desc}</p>{jumps}{strip}
</article>''')
    for row in playlist['pairs']:
        title,desc=escape(row['title']),escape(row['description'])
        a,b=second(row['start']),second(row['end'])
        if a>=b:raise ValueError(f'Invalid listening window in {title}')
        controls=[]
        for version,key in [('Before','reference'),('Trained','mp3')]:
            controls.append(f'''<div class="variant" data-src="{audio(row[key])}" data-version="{version}">
<strong>{version}</strong>
<button data-start="{a}" data-end="{b}" aria-label="{title} · {version} · Passage"><i></i>Passage</button>
<button data-start="0" aria-label="{title} · {version} · Full take"><i></i>Full take</button></div>''')
        pairs.append(f'''<article class="pair">
<div><h3>{title}</h3><p>{desc}</p><small>Passage &nbsp; {timecode(a)}–{timecode(b)}</small></div>
<div>{"".join(controls)}</div></article>''')
    if not long:raise ValueError('Expected a long phrase')
    page=PAGE.replace('@LONG@','\n'.join(long)).replace('@PAIRS@','\n'.join(pairs))
    path=root/'index.html'
    path.write_text(page,encoding='utf-8')
    print(path,len(long),'phrases,',len(pairs),'comparisons')


PAGE=r'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Long cadences and diminutions · Listening guide</title>
<style>
*{box-sizing:border-box}
:root{--paper:#faf8f0;--ink:#202822;--dim:#59635b;--sage:#225b50;--wash:#e1ece2;--line:#cecec1;--rust:#964123}
body{background:var(--paper);color:var(--ink);margin:0;font:15px/1.45 -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif}
main{max-width:970px;margin:auto;padding:clamp(16px,4vw,42px) clamp(15px,4vw,40px) 25px}
h1,h2,h3,p{margin:0}
h1,h2{font:normal 26px/1.12 Georgia,serif;letter-spacing:-.03em}
h1{font-size:clamp(34px,5vw,52px);margin:12px 0 16px}
h3{font-size:16px;font-weight:600}
h3 span{color:var(--rust);font:normal 17px Georgia,serif;margin-right:12px}
a{color:var(--sage);text-underline-offset:.22em}
header,footer{border-top:2px solid;padding-top:12px}
.line,nav,footer{display:flex;align-items:center;justify-content:space-between;gap:8px}
nav,footer{flex-wrap:wrap;font-size:13px;gap:8px 16px}
.tag{font-size:11px;font-weight:600;letter-spacing:.15em;text-transform:uppercase;color:var(--sage)}
p,small{color:var(--dim)}
p{margin-top:4px}
#deck{position:sticky;top:0;background:var(--paper);z-index:2;padding:10px 0}
.console{background:var(--wash);padding:8px 14px;border-radius:6px;display:grid;gap:12px;grid-template-columns:1fr 1.35fr;align-items:center}
#current{font-weight:550;font-size:14px}
#where{display:block;color:var(--sage);font-size:13px}
#notice{color:var(--rust);font-size:14px}
audio{display:block;width:100%;min-width:0;height:42px}
audio::-webkit-media-controls-panel{background:var(--wash)}
section{margin-top:14px;scroll-margin-top:120px}
section+section,footer{margin-top:25px}
article{border-top:1px solid var(--line);padding:13px 0}
section>p{margin-bottom:14px}
button{cursor:pointer;border-radius:5px;font:inherit;font-size:14px;color:var(--sage);background:transparent;min-height:38px;border:1px solid #a5ada3;padding:5px 12px}
button:hover{background:var(--wash)}
:focus-visible{outline:3px solid #b96128;outline-offset:2px}
.play,.variant button[data-end]{white-space:nowrap;border-color:var(--sage)}
.play{background:var(--sage);color:white;min-width:90px}
.play:hover{background:#163e38}
.play.playing i{width:8px;height:10px;border:0;border-inline:3px solid}
i{display:inline-block;width:0;height:0;border-style:solid;border-color:transparent transparent transparent currentColor;border-width:5px 0 5px 8px;margin-right:8px}
.strip{display:flex;gap:4px;overflow-x:auto;overscroll-behavior-x:contain;scrollbar-width:thin;scrollbar-color:var(--sage) var(--paper);margin-top:11px;padding-bottom:3px}
.stage{flex:1 0 auto;min-width:64px;max-width:180px;font:17px/1.15 Georgia,serif;overflow-wrap:anywhere;padding:7px 8px;position:relative;border:0;background:#eeede3;color:var(--ink)}
.stage:focus-visible{outline-offset:-3px}
.stage small{display:block;font:12px/1.2 -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;margin-top:3px}
.stage:hover{background:#dce9de}
.stage[aria-current],.variant button[aria-current]{background:var(--sage);color:white}
.stage[aria-current] small{color:#eaf2ec}
.stage:after{content:"";position:absolute;bottom:0;left:0;width:var(--fill,0%);background:#b9643c;height:3px;border-radius:2px}
.jumps{display:flex;gap:4px;flex-wrap:wrap;align-items:center;color:var(--dim);font-size:13px;margin-top:8px}
.jumps button,#switch{font-size:13px;border:0;text-decoration:underline;text-underline-offset:.22em;padding:3px 7px;min-height:32px}
.jumps button:hover,#switch:hover{background:#d4e4d6}
#switch{padding:0;min-height:28px}
.pair{display:grid;grid-template-columns:1fr 330px;align-items:center;gap:16px}
.pair small{display:block;color:var(--rust);margin-top:5px;font-variant-numeric:tabular-nums}
.variant{display:grid;grid-template-columns:1fr 1.4fr 1.25fr;align-items:center;gap:6px;font-size:14px}
.variant+.variant{margin-top:6px}
.variant strong{font-weight:550}
.variant button{padding-inline:5px}
@media(max-width:680px){
 .console,.pair{grid-template-columns:minmax(0,1fr);gap:7px}
 .console{padding:8px 10px 4px;gap:0}
 #current,#where{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
 .stage{font-size:16px}
 .variant{grid-template-columns:65px 1fr 1fr}
 .variant button{min-height:42px}
 h2{font-size:24px}
 header .line{flex-wrap:wrap}
 .pair{gap:10px}
}
</style>
</head>
<body>
<main>
<header>
<div class="line"><span class="tag">Continuo · Listening guide</span>
<nav><a href="#cadences">Cadences</a><a href="#runs">Diminutions</a></nav></div>
<h1>Long cadences and diminutions</h1>
</header>
<div id="deck">
<div class="console">
<div><div id="current" aria-live="polite"></div><span id="where"></span><button id="switch" hidden></button></div>
<audio controls id="player" preload="metadata" aria-labelledby="current"></audio>
</div><div id="notice" role="status"></div>
</div>
<section id="cadences">
<h2>Long cadences</h2>
<p>Play the whole phrase or choose a harmony to start there.</p>
@LONG@
</section>
<section id="runs">
<h2>Diminutions</h2>
<p>Compare the spacing of the running notes. Each pair opens the same passage in both takes.</p>
@PAIRS@
</section>
<footer><a href="README.md">Training notes and sources</a><a href="../micro-09/index.html">Through the cadence · MR09</a></footer>
</main>
<script>
const player=document.querySelector('audio'),notice=document.querySelector('#notice')
const current=document.querySelector('#current'),where=document.querySelector('#where')
const swap=document.querySelector('#switch')
let active,stages=[],start=0,end=Infinity,frame,serial=0
function clock(s){
 const t=Math.round(s*10)
 return Math.floor(t/600)+':'+String(Math.floor(t/10)%60).padStart(2,'0')+'.'+t%10
}
function markPlayback(){
 for(const b of document.querySelectorAll('.play')){
  const on=!player.paused&&b.closest('article').contains(active)
  const label=on?'Pause':'Play'
  b.classList.toggle('playing',on)
  b.querySelector('span').textContent=label
  b.setAttribute('aria-label',label+' '+b.dataset.title)
 }
}
function reveal(button){
 const strip=button.parentElement,area=strip.getBoundingClientRect(),r=button.getBoundingClientRect()
 if(r.left<area.left||r.right>area.right)strip.scrollLeft+=r.left-area.left-(area.width-r.width)/2
}
function update(){
 const t=player.currentTime
 if(t>=end&&!player.paused){player.pause();if(t>end)player.currentTime=end}
 stages.forEach((b,i)=>{
  const a=Number(b.dataset.start),u=i+1<stages.length?Number(stages[i+1].dataset.start):player.duration
  const here=t>=a&&(!(u>0)||t<u||i===stages.length-1)
  if(here){
   if(!b.hasAttribute('aria-current'))reveal(b)
   b.setAttribute('aria-current','step')
   const {unit,first}=b.closest('article').dataset,label=b.firstChild.textContent
   const count=Number(first)+i
   const tag=unit==='Bar'&&/^\d+\b/.test(label)?unit+' '+label:
    unit+' '+count+(first==='1'?' / '+stages.length:'')+' · '+label
   if(where.textContent!==tag)where.textContent=tag
  }else b.removeAttribute('aria-current')
  b.style.setProperty('--fill',u>a?Math.min(100,Math.max(0,100*(t-a)/(u-a)))+'%':'0%')
 })
 if(stages.length&&t<Number(stages[0].dataset.start))where.textContent='Opening'
}
function animate(){update();if(!player.paused)frame=requestAnimationFrame(animate)}
function choose(button,autoplay=true,position=null){
 const id=++serial,box=button.closest('[data-src]'),article=box.closest('article')
 player.pause()
 notice.textContent=''
 document.querySelectorAll('[aria-current]').forEach(b=>b.removeAttribute('aria-current'))
 for(const b of stages)b.style.removeProperty('--fill')
 active=button
 stages=Array.from(article.querySelectorAll('.stage'))
 swap.hidden=!box.dataset.version
 if(!swap.hidden){
  const row=Array.from(article.querySelectorAll('.variant')).find(v=>v!==box)
  const other=row.querySelector(button.dataset.end?'[data-end]':'button:not([data-end])')
  swap.textContent='Switch to '+row.dataset.version
  swap.onclick=()=>choose(other,true,player.ended||player.currentTime>=end-.01?null:player.currentTime)
 }
 if(box.dataset.version)button.setAttribute('aria-current','true')
 const heading=article.querySelector('h3').cloneNode(true)
 heading.querySelector('span')?.remove()
 current.textContent=heading.textContent+(box.dataset.version?' · '+box.dataset.version:'')
 start=Number(button.dataset.start)
 end=button.dataset.end?Number(button.dataset.end):Infinity
 const seek=position===null||position<start||position>=end?start:position
 where.textContent=Number.isFinite(end)?'Passage · '+clock(start)+'–'+clock(end):box.dataset.version?'Full take':'Whole phrase'
 if(player.getAttribute('src')!==box.dataset.src)player.src=box.dataset.src
 player.onloadedmetadata=()=>{if(id===serial){player.currentTime=seek;update()}}
 player.currentTime=seek
 update()
 if(autoplay)player.play().catch(e=>{if(id===serial&&e.name!=='AbortError')notice.textContent='Press play in the audio controls to start.'})
}
player.addEventListener('play',()=>{
 if(Number.isFinite(end)&&(player.currentTime>=end-.01||player.currentTime<start))player.currentTime=start
 markPlayback();cancelAnimationFrame(frame);animate()
})
player.addEventListener('pause',()=>{markPlayback();if(player.paused)cancelAnimationFrame(frame);update()})
player.addEventListener('timeupdate',update)
player.addEventListener('seeked',update)
window.addEventListener('resize',()=>{
 const b=document.querySelector('.stage[aria-current]')
 if(b)reveal(b)
})
player.addEventListener('error',()=>notice.textContent='Could not load this recording. Keep the audio folders beside this page.')
for(const button of document.querySelectorAll('[data-start]'))button.onclick=()=>{
 if(button.classList.contains('playing')&&!player.paused)player.pause()
 else choose(button)
}
choose(document.querySelector('.play'),false)
</script>
</body>
</html>
'''

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',nargs='?',type=Path,default=DEFAULT)
    build(cli.parse_args().root)
