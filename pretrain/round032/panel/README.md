# Lower pincé release controls

These are generated harpsichord exercises for a mechanical overhang test. The durations below measure key contact. Audibility, room decay and musical preference need separate evidence.

Run `.venv/bin/python -IB pretrain/round032/panel/panel.py` from the root to rebuild the ignored `local/round032/panel/panel.json` and [summary](summary.json). Run `.venv/bin/python -IB pretrain/round032/panel/check.py` for a quick read-only check in seconds. The local inputs and sealed R031 reader must match the file digests in the summary.

| Group | Pairs | Plain performances | 0 ms | 40 ms | 80 ms | 120 ms | 160 ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| R027 development | 49 | 32 | 49 | 48 | 46 | 43 | 35 |
| R031 evaluation | 21 | 21 | 21 | 21 | 21 | 21 | 11 |

All prior turn MIDI digests replayed. Four identical Diruta and Santamaría turn schedules counted once each. The R031 evaluation reused previously studied material. In particular, eight `repeated` cases share the written line of `exchange` and `french` in development. The rows are correlated. The clean flank controls include both seed 71102 cases with Eb3 before the 763. Both permit every cut, with 565 ms remaining at the longest cut.

Each entry in `cases` has `plain` and `turn` schedules. Times use the emitted tempo map in seconds. Each `notes` entry gives MIDI pitch, attack, release and register rank. Parallel `tracks` values 0, 1 and 2 mark written bass, additional left and right. All indices are zero-based. `left` lists the slot's left-hand note indices in attack order. `next` indexes the following written bass. To test one option where `ok` is true, copy the turn and set only `turn.notes[turn.left[2]][2]` to the option's `end`. Leave `plain` unchanged. `actual_ms` reports the shortening rounded to a MIDI tick. The maximum discrepancy from request was 0.482 ms or less.

The public reader supplied both baseline schedules. For each cut the probe passed the changed terminal tick to the sealed reader's private insertion function in memory. The returned principal alone must retain both 310 ms and 55% of the entire plain gate. Those floors excluded 34 cuts. All 246 remaining positive cuts and 70 uncut turns passed the native checks. These include key coverage, voice obligations, full fingering and movement, ledger and standalone phrase checks. Comparison against decoded MIDI and finger assignments additionally enforces that only one release moved. No reader, weights or playback policy changed.
