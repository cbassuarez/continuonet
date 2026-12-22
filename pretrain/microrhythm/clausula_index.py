"""Generate the offline listening guide beside the MR09 recordings."""
import argparse
from pathlib import Path

STAGES = ('5♯3', '54–5♯3', '64–54–5♯3', '5♯3–64–54–5♯3')
SIGNS = {'00': 'Neither', '10': 'Penultimate', '01': 'Arrival', '11': 'Both'}


def choices():
    rows = []
    for stage, figures in enumerate(STAGES, 2):
        cells = []
        for key, sign in SIGNS.items():
            checked = ' checked' if (stage, key) == (5, '10') else ''
            cells.append(
                f'<td><label><input type="radio" name="reading" value="{stage}-{key}"'
                f' aria-label="{stage} stages, {sign.lower()}"{checked}></label></td>'
            )
        rows.append(f'<tr><th scope="row">{stage}<span>{figures}</span></th>{"".join(cells)}</tr>')
    return '\n'.join(rows)


def build(root):
    path = root / 'index.html'
    path.write_text(PAGE.replace('__ROWS__', choices()), encoding='utf-8')
    print(path)


PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Through the cadence · Listening guide</title>
<style>
*{box-sizing:border-box}
:root{--paper:#faf8f0;--ink:#202822;--dim:#59635b;--sage:#225b50;--wash:#e1ece2;--line:#cecec1;--rust:#964123}
body{background:var(--paper);color:var(--ink);margin:0;font:15px/1.45 -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif}
main{max-width:970px;margin:auto;padding:clamp(16px,4vw,42px) clamp(15px,4vw,40px) 25px}
a{color:var(--sage);text-underline-offset:.22em}
header{border-top:2px solid;padding-top:12px}
h1,h2,p{margin:0}
h1,h2{font:normal 26px/1.12 Georgia,serif;letter-spacing:-.03em}
h1{font-size:clamp(34px,5vw,52px);margin:12px 0 15px}
.line,footer,.jump,.variant{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:6px}
.line,footer,.jump,#choice{color:var(--dim);font-size:13px}
.tag{font-size:11px;font-weight:600;letter-spacing:.15em;text-transform:uppercase;color:var(--sage)}
.two{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px 25px}
nav.two{gap:10px;grid-template-columns:1.1fr 1fr}
nav a{border:1px solid var(--sage);border-radius:5px;padding:15px 18px;text-decoration:none}
nav a:first-child{color:white;background:var(--sage)}
nav a:hover{background:var(--wash)}
nav a:first-child:hover{background:#163e38}
nav strong{display:flex;justify-content:space-between;gap:8px;font:normal 21px/1.15 Georgia,serif;margin-bottom:6px}
nav small{font-size:14px}
section,details,footer{border-top:1px solid var(--line);margin-top:20px;padding-top:16px}
section h2{margin-bottom:5px}
p{color:var(--dim)}
p+.two,h2+.two{margin-top:11px}
h3{font-size:15px;font-weight:550;margin:0}
audio{display:block;width:100%;min-width:0;height:42px;margin-top:5px}
audio::-webkit-media-controls-panel{background:#edede4}
.jump{justify-content:start;gap:7px;margin-top:6px}
button,summary,label,input{cursor:pointer}
button{background:transparent;border:1px solid #b6b9af;color:var(--sage);font:inherit;border-radius:5px;min-height:36px;padding:4px 10px}
button:hover,label:hover{background:var(--wash)}
:focus-visible{outline:3px solid #b96128;outline-offset:3px}
summary{color:var(--sage);font-weight:550;padding:5px 0}
details p{margin:8px 0 12px;font-size:14px}
table{border-spacing:0;width:100%;table-layout:fixed;font-size:14px}
th{font-weight:500}
thead th{font-size:13px;color:var(--dim);padding-bottom:8px}
th:first-child{text-align:left;width:32%}
tbody th span{font:16px Georgia,serif;margin-left:16px}
td,tbody th{padding:0;border-top:1px solid var(--line)}
td label{display:grid;place-items:center;height:43px}
td label:has(:checked){background:var(--wash)}
input{accent-color:var(--sage);width:19px;height:19px;margin:0}
.variant{border-top:1px solid var(--line);padding-top:12px}
#sample{width:55%;margin:0}
#choice{color:var(--rust)}
#notice{color:var(--rust);font-size:14px}
@media(max-width:680px){
 .two,nav.two{grid-template-columns:minmax(0,1fr)}
 nav a{padding:12px 13px}
 nav strong{font-size:20px;margin-bottom:3px}
 section,details,footer{margin-top:16px;padding-top:12px}
 h2{font-size:23px}
 th:first-child{width:31%}
 thead th:nth-child(3){width:23%}
 thead th{font-size:12px;overflow-wrap:anywhere}
 tbody th span{display:block;font-size:13px;line-height:1.1;margin-left:0;overflow-wrap:anywhere}
 #sample{width:100%}
 .jump button{min-height:40px}
}
</style>
</head>
<body>
<main>
<header>
 <div class="line"><span class="tag">Continuo · Listening guide</span><span>Harpsichord</span></div>
 <h1>Through the cadence</h1>
 <nav class="two" aria-label="Listening pages">
  <a href="listen.html"><strong>Compare the readings <span aria-hidden="true">→</span></strong><small>Start at the inner close in D minor. Switch between the new reading and Earlier B without losing your place.</small></a>
  <a href="anthology/index.html"><strong>Passaggi anthology <span aria-hidden="true">→</span></strong><small>Hear 42 cadences and 23 examples of passagework from five treatises.</small></a>
 </nav>
</header>
<section>
 <h2>A four-beat close in D minor</h2>
 <p>Listen for the seventh falling from G to F as C♯ rises to D. Both versions use keyboard alone.</p>
 <div class="two">
  <div><h3 id="lead">Ornamented</h3><audio controls preload="metadata" aria-labelledby="lead" src="compound/lead.mp3"></audio></div>
  <div><h3 id="support">Plain</h3><audio controls preload="metadata" aria-labelledby="support" src="compound/support.mp3"></audio></div>
 </div>
</section>
<section>
 <h2>Schulenberg exercises</h2>
 <div class="two">
  <div><h3 id="fourths">5.1c · Suspended fourths</h3>
   <audio controls preload="metadata" aria-labelledby="fourths" src="live/51c/full.mp3"></audio>
   <div class="jump">Play from <button data-time="2">0:02</button><button data-time="46">0:46</button></div>
  </div>
  <div><h3 id="sarabanda">3.12 · Sarabanda</h3>
   <audio controls preload="metadata" aria-labelledby="sarabanda" src="live/312/full.mp3"></audio>
   <div class="jump">Play from <button data-time="17">0:17</button></div>
  </div>
 </div>
</section>
<details>
 <summary>Try 16 endings · Harmony and ornament placement</summary>
 <p>Choose one cell, then press play. Rows count harmonic stages including the arrival. Figures show the approach. Columns place the ornament signs. The tempo stays the same.</p>
 <table aria-label="Harmonic stages and sign placement">
  <thead><tr><th scope="col">Stages</th><th scope="col">Neither</th><th scope="col">Penultimate</th><th scope="col">Arrival</th><th scope="col">Both</th></tr></thead>
  <tbody>__ROWS__</tbody>
 </table>
 <div class="variant">
  <span id="choice" aria-live="polite">5 stages · Penultimate</span>
  <audio id="sample" aria-labelledby="choice" controls preload="none" src="controls/5-10.mp3"></audio>
 </div>
</details>
<div role="status" id="notice"></div>
<footer><a href="README.md">Study notes and sources</a><span>Offline listening</span></footer>
</main>
<script>
const players=Array.from(document.querySelectorAll('audio'))
const sample=document.getElementById('sample'),notice=document.getElementById('notice')
for(const player of players){
 player.addEventListener('play',()=>{
  notice.textContent=''
  for(const other of players)if(other!==player&&!other.paused)other.pause()
 })
 player.addEventListener('error',()=>notice.textContent='Could not load '+player.getAttribute('src')+'. Keep this page with its audio folders.')
}
for(const button of document.querySelectorAll('[data-time]')){
 button.onclick=()=>{
  const target=button.closest('.jump').previousElementSibling
  target.currentTime=Number(button.dataset.time)
  target.play().catch(e=>{if(e.name!=='AbortError')notice.textContent='Press play on the recording to resume.'})
 }
}
document.querySelector('table').onchange=e=>{
 const radio=e.target
 sample.pause()
 document.getElementById('choice').textContent=radio.value[0]+' stages · '+document.querySelectorAll('thead th')[radio.closest('td').cellIndex].textContent
 sample.src='controls/'+radio.value+'.mp3'
}
document.querySelector('details').ontoggle=e=>{if(!e.target.open)sample.pause()}
</script>
</body>
</html>"""


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    build(parser.parse_args().root)
