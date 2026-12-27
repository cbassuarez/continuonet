# What reached the hands across three statements?

[Play the instrument](http://127.0.0.1:8778/labs/continuonet/) · [Original scheduling](http://127.0.0.1:8777/labs/continuonet/) · [Live captures](whole.json) · [Full replay](whole-playback.json)

**Give the player the entire short score before it plays.** The local development server on 8778 uses the same R028 archive as 8777. The only additional change to the site's JavaScript concerns how much of a counted score is requested together. No new controls, model settings, cadence rules, pauses or changes to rendered notes are involved. The server reads files from the site and holds its edits in memory. Production remains untouched.

Open a three-statement score with [B♮ over G](http://127.0.0.1:8778/labs/continuonet/#k=Cm&m=4%2F4&n=3&s=71102&b=C3*2+F2%3A6*2+%7C+Ab2%3A763*2+G2%3A85n3*2&i=harpsichord&q=76&t=micro&r=mixed&c=key&f=C3*4&e=1) or [B♭ over G](http://127.0.0.1:8778/labs/continuonet/#k=Cm&m=4%2F4&n=3&s=71102&b=C3*2+F2%3A6*2+%7C+Ab2%3A763*2+G2%3A853*2&i=harpsichord&q=76&t=micro&r=mixed&c=key&f=C3*4&e=1). Play generates fresh hands and ornaments. The [ordered saved readings](README.md#listen) reproduce the exact chord order and timings instead.

## Why

On the [first two ordinary page runs](live.json) the opening requested two statements and two notes of the next as a provisional ending. The site cut off those two notes and requested the last statement and its real ending separately with another seed. All six approaches reached their correct third with the common G intact. Each worker response had valid hands. Neither concatenation admitted a continuous fingering under the existing solver. The [reconstruction](playback.json) matches all six actual arrival times to within a microsecond.

* From G major the little finger would have to jump down an octave immediately. A 94 ms delay works if all original fingers remain fixed.
* From G minor, D5 had only 1.48 ms to reset. A 47 ms delay clears the key. Clipping a held G also shifts the verifier's preferred transfer window. The original exchange still fits the pairwise constraints. No added pause can make the shortened segment pass the original verifier. [Exact witnesses and negative controls](handoff/README.md).

These two observations led to a [36-pair study](stream/README.md) of different seeds, six exercises and both instruments. Five joined unchanged. Reassigning fingers only on the incoming part allowed eight with zero pause. A pause of up to 80 ms let 24 pass with their original fingers. Five clipped exchanges and seven infeasible incoming hands remained. The study has no evidence for a fixed musical pause. In particular, **unlimited playback, Last round and larger streamed scores can still make unverified transitions between separate jobs**.

## What the change buys

On the local server, a counted score of at most 32 written bass positions including its ending goes to the same reader in one request. The ceiling bounds initial work and has no musical meaning. The usual retries and speculative worker scheduling remain possible. Only one winning response supplies those notes. [Page probes](counts/schedule.json) cover 32 positions, 33 with the ending, fewer passes, a single pass with the ending in the body, and unlimited mode. The ordinary HTML, staff, audio, editor support files, worker, bridge and ZIP listed there match the original local snapshot byte for byte.

| Three statements in C minor | Winning seed | Contacts | Verified keys and hands | Correct ranked and held arrivals |
|---|---:|---:|---|---:|
| Same first seed, V, actual worker | 470812 | 89 | Yes | 2/3 |
| Same first seed, v, actual worker | 500705 | 89 | Yes | 3/3 |
| Fresh ordinary Play, V | 420940 | 79 | Yes | 3/3 |
| Fresh ordinary Play, v | 949749 | 67 | Yes | 3/3 |

The two same-seed controls use the old first seed and the true finish. Solving together produces a new rendition with different future information. The major case lost its tie on the second approach. A [separate preparation experiment](anticipation/README.md) found a possible plan by changing fingers on F5 and A♭5 in the preceding bass before playback, with two more withheld ornaments. The strict plan passed on only three of eight known refusals. It has no authority to revise a finger already played.

The two fresh page runs started with a score only. The harness observed worker requests, the successful responses, the score cursor, keyboard and the calls into the site's instrument. All 146 attacks matched native replay in pitch, onset, release and octave registration within 0.00000001 s. The six bass arrivals had G2, a held G4 and the requested B4 or B♭4 at 320 ms. The last tonic arrived at 20.52 and 19.51 s respectively. This is a scheduling and physical check. The [rendered signal](sound.json) is a separate test of saved readings.

The same [17 native counted requests](counts/README.md) cover 309 bass positions and 2,302 contacts. Both first-seed failures passed on the next attempt. The B minor test at seed 28003 still fails at a budget of one. Both real workers selected seed 28004 with the normal four attempts. The descending tetrachord, chromatic lament, custom organ line, all 36 figure controls and all 113 saved links passed on 8778.

## Reproduce

Use the [parent build](README.md#build-and-check). Keep the original server at 8777 and run the server below in a separate terminal. The player and runtime are identical. Both ordinary and debug addresses receive the same scheduling.

~~~sh
p=local/round028/player-63e9d31926b2
.venv/bin/python -B dev/serve.py --whole --player "$p" --port 8778 \
    --takes "local/round028/takes-$(basename "$p")/links.json"
~~~

From the repository root, run the ordinary browser checks after the debug check supplies its comparison data. The live replay commands consume the two captured performances and verify every original digest. For new random observations choose an unused label, for example `node "$D/live.mjs" 8778 fresh` followed by `.venv/bin/python -IB "$D/live.py" "$p" fresh`. New seeds may expose additional musical faults. Preserve the captured examples for the matched study. The [stream](stream/README.md), [earlier preparation](anticipation/README.md), [handoff](handoff/README.md) and [ornament](withdrawal/README.md) directories document their independent checks.

~~~sh
D=pretrain/round028
p=local/round028/player-63e9d31926b2
node "$D/counts/schedule.mjs" 8778 8777
node "$D/links.mjs" 8778
node dev/check.mjs 8778
node dev/check.mjs 8778 --plain
node dev/check-play.mjs 8778
node dev/check-figures.mjs 8778
.venv/bin/python -IB "$D/live.py" "$p"
.venv/bin/python -IB "$D/live.py" "$p" whole
.venv/bin/python -IB "$D/counts/check.py"
.venv/bin/python -IB "$D/continuity.py"
.venv/bin/python -IB "$D/receipt.py" "$p"
~~~
