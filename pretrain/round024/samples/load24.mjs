// Cold-start alternative for Keyboard.load. The four-foot flag belongs to a key-down.
export async function load24(board, notes) {
  const four = new Set(), base = new Set();
  for (const [pitch,,, octave] of notes) {
    if (!Number.isInteger(pitch) || pitch < 35 || pitch > 85)
      throw new RangeError('Pitch outside the installed keyboard');
    if (![0, 1, true, false].includes(octave)) throw new TypeError('Missing registration');
    if (board.organ && octave) four.add(pitch);
    else base.add(pitch);
  }
  for (const pitch of four) base.delete(pitch);
  // One initial load creates the room and initializes the map. Preserve buffer memoization.
  if (four.size) await board.load(four, true);
  if (base.size) await board.load(base, false);
}
