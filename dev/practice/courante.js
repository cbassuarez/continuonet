// Append after pickup_dances.js in the R115 preview. Original bass and figures.
{
  const courante = dance('Courante', 'Gm', '3/2', 'courante', 'french',
    imslp('Pieces_de_clavecin,_1687_(Jacquet_de_La_Guerre,_Elisabeth)'),
    'Original study. Three beats give way to two.',
    'D3:#*1 | G2*2 Bb2:6*1 A2:6*1 G2*2 | C3*3 Bb2:6*1 A2:6*2 | ' +
    'Bb2*1.5 C3*0.5 D3:6*2 Eb3*2 | D3:4-#*4 G2*2 | ' +
    'G3*2 F3:6*2 Eb3*2 | D3:6*1 C3*1 Bb2*2 Eb3*2 | C3*3 F2:7*3 | Bb2*3 Bb3*2',
    'F3*1 | Bb2*3 A2:6*1 G2*2 | F2*2 Bb2*1 C3*1 D3:6*2 | ' +
    'Eb3*2 D3:6*2 C3*2 | F2:7*3 Bb2*3 | Bb3*1.5 A3:6*0.5 G3*2 F3:6*2 | ' +
    'Eb3*2 C3:6*2 Bb2:6*2 | C3*3 D3:4-#*3 | G3*3 G2*2');
  courante.comparison = true;
  courante.sourceLabel = 'Compare the courantes in Élisabeth Jacquet de La Guerre’s Pièces de clavecin, Livre 1 (1687).';
  courante.form.pickup = true;
  courante.b = courante.form.order.map(k => courante.form.sections[k]).join(' ');
  const index = PRESETS.Dances.findIndex(p => p.name === 'Corrente');
  if (index < 0) throw Error('Missing Italian Corrente');
  PRESETS.Dances.splice(index + 1, 0, courante);
}
