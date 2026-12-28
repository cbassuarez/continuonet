// A saved double stop consists of adjacent contacts. Match both before
// touching either gain. Separate instruments and buses never share a pair.
function unissonBalance(bus, contact, key, tag, on, row) {
  const held = this.unissonContacts ??= new WeakMap();
  const prior = held.get(bus);
  held.delete(bus);
  const g = gesture(tag);
  const pair = unissonLevels[key + '/' + g.layer];
  if (!pair || !g.course || g.legato || g.tasto ||
      row.course !== g.course || row.sha256 !== pair.hashes[Number(g.open)]) return;
  if (prior && prior.on === on && prior.key === key && prior.pair === pair &&
      (tag & 1) === prior.direction && g.open !== prior.g.open &&
      g.course - prior.g.course === (g.open ? -1 : 1)) {
    const opened = g.open ? contact : prior.contact;
    const stopped = g.open ? prior.contact : contact;
    opened.gain.setValueAtTime(pair.opened, on);
    stopped.gain.setValueAtTime(pair.stopped, on);
  } else {
    held.set(bus, {contact, key, g, direction: tag & 1, on, pair});
  }
}
