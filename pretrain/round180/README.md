# R180 · How long a trill can stay fast

Private listening trial on top of [R179](../round179/README.md). The same
lassos identify the same motions. The harpsichord player can now overlap
two neighboring keys and recover the first key sooner during a short burst.
The other voices, bass clock, registration and audio engine stay fixed.

## Evidence and interpretation

For each detected alternation, take the shortest run of one, two, through
six consecutive attack intervals. Average the lower quartiles across two
training recordings, giving each recording equal weight. The first
two-interval estimate was 118.88 ms. The player keeps its 120 ms minimum
for the same finger. No gesture had more than three consecutive returns
under the former 145 ms threshold. The median closing pair averaged
133.5 ms across recordings.

A proposal must pass every sliding window, including the middle of a
long shake. The lower bounds in milliseconds are 120 for two gaps,
197 for three, 280 for four, 380 for five and 465 for six. Beyond six
use the pooled typical 77.5 ms per gap. The longest fitting fragment was
626 ms. The continuation beyond that is a conservative choice. The
existing chord grouping requires individual attacks more than 60 ms
apart. Tick rounding gets a small margin.

The following counts describe the timing rules alone on detected
fragments. The last two recordings were already examined in R179.

| Rule | First two recordings | Other two recordings |
| --- | ---: | ---: |
| Former 145 ms return | 6/34 | 2/11 |
| Fixed 120 ms return | 26/34 | 9/11 |
| Duration and consecutive return limits | 16/34 | 5/11 |
| Plus chord separation | 8/34 | 4/11 |

The third clip has just one fragment. It passes the fixed 120 ms rule
and misses the duration limits. A simple fixed floor admits more fragments
but also accepts indefinite 65 ms strokes, which the recordings do not
establish. No long-duration endurance or preference is inferred.

The overlap comes from the player's instruction. It uses up to 22 percent
of the preceding interval or 30 ms, whichever is shorter. The next
attack on the same pitch needs at least 54 ms of release room in this
proposal, allowing for rounding on the saved grid. The existing 49 ms
live and 48 ms audit reset requirements still apply. These are design
choices. The acoustic onsets alone cannot establish key lift times.

## Scope and replay

The native reader proposes the change within the existing matched
motion before key commitment. A private digest binds each pair of pitches,
every relative attack and intermediate release, and the final held
duration in score ticks. The last hold can cross a tempo change. This
allows a fresh process to recheck the gesture from shifted MIDI and
signed continuation state. Raw fast-return counts stay visible. A
different key, lift, hand, broken pattern or incomplete gesture cannot
use a fast return. The final native check protects the whole hand.

Three two-finger trills gained 24 overlapping transitions. Two of those
trills used a faster return. The traveling thumb and organ controls
kept their earlier schedules. All three preserved stroke count, first
and final attacks and final lift. All 2,977 surrounding contacts matched
R179, and 855 contacts on alternate seeds matched the original reader.
All 47 native readings matched their browser worker schedules and digests.
All 3,004 saved contacts round-tripped on the 5 ms grid.

At fixed revised attacks, replacing detached releases with the overlap
increased the existing shared case return by 1.1 to 2.3 dB during these
three phrases. This is a rendering measurement. It says nothing about
preference or the acoustics of the source instrument. Listening is open.

## Local verification

Synthetic tests require no personal data. The private rebuild requires
the exact R179 archive and the timing parameters and contact digests.
Use a fresh output directory from the repository root.

~~~sh
y=.venv/bin/python
"$y" -IB pretrain/round180/test_trill.py
"$y" -IB pretrain/round180/seal.py --weights local/training/lasso175/fit180/trill180.json --out local/round180-check
cmp local/round180/candidate.json local/round180-check/candidate.json
~~~

Keep the personal player, review key, recordings and all individual
timing observations local.
