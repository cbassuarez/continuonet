// Include in the local trial beside Strings. Only the current contact on a
// course can pass its bow state on. A new bus has no previous contact.
const lastBow = new WeakMap();
function bowContact(previous, contact, key, tag, on, off, row, rate, offset) {
  const prior = lastBow.get(previous);
  lastBow.set(contact, {key, tag, off});
  const gap = prior && on - prior.off;
  if (!prior || prior.key !== key || gap < 0 || gap > .035 ||
      !((prior.tag ^ tag) & 1) || tag & 64 || off - on < .24 ||
      !row.attack || row.attack >= row.loop[0]) return offset;
  // The same speaking length is already vibrating at the bow reversal.
  // Enter the recorded build-up a little later, still before the loop.
  const rise = Math.max(0, (row.settle || row.attack) - row.attack - .06);
  const lead = (tag & 1 ? .055 : .080) * rate + rise * .25;
  const advance = Math.min((off - on) * .30, .15) * rate;
  return Math.max(offset, Math.min(offset + advance, row.attack + lead, row.loop[0] - .10 * rate));
}
