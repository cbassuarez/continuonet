# Hear a change nine or ten bass notes later

[Play 22 seconds](../../../local/round053/voices/continuonet-played-returns.wav) · [Four complete saved scores](links.md) · [Worker and sampler records](sound.json) · [Native and browser hand checks](validation.json)

Listen for the order of the last two upper notes. First you hear the earlier chord twice, then the return twice. Each pair begins with the ordinary playing. The second version introduces a single earlier rising roll. Both continuations then use the same seed, 511915, without instructions to recall anything. The first B♭3 is unchanged.

| Earlier chord | Return | What changes on return |
|---|---|---|
| 0.81 and 3.40 s | 6.43 and 9.11 s | After 33 intervening contacts the notes B♭3, D4, G4 become B♭3, G4, D4. |
| 12.01 and 14.68 s | 17.86 and 20.54 s | After 38 contacts B♭3, G4, B♭4 become B♭3, B♭4, G4. Other later gestures also change. |

Both examples are selected from the [R051 exploration](../../round051/performed/README.md) on the same C-minor ground. In the original test the one change to activity at the corresponding earlier position did not affect playback. Four of 86 later exploratory interventions did change it, yielding three distinct responses. Silencing the changed flag removes those contrasts.

The browser worker actually plays each first statement and passes its committed history to the second. All eight hand identifiers and complete hand records match Python exactly. The two-bass excerpts use the existing site sampler and exclude earlier sound so the source cannot bleed into the response. The timings of the decisions and acoustic changes are independently checked. Listener preference remains open.

With R053 running on 8802, reproduce from the repository root.

~~~sh
p=local/round053/player-6dcb41c88097
d=pretrain/round053/voices
mkdir -p local/round053/voices
.venv/bin/python -IB "$d/takes.py" "$p"
node pretrain/round024/pack.mjs local/round053/voices/player-6dcb41c88097
node "$d/listen.mjs" 8802
.venv/bin/python -IB "$d/verify.py"
~~~
