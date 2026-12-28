// R115 can now hear paired short bars. Move the approach into the strain it
// introduces. At a repeat the two partial bars meet on one continuous pulse.
// Changes to editorial second strains are explicit, including the tonic length.
function pickupDance(name, replacements) {
  const preset = PRESETS.Dances.find(p => p.name === name);
  const {sections, order} = preset.form;
  for (const label of Object.keys(sections)) {
    const [head, before, after] = replacements[label];
    if (!sections[label].endsWith(before)) throw Error('Check the close of ' + name + ' ' + label);
    sections[label] = head + ' | ' + sections[label].slice(0, -before.length) + after;
  }
  preset.form.pickup = true;
  preset.b = order.map(k => sections[k]).join(' ');
}

pickupDance('Bourrée', {
  A: ['C4*1', 'G2*3 C4*1', 'G2*3'],
  B: ['D3*1', 'C3*4', 'C3*3'],
});
pickupDance('Passepied', {
  A: ['D4*0.5', 'D3*1 D4*0.5', 'D3*1'],
  B: ['E3*0.5', 'D3*1.5', 'D3*1'],
});
pickupDance('Gavotta', {
  A: ['A3*1 E3:#*1', 'E2:#*2 A3*1 E3:#*1', 'E2:#*2'],
  B: ['D3*1 E3:#*1', 'A2*4', 'A2*2'],
});
pickupDance('Rondeau', {
  A: ['G2*1 A2:#*1', 'D3*4', 'D3*2'],
  B: ['D3*1 C3*1', 'F2*2 G2*1 A2:#*1', 'F2*2'],
  C: ['F3*1 D3:#*1', 'A2:#*2 G2*1 A2:#*1', 'A2:#*2'],
});
