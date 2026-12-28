// A selection is an explicit set of contacts in a single issued schedule.
// Geometry is temporary. A release or elapsed time never enrolls another key.
export function contains(path, x, y) {
  let inside = false;
  for (let j=path.length-1, i=0; i<path.length; j=i++) {
    const [a,b]=path[i], [c,d]=path[j];
    if ((b>y)!==(d>y) && x < a+(c-a)*(y-b)/(d-b)) inside=!inside;
  }
  return inside;
}

export function indices(path, heads) {
  return [...new Set(heads.filter(h=>contains(path,h.x,h.y)).map(h=>h.index))].sort((a,b)=>a-b);
}

export function barAt(run, onset) {
  const isBar = t=>t.kind==='measure';
  return run.targets.findLast(t=>isBar(t) && t.start<=onset+1e-7) ?? run.targets.find(isBar);
}

export function select(run, ids) {
  if (!ids.length) return;
  const match=run.targets.find(t=>t.kind==='lasso' && ids.length===t.noteIndices.length &&
    ids.every((n,i)=>n===t.noteIndices[i]));
  if (match) return match;
  let start=Infinity, end=-Infinity, final=-Infinity;
  for (const i of ids) {
    const [,a,b]=run.notes[i];
    start=Math.min(start,a); end=Math.max(end,b); final=Math.max(final,a);
  }
  const bar=barAt(run,start), last=barAt(run,final);
  if (!bar || !last || last.round-bar.round>1) return;
  return {id:'lasso-'+crypto.randomUUID(), label:'Lasso', kind:'lasso',
    scope:bar.round!==last.round || bar.measure!==last.measure ? 'transition' : 'notes',
    noteIndices:ids, round:bar.round, measure:bar.measure, start, end};
}
