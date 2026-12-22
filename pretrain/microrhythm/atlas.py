"""Generate the offline comparison page from ornament_scan.py's local tables."""
import json
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'local/micro-data'
PAGE = ROOT / 'local/rhythm/micro-01/atlas.html'


def compact():
    audit = json.loads((DATA/'scan-audit.json').read_bytes())
    sources = (DATA/'scan-sources.json').read_bytes()
    observations = (DATA/'scan.jsonl').read_bytes()
    assert sha256(observations).hexdigest() == audit['sha256']
    assert sha256(sources).hexdigest() == audit['sources_sha256']
    tracks = {}
    for key, s in json.loads(sources).items():
        license = s['license']
        terms = ('publicdomain/zero/1.0' if license == 'CC0 1.0'
                 else 'licenses/' + license[3:].lower().replace(' ', '/'))
        url = s.get('url') or s['download']
        assert url.startswith(('https://', 'http://'))
        tracks[key] = dict(player=s['player'], work=s['work'], group=s['group'],
                           composer=s.get('composer', ''), album=s.get('album', ''),
                           license=license, terms=f'https://creativecommons.org/{terms}/',
                           url=url, split=s['split'])
    index = {k:i for i,k in enumerate(tracks)}
    rows, defaults = [], {}
    for line in observations.splitlines():
        r = json.loads(line)
        if r['track']=='stith-fcouperin-ordre1' and r['onset'] in (1068.8325,1091.7025):
            defaults[r['onset']] = len(rows)
        rows.append([index[r['track']], r['onset'], r['keys'],
                     [round(g*1000) for g in r['gaps']], r['kind'], r['tier'], r['pivot']])
    assert len(defaults)==2 and len(rows)==audit['all']['gestures']
    return json.dumps(dict(tracks=tracks, rows=rows, defaults=[defaults[t] for t in sorted(defaults)]),
                      ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')


HTML = r"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ornament timing · Continuo</title>
<style>
:root{color-scheme:light;--paper:#faf8f1;--ink:#25261f;--dim:#64655c;--rule:#d6d5c9;--a:#15615b;--b:#aa4628;--mono:ui-monospace,'SFMono-Regular',Consolas,monospace}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font:14px/1.42 -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif}
main{max-width:1120px;margin:auto;padding:26px 40px 60px}
h1,h2,h3,p{margin:0}
h1,h2,h3{font:normal 46px/1.1 Georgia,serif;letter-spacing:-.035em}
h2{font-size:29px}h3{font-size:22px}
a{color:inherit;text-decoration-color:#98988e;text-underline-offset:.2em}
a:hover{color:var(--a)}
label,.eyebrow,small,.note,.meta{color:var(--dim);font-size:13px}
.eyebrow{font-size:11px;letter-spacing:.13em;text-transform:uppercase;font-weight:600}
.flex{display:flex;align-items:center;flex-wrap:wrap;gap:7px}
.spread{justify-content:space-between}
header{padding:12px 0 18px;border-top:2px solid var(--ink)}
header h1{padding:12px 0 5px}
.toolbar{padding:11px 0;border-block:1px solid var(--rule)}
button,select,input{border:1px solid #b4b3a8;border-radius:5px;background:transparent;color:var(--ink);font:inherit;padding:7px 11px;max-width:100%;min-width:0;min-height:35px}
button,select{cursor:pointer}
button{white-space:nowrap;font-weight:500}
button:hover,select:hover{background:#efede4}
button:disabled{opacity:.42;cursor:default}
:focus-visible{outline:3px solid #d99744;outline-offset:2px}
.a{--tone:var(--a)}.b{--tone:var(--b)}
.badge{color:var(--tone);font-weight:700;font-family:var(--mono);letter-spacing:.02em}
button.a,button.b{color:var(--tone);border-color:var(--tone)}
button.playing,button.chosen{background:var(--tone,var(--ink));color:var(--paper)}
#listen{font-size:13px}
.switcher{display:flex;gap:0}
.switcher button{border-radius:0;font-size:13px}
.switcher button:first-child{border-radius:5px 0 0 5px}
.switcher button:last-child{border-radius:0 5px 5px 0;border-left:none}
.switcher button[aria-pressed=true]{background:var(--ink);color:var(--paper);border-color:var(--ink)}
.piece{padding:15px 0 3px}
.tag{background:var(--tone);padding:3px 8px;border-radius:3px;color:white;font-weight:600;font-family:var(--mono)}
.byline{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.meta{margin:5px 0 7px;overflow-wrap:anywhere}
.number,.stamp,.value{font:13px var(--mono);font-variant-numeric:tabular-nums}
.stamp{color:var(--tone);font-weight:600}
svg{display:block;overflow:visible;width:100%}
svg text{fill:var(--dim);font-family:var(--mono);font-size:11px}
svg .guide{stroke:#e2e1d7;stroke-width:1}
svg .cursor{stroke:var(--ink);stroke-width:1.5;opacity:0;pointer-events:none}
#intervals{margin:13px 0 0;padding:12px 0 5px;border-top:1px solid var(--rule)}
#values{margin-top:4px;overflow-x:auto;max-width:100%}
table{border-collapse:collapse;width:100%;text-align:right}
th,td{font:13px var(--mono);padding:4px 5px;white-space:nowrap}
th{color:var(--dim);font-size:11px;font-weight:400;border-bottom:1px solid var(--rule)}
th:first-child,td:first-child{text-align:left;width:50px}
td{color:var(--tone);font-weight:600}
td.pivot{background:color-mix(in srgb,var(--tone) 10%,transparent);box-shadow:inset 0 -2px var(--tone)}
#caption{padding:8px 0 18px}
#library{margin-top:8px;border-top:2px solid var(--ink);padding-top:18px}
.filters{display:grid;grid-template-columns:1.6fr 1.15fr 1.05fr .95fr .7fr;gap:12px;margin:16px 0}
.filters label{min-width:0}
.filters select,.filters input{display:block;width:100%;margin-top:4px;font-size:14px}
#results{margin:8px 0;border-top:1px solid var(--rule)}
.result{display:grid;grid-template-columns:minmax(0,1fr) 132px 100px 92px;align-items:center;gap:14px;border-bottom:1px solid var(--rule);padding:12px 0}
.result p{overflow-wrap:anywhere}
.result small{display:block;padding-top:3px}
.result svg{height:36px}
#count{font-feature-settings:"tnum"}
footer{margin-top:27px;border-top:1px solid var(--rule);padding-top:15px;max-width:92ch}
footer p{padding-top:7px}
@media(max-width:760px){
 main{padding:16px 17px 36px}h1{font-size:36px}h3{font-size:19px}
 .filters{grid-template-columns:1fr 1fr;gap:9px}.filters label:first-child{grid-column:span 2}
 .result{grid-template-columns:1fr auto;gap:7px 12px}.result>div:nth-child(3){grid-row:2;grid-column:1}
 .result svg{width:89px}.result .flex{justify-self:end}
 .toolbar{gap:10px}#listen{gap:5px}
 .eyebrow{font-size:10px}
 .piece .number{font-size:12px}
 th,td{padding:4px 3px;font-size:12px}
 .byline{gap:7px}
}
@media(max-width:400px){button,select{padding-inline:8px}.tag{padding:3px 6px}}
</style>
<main>
<header id="top">
 <div class="flex spread"><span class="eyebrow">Continuo &nbsp; / &nbsp; Study 01</span><a href="#library">Browse recordings ↓</a></div>
 <h1>Ornament timing</h1>
 <p class="note" id="summary"></p>
</header>
<div class="toolbar flex spread">
 <div class="flex" id="listen">
  <button class="a" id="hearA" aria-label="Play A">▶ A</button>
  <button class="b" id="hearB" aria-label="Play B">▶ B</button>
  <button id="both">▶ A then B</button>
  <select id="speed" aria-label="Playback speed"><option value="1">1×</option><option value=".5">½×</option></select>
  <small id="audioNote">Synthesized pitches</small>
 </div>
 <div class="switcher" aria-label="Horizontal scale">
  <button id="ms" aria-pressed="true">Elapsed time</button>
  <button id="pct" aria-pressed="false">Equal spans</button>
 </div>
</div>
<section aria-label="Attack positions">
 <div class="piece a" id="pieceA"></div><div id="plotA"></div>
 <div class="piece b" id="pieceB"></div><div id="plotB"></div>
</section>
<section id="intervals">
 <div class="flex spread"><h3>Time to the next attack (ms)</h3><small>Each point sits halfway between attacks</small></div>
 <div id="curve"></div>
 <div id="values"></div>
 <p class="note" id="caption"></p>
</section>
<section id="library">
 <div class="flex spread"><h2>Browse recordings</h2><button id="restore">Restore Stith pair</button></div>
 <div class="filters">
  <label>Player, work or track<input id="search" type="search" placeholder="e.g. Rameau"></label>
  <label>Collection<select id="collection"><option value="">All collections</option></select></label>
  <label>Contour<select id="kind"><option value="">All contours</option></select></label>
  <label>Evidence<select id="tier"><option value="">All candidates</option><option value="core" selected>Core</option><option value="exploratory">Exploratory</option></select></label>
  <label>Min. attacks<input id="minimum" type="number" min="3" max="21" value="3"></label>
 </div>
 <div class="flex spread"><p class="note" id="count" aria-live="polite"></p><button id="clear">Clear filters</button></div>
 <div id="results"></div>
 <div class="flex spread"><div class="flex"><button id="prev">← Previous</button><button id="next">Next →</button></div><a href="#top">Compare ↑</a></div>
</section>
<footer class="note">
 <h3>Reading the measurements</h3>
 <p>Each dot on the pitch strips marks a detected attack. Time starts at the first attack. The lower curves place each gap at the midpoint of its two attacks. The numbers beneath them follow attack order. An outlined note and a shaded gap mark the first arrival on a different neighbor.</p>
 <p>A return moves away and back. An alternation continues between two keys. A turn visits both neighbors in five attacks. A switch changes the pair within a longer chain. These shapes can also come from written figures or overlapping voices. A contour alone cannot identify a historical ornament.</p>
 <p>Measurements use estimated sounding pitches relative to A440 and a 5 ms grid. The core set excludes three-note returns, doubled changes of neighbor, weaker four-note patterns and repeated pitch-and-gap signatures. Magnatune scans omit the final 35 seconds for announcements. Playback uses short synthesized tones and the measured spacing. No original recording or key-release data is embedded.</p>
</footer>
</main>
<script>
'use strict'
const data=__ATLAS__, $=id=>document.getElementById(id)
const groups={v14:'French keyboards',imslp:'IMSLP & Sala del Cembalo',commons:'Archive & Commons',magna:'Magnatune'}
const kinds={alternation:'Alternation',turn:'Turn',switch:'Switch',return:'Return'}
const clean=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase()
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))
const fmt=n=>n.toLocaleString('en-US')
const tracks=Object.entries(data.tracks).map(([key,t])=>({...t,key,search:clean([key,t.player,t.work,t.composer,t.album].join(' '))}))
const rows=data.rows.map(([i,start,keys,gaps,kind,tier,pivot],id)=>{
 const on=[0]
 for(const gap of gaps)on.push(on.at(-1)+gap)
 return {id,track:tracks[i],start,keys,gaps,kind,tier,pivot,on,span:on.at(-1)}
})
const colors=['#15615b','#aa4628'],letters=['A','B']
let pair=data.defaults.map(i=>rows[i]), norm=false, page=0, matches=[], ctx, playing, nodes=[], frame
const size=12
const stamp=t=>Math.floor(t/60)+':'+(t%60).toFixed(4).padStart(7,'0')
const pitch=k=>['C','C♯','D','D♯','E','F','F♯','G','G♯','A','A♯','B'][k%12]+(Math.floor(k/12)-1)
function source(r,i){
 const t=r.track, title=[t.composer,t.work].filter(Boolean).join(' · ')
 const link=(url,txt)=>'<a target="_blank" rel="noopener noreferrer" href="'+esc(url)+'">'+esc(txt)+'</a>'
 $('piece'+letters[i]).innerHTML=`<div class="flex spread">
 <div class="byline"><span class="tag">${letters[i]}</span><h3>${esc(t.player)}</h3><span class="stamp">${stamp(r.start)}</span></div>
 <span class="number">${kinds[r.kind]} · ${r.keys.length} attacks · ${fmt(r.span)} ms</span></div>
 <p class="meta">${link(t.url,title)} · ${link(t.terms,t.license)} · ${r.tier} · ${esc(t.key)}</p>`
}
function draw(){
 const w=$('plotA').clientWidth, left=43, right=w-17, span=norm?100:Math.max(...pair.map(r=>r.span))
 const x=(r,t)=>left+(right-left)*t/(norm?r.span:span)
 const svg=(h,label,s)=>`<svg role="img" aria-label="${esc(label)}" viewBox="0 0 ${w} ${h}">${s}</svg>`
 const line=(x1,y1,x2,y2,attr='class="guide"')=>`<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" ${attr}/>`
 const text=(x,y,label,anchor='end')=>`<text x="${x}" y="${y}" text-anchor="${anchor}">${label}</text>`
 const dot=(x,y,color,rad=4)=>`<circle cx="${x}" cy="${y}" r="${rad}" fill="${color}"/>`
 const cursor=(id,h)=>line(0,0,0,h,`class="cursor" id="cursor${id}"`)
 const divisions=w<540?4:8, step=norm?100/divisions:Math.ceil(span/divisions/25)*25
 let axis='',grid=''
 for(let j=0;j<=divisions;j++){
  let v=j*step
  if(v>span)break
  let px=left+(right-left)*v/span
  grid+=line(px,0,px,62)
  axis+=line(px,13,px,126)+text(px,143,v+(norm?'%':''),'middle')
 }
 pair.forEach((r,i)=>{
  source(r,i)
  const notes=[...new Set(r.keys)].sort((a,b)=>b-a), y=p=>9+44*notes.indexOf(p)/(notes.length-1)
  let s=grid
  for(const n of notes)s+=text(left-9,y(n)+4,pitch(n))+line(left,y(n),right,y(n))
  r.keys.forEach((p,j)=>{
   const px=x(r,r.on[j]), py=y(p), c=colors[i]
   s+=`<g><title>${pitch(p)} · ${r.on[j]} ms</title>`+line(px,py-7,px,py+7,`stroke="${c}" stroke-width="1.6"`)+dot(px,py,c)
   if(j===r.pivot)s+=`<circle cx="${px}" cy="${py}" r="8" fill="none" stroke="${c}" stroke-width="1.5"/>`
   s+='</g>'
  })
  $('plot'+letters[i]).innerHTML=svg(62,letters[i]+' · '+r.keys.map(pitch).join(' '),s+cursor(i,62))
 })
 const max=Math.ceil(Math.max(...pair.flatMap(r=>r.gaps))/50)*50
 let s=axis+text(left-9,143,norm?'':'ms')
 for(let j=0;j<=2;j++){
  let py=126-54*j
  s+=line(left,py,right,py)+text(left-9,py+4,j*max/2)
 }
 pair.forEach((r,i)=>{
  const pts=r.gaps.map((g,j)=>[x(r,r.on[j]+g/2),126-108*g/max])
  const dash=i?'stroke-dasharray="5 4"':''
  s+=`<polyline points="${pts.map(p=>p.join(',')).join(' ')}" stroke="${colors[i]}" stroke-width="2" ${dash} fill="none"/>`
  pts.forEach(([px,py],j)=>{
   s+=`<g><title>${letters[i]} · ${r.gaps[j]} ms</title>`+(i?
    `<rect x="${px-3}" y="${py-3}" width="6" height="6" stroke="${colors[i]}" stroke-width="1.8" fill="#faf8f1"/>`:dot(px,py,colors[i],3.7))+'</g>'
  })
 })
 $('curve').innerHTML=svg(152,'Gap duration in milliseconds versus elapsed time',s+cursor(2,126))
 const idx=Array.from({length:Math.max(...pair.map(r=>r.gaps.length))},(_,i)=>i)
 $('values').innerHTML='<table aria-label="Successive gaps in milliseconds"><tr><th>Gap</th>'+idx.map(j=>'<th>'+(j+1)+'</th>').join('')+'</tr>'+
  pair.map((r,i)=>`<tr class="${i?'b':'a'}"><td>${letters[i]} ms</td>`+idx.map(j=>`<td class="${j+1===r.pivot?'pivot':''}">${r.gaps[j]??'–'}</td>`).join('')+'</tr>').join('')+'</table>'
 $('caption').textContent=(norm?'Each row fills its own span. Gap heights and playback keep the measured milliseconds.':'Both rows use the same time scale.')+
  (pair.some(r=>r.pivot!==null)?' The ring marks the new neighbor. Shading marks the gap leading to it.':'')+' A uses circles on the curve and B uses squares.'
}
function filter(){
 const q=clean($('search').value.trim()), min=Number($('minimum').value), k=$('kind').value, g=$('collection').value, t=$('tier').value
 matches=rows.filter(r=>r.keys.length>=min && (!k||r.kind===k) && (!g||r.track.group===g) && (!t||r.tier===t) && (!q||r.track.search.includes(q)))
 matches.sort((a,b)=>b.keys.length-a.keys.length||a.id-b.id)
 page=0
 list()
}
function list(){
 const base=page*size
 $('count').textContent=matches.length?`${fmt(base+1)}–${fmt(Math.min(base+size,matches.length))} of ${fmt(matches.length)} candidates · Select A or B to replace it above.`:'No matches. Try fewer filters.'
 $('prev').disabled=!page
 $('next').disabled=base+size>=matches.length
 $('results').innerHTML=matches.slice(base,base+size).map(r=>{
  const t=r.track, low=Math.min(...r.keys)
  const glyph=r.keys.map((p,j)=>`<circle cx="${4+120*r.on[j]/r.span}" cy="${30-23*(p-low)/(Math.max(...r.keys)-low)}" r="2.3" fill="#45473f"/>`).join('')
  return `<div class="result">
   <div><p><b>${esc(t.player)}</b> &nbsp; <span class="number">${stamp(r.start)}</span></p><small>${esc(t.work)} · ${r.tier}</small></div>
   <svg viewBox="0 0 128 36" aria-hidden="true">${glyph}</svg>
   <div>${kinds[r.kind]}<small>${r.keys.length} attacks</small></div>
   <div class="flex">${letters.map((s,i)=>`<button class="${s.toLowerCase()}${pair[i]===r?' chosen':''}" data-id="${r.id}" data-side="${i}" aria-label="Set ${s} to ${esc(t.player)} ${stamp(r.start)}">${s}</button>`).join('')}</div>
   </div>`
 }).join('')
}
function stop(){
 cancelAnimationFrame(frame)
 nodes.forEach(n=>n.stop())
 nodes=[]
 if(playing){playing.classList.remove('playing');playing.textContent=playing.dataset.label;playing=null}
 document.querySelectorAll('.cursor').forEach(c=>c.style.opacity=0)
}
async function hear(button,sides){
 const same=playing===button
 stop()
 if(same)return
 try{
  ctx??=new AudioContext()
  await ctx.resume()
  playing=button
  button.dataset.label=button.textContent
  button.textContent='■ Stop'
  button.classList.add('playing')
  const speed=Number($('speed').value)
  let start=ctx.currentTime+.07
  const schedule=sides.map(i=>{
   const r=pair[i], from=start
   r.keys.forEach((p,j)=>{
    const at=from+r.on[j]/(1000*speed), osc=ctx.createOscillator(), gain=ctx.createGain()
    osc.frequency.value=440*2**((p-69)/12)
    osc.type='triangle'
    gain.gain.setValueAtTime(0,at)
    gain.gain.linearRampToValueAtTime(.17,at+.002)
    gain.gain.exponentialRampToValueAtTime(.0001,at+.135)
    osc.connect(gain).connect(ctx.destination)
    osc.start(at);osc.stop(at+.14);nodes.push(osc)
   })
   const end=from+r.span/(1000*speed)
   start=end+.55
   return {i,from,end}
  })
  function cursor(){
   const now=ctx.currentTime
   if(now>schedule.at(-1).end+.16)return stop()
   const active=schedule.find(s=>now>=s.from&&now<=s.end+.1)
   for(let k=0;k<3;k++){
    const el=$('cursor'+k)
    if(!active||k!==2&&k!==active.i){el.style.opacity=0;continue}
    const t=Math.min(now,active.end)-active.from
    const total=norm?pair[active.i].span:Math.max(...pair.map(r=>r.span))
    const x=43+($('plotA').clientWidth-60)*t*1000*speed/total
    el.setAttribute('x1',x);el.setAttribute('x2',x);el.style.opacity=.65
   }
   frame=requestAnimationFrame(cursor)
  }
  cursor()
 }catch(e){stop();$('audioNote').textContent='Audio unavailable in this browser'}
}
function compare(){stop();draw();list();$('top').scrollIntoView()}
for(const [id,labels] of [['collection',groups],['kind',kinds]]){
 for(const [key,label] of Object.entries(labels))$(id).add(new Option(label,key))
}
for(const id of ['collection','kind','tier','search','minimum'])$(id).oninput=filter
$('clear').onclick=()=>{
 for(const id of ['collection','kind','tier','search'])$(id).value=''
 $('minimum').value=3;filter()
}
$('restore').onclick=()=>{pair=data.defaults.map(i=>rows[i]);compare()}
$('results').onclick=e=>{
 const b=e.target.closest('button')
 if(b){pair[Number(b.dataset.side)]=rows[Number(b.dataset.id)];compare()}
}
for(const [id,delta] of [['prev',-1],['next',1]])$(id).onclick=()=>{page+=delta;list();$('library').scrollIntoView()}
for(const [id,sides] of [['hearA',[0]],['hearB',[1]],['both',[0,1]]])$(id).onclick=()=>hear($(id),sides)
$('speed').onchange=stop
for(const id of ['ms','pct'])$(id).onclick=()=>{
 norm=id==='pct'
 $('ms').setAttribute('aria-pressed',!norm);$('pct').setAttribute('aria-pressed',norm);draw()
}
$('summary').textContent=fmt(rows.length)+' candidates across '+new Set(rows.map(r=>r.track)).size+' of '+tracks.length+' tracks by '+new Set(tracks.map(t=>t.player)).size+' harpsichordists. Each mark shows a detected attack.'
window.addEventListener('resize',draw)
filter();draw()
</script>
</html>
"""

if __name__ == '__main__':
    PAGE.parent.mkdir(parents=True, exist_ok=True)
    PAGE.write_text(HTML.replace('__ATLAS__', compact()))
    print(PAGE, PAGE.stat().st_size)
