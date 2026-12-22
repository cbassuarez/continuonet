"""Render a browser anthology directly from the transcribed lines, without fitting."""
from hashlib import sha256
from pathlib import Path
import importlib.util
import json
import numpy as np
import passaggi

OUT = passaggi.OUT / 'anthology'
ROOT = Path(__file__).resolve().parents[2]
BANK = ROOT / 'local/pretrain/round-009/audio-player/instrument'
BOOKS = {
    'ganassi': ('Silvestro Ganassi', 'Fontegara', '1535'),
    'ortiz': ('Diego Ortiz', 'Trattado de glosas · Italian print', '1553'),
    'ortiz-spanish': ('Diego Ortiz', 'Trattado de glosas · Schneider edition', '1553 / 1913'),
    'dallacasa': ('Girolamo Dalla Casa', 'Il vero modo di diminuir', '1584'),
    'bovicelli': ('Giovanni Battista Bovicelli', 'Regole, passaggi di musica', '1594'),
    'rognoni': ('Francesco Rognoni', 'Selva de varii passaggi', '1620'),
}


def instrument():
    spec = importlib.util.spec_from_file_location('render', ROOT / 'player/instrument/render.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.BANK == json.loads((BANK/'samples.json').read_text())['items']
    module.HERE = BANK
    return module


def build():
    player = instrument()
    audio = OUT/'audio'
    audio.mkdir(exist_ok=True, parents=True)
    rows = passaggi.trained()['corpus']
    assert len(rows) == len({r['id'] for r in rows}) == 65
    table = []
    for row in rows:
        uid = row['id']
        keys, weights, arrival = row['reference'], row['weights'], row['arrival']
        assert len(keys) == len(weights) and all(x > 0 for x in weights)
        assert len(keys) == 1 + arrival + len(row['tail'])
        assert (passaggi.OUT/'books'/row['folder']/row['file']).is_file()
        # One time scale per line, independent of the pitch choices. Keep the entire tail.
        unit = max(.095/min(weights), min(.27/min(weights), 1.85/sum(weights[:arrival]), 5.3/sum(weights)))
        edges = [.09] + [.09 + unit*sum(weights[:i]) for i in range(1,len(weights)+1)]
        events = []
        for i,midi in enumerate(keys):
            gap = .045 if keys[i+1:i+2] == [midi] else .014 if i+1<len(keys) else 0
            events.append((midi,edges[i],edges[i+1]-edges[i]-gap,False))
        assert min(x[2] for x in events) >= .049
        mix = player.mix(events,['harpsichord','release'],60)[:player.frames(edges[-1]+.49)]
        mix[-1800:] *= np.linspace(1.,0.,1800)[:,None]
        path = audio/(uid+'.mp3')
        args, data = player.audio(mix*1.35)
        player.ff('-y',*args,'-b:a','144k',str(path),data=data)
        decoded = np.frombuffer(player.ff('-i',str(path),'-f','f32le','-')[0],'<f4').reshape(-1,2)
        peak = float(np.abs(decoded).max())
        assert abs(len(decoded) - len(mix)) < player.frames(.002) and .03 < peak < .98, (uid,len(mix),len(decoded),peak)
        assert all(np.max(np.abs(decoded[player.frames(t):player.frames(t+.085)]))>.008
                   for _,t,d,_ in events)
        table.append(dict(**row, author=BOOKS[row['folder']][0], title=BOOKS[row['folder']][1],
                          year=BOOKS[row['folder']][2], seconds=len(decoded)/player.SR, edges=edges,
                          peak=peak, sha256=sha256(path.read_bytes()).hexdigest()))
    (OUT/'lines.json').write_text(json.dumps(table,indent=1,ensure_ascii=False)+'\n')
    print(len(rows),'lines,',sum(len(x['weights']) for x in rows),'written notes,',
          round(sum(x['seconds'] for x in table),2),'seconds, peak',max(x['peak'] for x in table))


def page():
    rows = json.loads((OUT/'lines.json').read_text())
    source = passaggi.trained()['corpus']
    assert [{k:r[k] for k in s} for r,s in zip(rows,source,strict=True)] == source
    assert {r['purpose'] for r in rows} == {'division','cadence'}
    payload = json.dumps(rows, ensure_ascii=False, separators=(',',':')).replace('<','\\u003c')
    (OUT/'index.html').write_text(HTML.replace('@@LINES@@',payload))


HTML = r"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Passaggi · 65 lines for listening</title>
<style>
*{box-sizing:border-box}body{margin:0 auto;padding:26px 4%;max-width:1420px;background:#f7f5ee;color:#1a302e;font:15px/1.46 system-ui}
h1,h2{font:normal clamp(32px,4vw,58px)/1.08 Georgia;margin:0}h1{font-style:italic}h2{font-size:clamp(23px,3vw,36px);margin:7px 0}
header,.bar,.row,.meta{display:flex;gap:12px;align-items:center}header,.meta{justify-content:space-between}
header{border-bottom:2px solid;padding-bottom:15px;margin-bottom:21px}header span,p,.sub{color:#536360}p{margin:.7em 0}
main{display:grid;grid-template-columns:1.75fr 1fr;gap:3.5%;align-items:start}
section,aside{min-width:0}.tag,#total{font:600 12px/1.4 system-ui;letter-spacing:.1em;text-transform:uppercase}
a{color:#165950;text-underline-offset:4px}#pdf{flex:none}button,input,select{font:inherit;color:inherit;accent-color:#176358;min-width:0}
button,input:not([type=range]),select{border:1px solid #c7c9c0;border-radius:6px;padding:8px 10px;background:#fffcf5}
button,select,input[type=range]{cursor:pointer}button:hover,.row:hover{background:#e3ebe6}
button:disabled{opacity:.45;cursor:default}#play{background:#165950;color:white;border-color:#165950;min-width:93px}
.bar{flex-wrap:wrap;gap:6px}.bar label{margin-left:auto}.seek{display:flex;gap:10px;margin:14px 0 0;align-items:center;font:13px ui-monospace,monospace}
#position{flex:1}#chart{position:relative;margin:16px 0 10px;height:178px;background:repeating-linear-gradient(#e3e2d8 0 1px,transparent 1px 22px);overflow:hidden}
.tone{position:absolute;height:11px;border-radius:4px;background:#225e59;box-shadow:inset -1px 0 #f7f5ee}
.tone.done{background:#797d9e}.tone.goal,#playhead{background:#be4521}.tone.active{outline:2px solid #172f2d;outline-offset:2px}
#playhead{position:absolute;top:0;bottom:0;width:1px;pointer-events:none}
.guide{color:#983214;font-weight:600}.pitch{display:inline-block;padding:2px 4px;font:14px/1.5 ui-monospace,monospace;border-radius:4px}
.pitch.done{color:#58547e}.pitch.goal{color:#9a3411;box-shadow:inset 0 -2px #be4521;font-weight:bold}.pitch.active{color:white;background:#183f37}
#notes{margin:12px 0}.caption{font-size:14px}.fine{font-size:13px;margin-top:18px;padding-top:10px;border-top:1px solid #c7c9c0}
#filter{display:grid;grid-template-columns:1fr 84px;gap:7px;margin:10px 0}#query,#purpose{grid-column:1/-1}
#list{overflow-y:auto;max-height:calc(100vh - 335px);min-height:260px;scrollbar-gutter:stable}
.row{width:100%;text-align:left;border:0;border-radius:0;border-top:1px solid #d5d7cc;background:none;gap:10px;padding:11px}
.row span:nth-child(2){flex:1;min-width:0}.row small{display:block;color:#485b56;overflow-wrap:anywhere}
.row[aria-current=true]{background:#dfebe2;box-shadow:inset 3px 0 #165950}
.num{font:12px ui-monospace,monospace;color:#566863}.meta{flex-wrap:wrap}.sub{font-size:15px;margin-bottom:12px}
@media(max-width:790px){main{display:block}aside{margin-top:23px}header span{font-size:13px;text-align:right}#chart{height:134px}
#list{max-height:480px}.bar label{margin-left:0}body{padding:16px}button,select{font-size:14px}.bar{gap:5px}}
</style>
<header><h1>Passaggi</h1><span>65 lines · Five authors<br>1535–1620</span></header>
<main><section>
<div class="meta"><span class="tag" id="book"></span><a target="_blank" rel="noopener" id="pdf"></a></div>
<h2 id="author"></h2><div id="excerpt" class="sub"></div>
<audio id="sound" preload="metadata"></audio>
<div class="bar"><button id="play">▶ Play</button><button id="prev" aria-label="Previous line">←</button><button id="next" aria-label="Next line">→</button>
<label><input type="checkbox" id="loop"> Repeat</label>
<select id="speed" aria-label="Playback speed"><option value=".65">0.65×</option><option value=".8">0.8×</option><option selected value="1">1×</option></select></div>
<div class="seek"><span id="time"></span><input type="range" min="0" step=".01" value="0" id="position" aria-label="Playback position"><span id="end"></span></div>
<div id="chart" aria-hidden="true"></div>
<div class="caption"><span class="guide" id="goal"></span><span id="after"></span></div>
<div id="notes"></div>
<p class="caption">Each mark represents one note. Longer marks last longer. The rust-colored note marks the structural arrival, even when the line touches its pitch earlier. Violet notes continue beyond it.</p>
<p id="note"></p><p class="fine">The printed context guides the grouping. Cadence examples include excerpted endings. Passagework covers interval models or melodic pairs.</p>
<p class="caption">Single-line transcriptions on sampled eight-foot harpsichord, A = 415 Hz, quarter-comma meantone. The working pitches may be transposed or editorially inflected. Durations preserve the transcribed ratios, including editorial values. Playback tempo and key releases are illustrative. The PDF links show the source pages.</p>
</section>
<aside><div class="meta"><strong id="total"></strong><button id="reset">Clear filters</button></div>
<div id="filter"><select id="who" aria-label="Author"></select><input id="page" type="number" min="1" placeholder="PDF p." aria-label="PDF page">
<select id="purpose" aria-label="Printed context"><option value="">All examples</option><option value="cadence">Cadence examples</option><option value="division">Passagework</option></select>
<input id="query" type="search" placeholder="Search title, author, example or page" aria-label="Search title, author, example or page"></div>
<div id="list" aria-label="Recordings"></div></aside></main>
<script>
const rows=@@LINES@@, $=id=>document.getElementById(id), audio=$('sound'), list=$('list')
let current=rows.find(r=>r.id==='bovicelli-32-10'), visible=rows, bars=[],labels=[],frame, active=-1
const name=m=>['C','C♯','D','E♭','E','F','F♯','G','G♯','A','B♭','B'][m%12]+(Math.floor(m/12)-1)
const secs=t=>t.toFixed(2)+'s', put=(id,t)=>$(id).textContent=t
const el=(tag,cls,text)=>{let e=document.createElement(tag);e.className=cls;e.textContent=text;return e}
for(const a of ['All authors',...new Set(rows.map(r=>r.author))]) $('who').add(new Option(a,a==='All authors'?'':a))
function mark(scroll){
 let i=visible.indexOf(current)
 $('prev').disabled=i<1;$('next').disabled=i<0||i===visible.length-1
 Array.from(list.children).forEach((v,j)=>v.setAttribute('aria-current',String(i===j)))
 if(scroll&&i>=0){const e=list.children[i];list.scrollTop+=e.getBoundingClientRect().top-list.getBoundingClientRect().top}
}
function filter(scroll=false){
 let search=$('query').value.trim().toLowerCase(),author=$('who').value,page=$('page').value
 const purpose=$('purpose').value
 visible=rows.filter(r=>(!purpose||purpose===r.purpose)&&(!author||author===r.author)&&(!page||+page===r.page)&&[r.title,r.example,r.author,r.id,r.page,r.year].join(' ').toLowerCase().includes(search))
 put('total',visible.length+' of '+rows.length+' lines');list.replaceChildren()
 for(const r of visible){
  let b=el('button','row',''),label=el('span','',r.author)
  label.append(el('small','',r.example));b.append(el('span','num',String(rows.indexOf(r)+1).padStart(2,'0')),label,el('span','num','p.'+r.page))
  b.onclick=()=>choose(r,true,false);list.append(b)
 }
 if(!visible.length) list.append(el('p','','No matching lines. Try clearing the filters.'))
 if(visible.length&&!visible.includes(current))choose(visible[0],false,false)
 list.scrollTop=0;mark(scroll)
}
function paint(){
 cancelAnimationFrame(frame)
 const t=audio.currentTime, x=current.edges, i=x.findIndex(u=>u>t)-1
 $('position').value=t;put('time',secs(t))
 $('playhead').style.left=(100*t/current.seconds)+'%'
 if(i!==active){for(const group of [bars,labels]){group[active]?.classList.remove('active');group[i]?.classList.add('active')} active=i}
 if(!audio.paused)frame=requestAnimationFrame(paint)
}
function listen(){audio.play().catch(e=>{if(e.name!=='AbortError')put('time','Audio unavailable')})}
function choose(r,start,scroll=true){
 audio.pause();put('play','▶ Play');current=r;active=-1;bars=[];labels=[]
 audio.src='audio/'+r.id+'.mp3';audio.playbackRate=+$('speed').value
 $('position').max=r.seconds;put('end',secs(r.seconds))
 put('book',r.title+' · '+r.year);put('author',r.author);put('excerpt',(r.purpose==='division'?'Passagework':'Cadence example')+' · '+r.example);put('note',r.note)
 $('pdf').href='../books/'+r.folder+'/'+r.file+'#page='+r.page;put('pdf','PDF p. '+r.page+' ↗')
 let k=r.arrival, pitches=r.reference, low=Math.min(...pitches),high=Math.max(...pitches)
 put('goal','Arrival '+name(pitches[k])+' · note '+(k+1)+' of '+pitches.length+' · '+secs(r.edges[k]))
 put('after',r.tail.length?' · '+r.tail.length+' further notes':'')
 $('chart').replaceChildren();$('notes').replaceChildren()
 pitches.forEach((p,i)=>{
  let cls=i===k?' goal':i>k?' done':'',b=el('span','tone'+cls,''),z=el('span','pitch'+cls,name(p))
  let duration=r.edges[i+1]-r.edges[i]
  b.style.cssText='bottom:'+(12+71*(p-low)/Math.max(2,high-low))+'%;left:'+100*r.edges[i]/r.seconds+'%;width:'+100*duration/r.seconds+'%'
  b.title=z.title='Note '+(i+1)+' · '+name(p)+' · '+secs(duration)+' · weight '+r.weights[i]
  $('chart').append(b);$('notes').append(z,' ');bars.push(b);labels.push(z)
 })
 let playhead=el('span','','');playhead.id='playhead';$('chart').append(playhead)
 mark(scroll);paint();if(start)listen()
}
$('purpose').onchange=$('who').onchange=$('page').oninput=$('query').oninput=()=>filter()
$('reset').onclick=()=>{$('purpose').value=$('who').value=$('page').value=$('query').value='';filter(true)}
$('play').onclick=()=>audio.paused?listen():audio.pause()
$('prev').onclick=()=>choose(visible[visible.indexOf(current)-1],true)
$('next').onclick=()=>choose(visible[visible.indexOf(current)+1],true)
$('speed').onchange=()=>audio.playbackRate=+$('speed').value
$('loop').onchange=()=>audio.loop=$('loop').checked
$('position').oninput=()=>{audio.currentTime=+$('position').value;paint()}
audio.onplay=()=>{put('play','Ⅱ Pause');paint()}
audio.onpause=()=>{put('play','▶ Play');paint()}
audio.onended=()=>{audio.currentTime=0;paint()}
filter();choose(current,false,true)
</script></html>"""


if __name__ == '__main__':
    build()
    page()
