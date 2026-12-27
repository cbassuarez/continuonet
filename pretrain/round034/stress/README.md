# Cadence release regression

**R034 preserved all 288 readings.** Neither archive declined a request. Across both runs the [comparison](8b73aed4d16c.json) found no changed MIDI, elapsed clock, hand or finger assignment, registration, upper or lower contact, cadence or sign. The [R034 fingerprints](8b73aed4d16c-fingerprints.jsonl) match the R033 fingerprint file byte for byte. This is a preservation check. The baseline made every promise in the panel, so the comparison cannot demonstrate recovery from a prior failure.

The [locked panel](panel.json) contains eight original tonic exercises and two matched pairs ending on a dominant. They span ten keys, four schools, two instruments, two tempos and four seeds. Each written body appears twice. [The sampling plan](PLAN.md) allocates more seeds to continuo harpsichord because only this combination permits the learned closing gesture. The 288 requests produced 230 distinct MIDI files on R033. School variants and repetitions remain related observations.

## What reached the keys

The [sealed R033 baseline](646faf48671a.json) accepted all 288 requests. Across 21,800 emitted contacts, 271 readings contained a recorded local lift or an earlier ordered release. At the end of each reading the test verified the MIDI, the physical key and finger solution, and the original MR09 obligations. It independently matched each played sign to the decoded right-hand notes, including its last release. There were 28 signs, 13 on the approach and 15 on the arrival.

Five signs included a committed extension with 23 extension contacts in all. The arrival attack is checked separately. **Only one path had an upper note already held across its start.** That small denominator limits the direct evidence for protecting an existing upper note. No title, seed or alternative version was substituted to increase coverage.

| Exercise | Quarter pace | Seed | Slot from zero | Extension contacts | Promised held supports |
|---|---:|---:|---:|---:|---:|
| Long A-flat | 98 | 34217 | 9 | 7 | 1 |
| Busy E | 64 | 34201 | 3 | 7 | 0 |
| Busy E | 64 | 34253 | 19 | 3 | 0 |
| Sixth, major arrival | 64 | 34189 | 5 | 3 | 0 |
| Sixth, major arrival | 98 | 34189 | 5 | 3 | 0 |

In A-flat, the right-hand B-flat at MIDI 70 began at tick 19238 and stayed down to its promised tick 22810. The extension entered at 21726 and carried through 23040. Its seven contacts matched exact attacks, keys and endings before the arrival at 23040. Playback resolution is 960 ticks per quarter. This case is row 53 in the [baseline fingerprints](646faf48671a-fingerprints.jsonl), counting from zero.

The ordinary cadence audit found 356 common right-hand keys held across 720 marked boundaries. Those holds are a separate count from the promise above. The C-sharp minor controls had a seventh above A crossing into the G-sharp octave in 39/48 major arrivals and 47/48 minor arrivals. A crossing requires one uninterrupted contact in both actual grips. All ten exceptions occurred at quarter 98. Eight were the same organ seed at both statements across the four schools. Rearticulating the pitch or changing octave does not satisfy this diagnostic. A figure specifying a seventh alone does not guarantee that the player sustains it.

## Reproduce

Run in separate processes from the repository root. Keep each sealed archive beside its extracted directory. The player receives one ordinary request per seed with no additional inference calls. The source, held paths, individual fingerprints, refusals and comparison are retained here. Full note and fingering records remain in ignored `local/round034/stress/`. Use `--summary-only` to audit the saved records again.

```sh
.venv/bin/python -IB pretrain/round034/stress/replay.py local/round033/player-646faf48671a
.venv/bin/python -IB pretrain/round034/stress/replay.py local/round034/player-8b73aed4d16c
```
