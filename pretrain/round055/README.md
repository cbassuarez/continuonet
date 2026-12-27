# ContinuoNet R055 · Across the bar

[Play the development model](http://127.0.0.1:8804/labs/continuonet/) · [Listening guide](LISTEN.md) · [Local archive](../../local/round055/player-f064816d40a2.zip) · [Verification](receipt.json)

**A figure can start before the new bass, sound over the barline and resolve afterward.** Listen first to [the bass and inner voice](../../local/round055/continuonet-inner.wav) and then [the full texture](../../local/round055/continuonet-figures.wav). In each clip, the ordinary 53→6 is followed by a re-struck C and then a D that stays down through the change to A before falling back to C. The three examples begin at 0, 3.99 and 7.98 seconds.

[Hear the same idea in a running arpeggio](../../local/round055/continuonet-elisions.wav) · [Four extended rolling motions](../../local/round055/continuonet-rolling.wav) · [Five endings over the same last bass](../../local/round055/continuonet-endings.wav) · [One ordinary performance combining all three](../../local/round055/continuonet-through.wav)

This is a private checkpoint. The native player, the site's original score page and the separate local diagnostics use one reader. The production site and released player remain unchanged. The archive inherits the [source notices](../../player/SOURCES.md), including ACoRD's noncommercial terms.

## Which notes survive a change?

The [R054 solver](../round054/README.md) proposes a passage before committing the keys. A two-sided elision must cross an actual bar with a different bass. A repetition lifts the key, lets it reset and strikes it again. A neighbor must be permissible in both harmonies. Its actual key-up is after the bass, before the principal returns. A finger assignment, physical witness and complete played schedule are required on both sides. The [extra checks](guard55.py) preserve the other pitch counts in both figures, the bass-hand attacks there and bound destinations outside a newly planned passage. When an intervention fails, the verified baseline remains available.

A roll can last across multiple bars. It changes the plan for what follows, including timing and sometimes release lengths or voicings. A closing gesture on its own preserves the approach and lower hand exactly. The learned timing and choice priors are described in [closing chords](../round054/close/README.md) and [broken-chord patterns](../round054/rhythm/README.md). R055 adds physical checks and recognition. It inherits those fitted parameters without another fit.

The [recorded barlines](../round054/seams/README.md) establish that repetitions and neighbor returns do cross a bass change. The [stricter timing study](bar/README.md) found only one training example matching the earlier long hold and the complete timing and support criteria. The player keeps its fixed offsets. On the standalone repetition these are approximately −120 and +62 ms, with 99 ms for reset. The auxiliary sounds from about −97 to +46 ms. These are engineering choices. No timing model was selected from the test works.

## A written seventh before the tonic

[Listen to A♭–G major and A♭–G minor](../../local/round055/continuonet-thirds.wav). The upper G remains down and the bass lands on G2. The [written rule](inside/README.md) also applies when the final tonic is typed into the same statement as 763→853. It keeps the primary key, the local third, the crossing register and already sounding directed motions. This avoids labeling every direct continuation to tonic a half cadence. In a separate 214-call study, four older G-minor misses with no tonic after the fifth remain outside this repair.

## What passed

| Check | Result |
|---|---|
| [Regression](regression.json) | All 397 standard inputs played. 394 equal R054. Two previously displaced six-attack lines are restored and one C-minor approach now holds G. All 214 previously realized directed marks survive. |
| [Paired hand study](trials/README.md) | 318 verified schedules. 92 rolls, 61 closing treatments, 100 unchanged declines. Two readings combine a roll and ending. All 128 written joins now use the literal hold and directed ranks, up from 108. |
| [Explicit 53 and 6 figures](figures/README.md) | Four of 72 directed interventions passed on six designs. All 68 declines preserve the plain reading. A separate positive control also verifies omission, zero ornament amount and cut behavior. |
| [Exact delivered seeds](accepted/README.md) | 185 native and 220 adapter requests replayed without retries. Every fingerprint matched R054. |
| [Browser worker](worker.json) and [Play](live.json) | All 28 saved requests reproduce native MIDI and contacts. Twelve counted scores generated the expected readings without any gesture control. Three open grounds reached a verified final hand. |
| [Notation](route.json), [saved links](routes.json) and [acoustics](excerpts.json) | The seven new takes show their expected bass and schedule the decoded attacks. All 21 earlier takes retain their exact saved fragments. All 326 routes and 36 figure buttons pass. The sampler differs on each side of the tested crossings and after the final bass on all four closing contrasts. |

**Limits.** Of 128 written joins, 87 retain the complete grip with the crossing key for at least 80 ms on both sides. The remaining 41 do not, including the moving harpsichord approach in D minor. Five two-pass waves are declined to protect a later note or simultaneous chord. Of 92 completed rolls, 74 alter bass release timing and 63 change a later upper pitch collection. No notated bass attack tick or pitch changed. The player can bridge bars inside a solved span. It cannot continue this gesture across a committed streaming cut. Tests of selections, scheduling and sound differences do not establish listener preference.

## Use the reader

From the directory containing the built player, use Python 3.14 and the existing NumPy environment. Omitting both options lets the player choose. Details for an attempted gesture are under `p['round024'].get('performance54')`. A request can decline.

~~~python
import reader
cfg = dict(text='C3:53*3 | A2:6*3 | D3*3 | G2*3', finish='C3:53*3',
           meter='3/4', key='C', seed=55104, bpm=74, passes=1,
           instrument='harpsichord', school='continuo', timing='micro')
p = reader.chains(**cfg, stroke=dict(mode='elide', event=0, bridge='neighbor'))
midi = reader.verified55(p)
~~~

Use `bridge='repeat'` for a re-strike. For a long passage, choose `stroke=dict(mode='wave', event=0, count=4, bridge='neighbor')` on the [four long harmonies](../round054/auditions.py). Other motions are `arc`, `circle` and `fan`. Ending options are `plain`, `spread`, `neighbor`, `flourish` and `combined`. The plain setting suppresses new automatic gestures and keeps existing ordinary playing. Explicit instructions are for controlled comparisons in the same solver. They do not add UI controls.

## Reproduce

Use the existing R054 archive, local inputs, captured baselines and listening bank. [R054 setup](../round054/README.md#reproduce) covers the fits and previous server. The [inside-clause](inside/README.md), [barline](bar/README.md) and [paired](trials/README.md) studies include separate commands.

~~~sh
D=pretrain/round055
Y=.venv/bin/python
P=$($Y -IB "$D/build.py")
$Y -IB "$D/regression.py" "$P"
$Y -IB "$D/accepted/run.py"
$Y -IB "$D/figures/test.py" "$P"
$Y -IB "$D/auditions.py" "$P"
node pretrain/round024/pack.mjs "$P"
node "$D/links.mjs" "$P"
$Y -B dev/check_server.py "$P"
$Y -B dev/serve.py --whole --port 8804 --player "$P" --takes local/round055/links.json
~~~

With the servers on 8803 and 8804 running, use a second shell.

~~~sh
D=pretrain/round055
node "$D/worker.mjs" 8804 "$D"
node "$D/routes.mjs" 8804
node --input-type=module -e 'await import("./pretrain/round055/live.mjs");process.exit(0)' live 8804
node --input-type=module -e 'await import("./pretrain/round054/route.mjs");process.exit(0)' route 8804 "$D"
node --input-type=module -e 'await import("./dev/check-figures.mjs");process.exit(process.exitCode||0)' figures 8804 8765
node pretrain/round054/excerpts.mjs 8804 round055
.venv/bin/python -IB "$D/receipt.py"
~~~
