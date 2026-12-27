const query = new URLSearchParams(location.search);
const home = 'C3*4 | F3*4 | G3*4 | C3*4';
export const examples = {
  major: ['Cm','C3*2 F2:6*2 | Ab2:763*2 G2:85n3*2',76,71102,'cadence'],
  minor: ['Cm','C3*2 F2:6*2 | Ab2:763*2 G2:853*2',76,71102,'cadence'],
  travel: ['Dm','D3*4 | Bb2*4 | A2:5#3*4 | D3*4 | F3*4 | G2*4 | A2:5#3*4 | D3*4',80,6,'thin'],
  roll: ['C',home,78,71104,'up'],
  turn: ['C',home,78,71105,'reference'],
  six: ['Am','A2*1.5 C3*1.5 | D3*1.5 F3:6*1.5 | E3:54-5#3*3 | A2*3',78,71102,'reference','6/8'],
};
export const travel = ['near','shift','thin','breath','cross','choose'];
const example = Object.hasOwn(examples, query.get('example')) ? query.get('example') : 'major';
export function passage(id, mode) {
  const [k,b,q,seed,arm,m='4/4'] = examples[id];
  const hash = new URLSearchParams({ k,m,n:1,q,b,s:71102,i:'harpsichord',r:'mixed',e:1,t:k==='C'?'auto':'micro',c:'key' });
  return '?' + new URLSearchParams({example:id,seed,study:mode || arm}) + '#' + hash;
}
if (!location.hash && (query.has('example') || location.pathname === '/debug/')) {
  const path = new URL(passage(example, query.get('study')), location.href);
  for (const [key,value] of query) path.searchParams.set(key,value);
  history.replaceState(history.state, '', path);
}
export const current = new URLSearchParams(location.search);
export const mode = current.get('study') || 'cadence';
export function trialRequest(style) {
  const genre = ['chaconne', 'passacaille', 'sicilienne'].includes(style) ? style : 'unspecified';
  return {mode, event: Number(current.get('join') || 5)-1, direction: current.get('direction') || 'auto', genre};
}

