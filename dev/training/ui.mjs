// One gesture, one judgment. Only the centers of enclosed noteheads count.
import {indices, select, barAt} from './selection.mjs';

function svg(name, attrs={}) {
  const node=document.createElementNS('http://www.w3.org/2000/svg', name);
  for (const [k,v] of Object.entries(attrs)) node.setAttribute(k,v);
  return node;
}
const grade = mark=>({good:'✓',bad:'×'})[mark?.rating] ?? '•';
const count = n=>n===1?'1 note':n+' notes';

export function mount() {
  const scroll=document.getElementById('scroll'), staff=document.getElementById('staff');
  const layer=svg('svg',{id:'training-score','aria-hidden':'true',hidden:''});
  const rings=svg('g'), outline=svg('path',{id:'tr-loop'});
  layer.append(rings,outline);
  const panel=document.createElement('section');
  panel.id='training';
  panel.setAttribute('aria-label','Listening notes');
  panel.innerHTML=`
    <div class="tr-line">
      <h2>Listening notes</h2>
      <span id="tr-invitation">Press Play, then draw a loop around the notes you want to rate.</span>
      <button id="tr-undo" type="button" hidden disabled title="Deselect this loop and keep saved feedback">Undo lasso</button>
      <button id="tr-edit" type="button" hidden>Edit bass</button>
      <div id="training-tools"></div>
    </div>
    <div id="tr-review" hidden>
      <div class="tr-line">
        <select id="tr-round" aria-label="Round to review"></select>
        <select id="tr-target" aria-label="Selections in this take"></select>
        <select id="tr-scope" aria-label="What are you rating?" title="Describe the gesture. This never adds notes.">
          <option value="notes">Notes</option><option value="measure">Measure</option>
          <option value="transition">Transition</option><option value="ending">Ending</option>
        </select>
        <div id="tr-grades" role="group" aria-label="Rate the circled notes">
          <button type="button" data-grade="good">✓ Good</button>
          <button type="button" data-grade="bad">× Bad</button>
          <button type="button" data-grade="" title="Clear the rating and keep your note">Clear</button>
        </div>
        <label id="tr-comment">Note <input type="text" id="tr-note" maxlength="8192" placeholder="Beat 4, no trill…" autocomplete="off"></label>
      </div>
      <p><strong id="tr-summary" aria-live="polite"></strong> <span id="tr-hint"></span></p>
    </div>`;
  scroll.append(layer); scroll.after(panel);
  const el=id=>panel.querySelector('#tr-'+id);
  const history=el('target'), scope=el('scope'), note=el('note'), round=el('round');
  const buttons=[...panel.querySelectorAll('[data-grade]')];
  let view, selected, drafting, editing=false, frame, cached, lastRound, frozen;
  const open=()=>!el('review').hidden;
  const getMark=()=>view.marks[selected?.id];
  const targets=()=>view.targets.filter(t=>t.kind==='lasso' && view.marks[t.id]);
  const point=(x,y,matrix)=>new DOMPoint(x,y).matrixTransform(matrix);
  function heads() {
    if(cached) return cached;
    const matrix=layer.getScreenCTM()?.inverse();
    if(!matrix)return [];
    cached=[];
    for (const node of scroll.querySelectorAll('[data-part][data-note-index][data-round]')) {
      const index=Number(node.dataset.noteIndex), r=node.getBoundingClientRect();
      if (!view.run?.notes[index] || !r.width || !r.height) continue;
      const {x,y}=point(r.x+r.width/2,r.y+r.height/2,matrix);
      cached.push({index,x,y,rx:r.width*matrix.a/2+2,ry:r.height*matrix.d/2+2});
    }
    return cached;
  }

  // Only paint a saved ring when its original note is still on the page.
  function highlight() {
    if (!open()) return;
    const colors=new Map(), focus=new Set(drafting?.ids ?? selected?.noteIndices);
    for (const t of targets()) {
      const color=view.marks[t.id]?.rating || 'note';
      for(const i of t.noteIndices) colors.set(i,colors.has(i) && colors.get(i)!==color?'note':color);
    }
    const nodes=[];
    for (const h of drafting?.heads ?? heads()) {
      const chosen=focus.has(h.index), color=colors.get(h.index);
      if (!chosen && !color) continue;
      const active=chosen && !drafting ? getMark()?.rating : null;
      nodes.push(svg('ellipse',{cx:h.x,cy:h.y,rx:h.rx,ry:h.ry,'data-contact':h.index,
        'data-selected':chosen,'data-grade':chosen?active || 'selection':color}));
    }
    rings.replaceChildren(...nodes);
  }
  function refreshInk() {
    cached=null;
    if(frame || !open() || drafting) return;
    frame=requestAnimationFrame(()=>{frame=0;highlight();});
  }
  const observer=new MutationObserver(refreshInk);
  for (const node of [staff,document.getElementById('keys-struck')])
    observer.observe(node,{childList:true,subtree:true,attributes:true,attributeFilter:['data-note-index','data-round']});

  function lastBar(t) {
    return barAt(view.run,view.run.notes[t.noteIndices.at(-1)][1]) ?? t;
  }
  function describe(t) {
    const last=lastBar(t);
    const start='R'+t.round+' · m. '+t.measure;
    const to=last.round!==t.round?' → R'+last.round+' · m. '+last.measure:
      last.measure!==t.measure?'–'+last.measure:'';
    return start+to+' · '+count(t.noteIndices.length);
  }
  const shortcuts='Y good · N bad · Enter adds a note · Esc deselects';
  function hint(text) {
    el('summary').textContent=text || (selected?describe(selected):'Circle the notes to rate.');
    el('hint').textContent=selected?shortcuts:'Only enclosed noteheads count. Faded notes keep their original round.';
  }
  function panelState(text) {
    const mark=getMark(), changed=targets(), end=selected && lastBar(selected).round;
    const mixed=selected && end!==selected.round;
    const list=[new Option('Draw a loop','')];
    if(selected && !mark) list.push(new Option('New loop',selected.id));
    const narrow=matchMedia('(max-width:760px)').matches;
    for(const [i,t] of changed.entries()){
      const where=narrow?'':' · R'+t.round+' m. '+t.measure;
      list.push(new Option(grade(view.marks[t.id])+' Loop '+(i+1)+where,t.id));
    }
    history.replaceChildren(...list); history.value=selected?.id ?? '';
    history.disabled=list.length===1;
    const n=view.run?.rounds?.length ?? 0;
    if(n!==round.options.length)round.replaceChildren(...Array.from({length:n},(_,i)=>new Option('Round '+(i+1),i+1)));
    round.disabled=!!view.busy || n<2;
    round.value=String(lastRound ?? (view.busy && selected ? selected.round : view.round));
    scope.value=selected?.scope ?? 'notes';
    scope.disabled=!selected || mixed;
    scope.querySelector('[value=ending]').disabled=!view.run?.finished || end!==n;
    for(const b of buttons) {
      b.disabled=!selected || (!b.dataset.grade && !mark);
      if(b.dataset.grade)b.setAttribute('aria-pressed',String(mark?.rating===b.dataset.grade));
    }
    el('undo').disabled=!selected && !drafting;
    note.disabled=!selected;
    if(note.value!==(mark?.note ?? '')) note.value=mark?.note ?? '';
    note.setAttribute('aria-label',selected?'Note for '+describe(selected):'Note for the circled group');
    hint(text); highlight();
  }
  function choose(target,text) {
    selected=target;
    panelState(text);
  }
  function save(patch) {
    if (!open() || !selected || drafting) return;
    view.save(selected,{rating:null,note:'',...getMark(),...patch});
  }
  function revealSelection() {
    const head=rings.querySelector('[data-selected=true]');
    if(!head)return;
    const box=scroll.getBoundingClientRect(), r=head.getBoundingClientRect();
    if (r.top<box.top || r.bottom>box.bottom)scroll.scrollTop+=r.y-box.y-box.height/2;
  }
  function release() {
    if(!drafting)return;
    const id=drafting.pointer;
    drafting=null;
    if(layer.hasPointerCapture(id)) layer.releasePointerCapture(id);
    outline.removeAttribute('d');
    if(frozen) { frozen.remove(); frozen=null; }
    document.body.classList.remove('tr-drawing');
    cached=null;
  }
  function cancel() { release(); if(open())choose(null); }
  // Outside the bass editor, Undo never changes the piece or stops the player.
  // Cancel only the active selection. Saved marks still belong to this take.
  el('undo').onclick=cancel;
  function undoLasso(e) {
    if (!open()) return;
    e.preventDefault();
    e.stopImmediatePropagation();
    cancel();
  }
  document.getElementById('undo').addEventListener('click',undoLasso,true);
  const textEntry=e=>e.target.closest?.('textarea, [contenteditable], input:not([type=radio],[type=checkbox],[type=button])');
  document.addEventListener('beforeinput',e=>{
    if(e.inputType==='historyUndo' && !textEntry(e))undoLasso(e);
  },true);
  function position(e) {
    const {x,y}=point(e.clientX,e.clientY,layer.getScreenCTM().inverse());
    return [x,y];
  }
  function extend(e) {
    const d=drafting;
    if (!d || d.pointer!==e.pointerId)return;
    const xy=position(e), prev=d.path.at(-1);
    if(prev && Math.hypot(prev[0]-xy[0],prev[1]-xy[1])<.6)return;
    d.path.push(xy);
    outline.setAttribute('d','M'+d.path.join(' L')+'Z');
    d.ids=indices(d.path,d.heads);
    el('summary').textContent=count(d.ids.length)+' inside';
    highlight();
  }
  layer.addEventListener('pointerdown',e=>{
    if(!open() || e.button!==0 || drafting || !e.isPrimary)return;
    e.preventDefault();
    document.activeElement?.blur();
    scroll.scrollTo({top:scroll.scrollTop,behavior:'instant'});
    const snapshot=heads();
    layer.setPointerCapture(e.pointerId);
    el('undo').disabled=false;
    drafting={pointer:e.pointerId, heads:snapshot, path:[], ids:[], runId:view.runId};
    // Keep the ink fixed for this gesture while the audio and live score continue.
    const struck=document.getElementById('keys-struck');
    frozen=struck.cloneNode(true); frozen.removeAttribute('id');
    frozen.setAttribute('aria-hidden','true');
    frozen.querySelectorAll('[data-note-index]').forEach(n=>n.removeAttribute('data-note-index'));
    struck.after(frozen);
    document.body.classList.add('tr-drawing');
    extend(e);
  });
  // A second finger pans long scores without committing the interrupted loop.
  let scrollTouch;
  layer.addEventListener('touchstart',e=>{
    if(e.touches.length!==2)return;
    cancel();
    scrollTouch=scroll.scrollTop+e.touches[0].clientY;
  },{passive:true});
  layer.addEventListener('touchmove',e=>{
    if(e.touches.length===2 && scrollTouch!==undefined)scroll.scrollTop=scrollTouch-e.touches[0].clientY;
  },{passive:true});
  layer.addEventListener('touchend',()=>{scrollTouch=undefined;},{passive:true});
  layer.addEventListener('pointermove',e=>{if(drafting)extend(e);});
  layer.addEventListener('pointerup',e=>{
    if(drafting?.pointer!==e.pointerId)return;
    extend(e);
    const {ids,runId}=drafting;
    release();
    if(view.runId!==runId || !open())return;
    const target=select(view.run,ids);
    if(!target) { choose(null,'No notes selected. Draw around their centers.');return; }
    choose(target);
  });
  layer.addEventListener('pointercancel',cancel);
  layer.addEventListener('lostpointercapture',()=>{if(drafting)cancel();});
  window.addEventListener('blur',()=>{if(drafting)cancel();});
  el('edit').onclick=()=>{editing=!editing; release();render();};
  scope.onchange=()=>{
    scope.blur();
    if (!selected) return;
    selected={...selected,scope:scope.value};
    if(getMark())save({});else panelState();
  };
  round.onchange=()=>{
    round.blur();
    lastRound=Number(round.value);
    if(selected && (lastRound<selected.round || lastRound>lastBar(selected).round))selected=null;
    view.review(lastRound);panelState();
    if(selected)revealSelection();
  };
  history.onchange=()=>{
    history.blur();
    const picked=targets().find(t=>t.id===history.value);
    if(picked && !view.busy) { lastRound=picked.round;view.review(lastRound); }
    choose(picked);
    if(picked && !view.busy)revealSelection();
  };
  for (const b of buttons)b.onclick=()=>save({rating:b.dataset.grade || null});
  note.oninput=()=>save({note:note.value});
  note.onkeydown=e=>{if(!e.isComposing && ['Enter','Escape'].includes(e.key))note.blur();};
  document.addEventListener('keydown',e=>{
    if (!open() || e.isComposing || e.defaultPrevented) return;
    if ((e.metaKey || e.ctrlKey) && !e.shiftKey && !e.altKey && e.key.toLowerCase()==='z') {
      // Native text undo belongs to the field, even when its undo stack is empty.
      if (textEntry(e)) e.stopImmediatePropagation();
      else undoLasso(e);
      return;
    }
    if(e.ctrlKey || e.metaKey || e.altKey ||
       e.target.closest('input, select, textarea, [contenteditable]') || document.querySelector(':popover-open'))return;
    if(e.key==='Escape' && (selected || drafting)) {
      e.preventDefault();e.stopImmediatePropagation();cancel();return;
    }
    if(!selected || drafting || e.repeat)return;
    if(e.key==='Enter' && !e.target.closest('button')) {
      e.preventDefault();e.stopImmediatePropagation();note.focus({preventScroll:true});
    } else if(/^[yn]$/i.test(e.key)){
      e.preventDefault();e.stopImmediatePropagation();save({rating:e.key.toLowerCase()==='y'?'good':'bad'});
    }
  },true);
  function render() {
    const exists=!!view.run?.notes?.length, active=exists && !editing;
    document.body.classList.toggle('training-open',active);
    el('invitation').hidden=exists;
    el('edit').hidden=!exists; el('edit').textContent=editing?'Rate this take':'Edit bass';
    el('review').hidden=el('undo').hidden=!active;
    layer.toggleAttribute('hidden',!active || !view.image);
    if(!active)return;
    if(view.image)for(const k of ['viewBox','width','height']){
      const v=staff.getAttribute(k);
      if(layer.getAttribute(k)!==v){
        if(drafting)cancel();
        layer.setAttribute(k,v);cached=null;
      }
    }
    if (!drafting)panelState();
  }
  return {update(next) {
    const reset=next.runId!==view?.runId;
    const same=!reset && next.image===view?.image && next.targets===view?.targets &&
      next.busy===view?.busy && next.round===view?.round && next.ink===view?.ink;
    view=next;
    if(reset) {
      release(); selected=lastRound=cached=null;
      editing=false;
      rings.replaceChildren();note.blur();
    }
    if(next.busy)lastRound=null;
    if(!same)render();
  }};
}
