# Can a short spread decision survive native R059?

**The existing explicit rise is a useful placement test.** Changing the ordinary attack inside generation usually disturbed the later hand. In the existing guarded rise route, seven of 17 compact grips that the new forecast chose to spread changed without affecting any unrelated note, finger, clock, marked motion or measured recurrent observation. All seven were also chosen when history was removed. No dyad-specific difference survived the fixed draws.

[Initial plan](PLAY.md) · [Primary results](play.json) · [Matched clock and explicit plan](ROUTES.md) · [Route results](routes.json) · [Post hoc width check](EVEN.md) · [Width results](even.json)

## Primary probe

Use only the sealed R059 reader. Start from all 72 R025 exposed opening jobs. Of the 400 archived regression jobs exclude 199 organ and 105 with no three-key placement or spread in the saved actions. Repeat the other 96 and require identical source MIDI. The 168 complete ordinary readings supply 84 unprotected host groups in 65 readings. There are 45 compact and 39 ascending sources. The 49 later hosts all had earlier triple observations and 18 also had earlier dyads. The 35 phrase-initial sites are controls with no history. Related major/minor and transposition requests share draws. There are 23 distinct uniform values in total, seven among the 18 sites with dyad history.

At each host predict from the unordered intended grip and closed intervals alone. Use the same R025 seed and event draw for the full estimate, the same weights with dyads hidden, the same weights with empty history, and a score-only refit. Masking dyads changes the threshold by .0784 on average where present but crosses none of the actual draws. Empty history changes two choices, and the separate score-only fit changes six. Each single-host change is a distinct counterfactual starting from the same source. These counts do not describe a performance with all the changes together.

During a controlled re-read, offer the opposite action at the precommit point in `execute25.respond` for each host where any arm would change the source. Keep all native eligibility, hand checks, ordinary rehearsal and automatic treatment. A spread uses R049's original joint draw. A compact attack puts the same keys at the source's earliest time. Require exact full physical verification, unchanged assigned contacts outside the host, unchanged pitches, releases, transfers, clock, underlying voicing, left hand, held seventh and cadential duties. Additionally require unchanged measured recurrent observations. The intervening code is an in-memory diagnostic at the native hook. No archive is rewritten.

* The full arm requests 32 changes. Thirty reach the requested category (16 to rise, 14 to compact). Two remain unchanged. Across all arms there are 34 distinct requests, 32 actual changes. **Zero** preserve the entire outside schedule. All 32 alter the later clock and later assignments. Twelve also alter the left hand and four change a prior assignment. All complete native returns pass MIDI, key and substitution checks.
* Replaying the full ordinary source clock via MR33 as a retrospective control preserves strict isolation on two of the 34 (reg205/206). Both are the same compact-to-rise choice across every arm. One clock-only sham already changes the source, one offer stays unchanged and 30 still change later assignments. A frozen pulse alone is insufficient.

## Original R059 requests

On every compact host ask the existing unmodified R059 explicit route for a rise at precisely that event. A successful keyboard comparison preserves the original first attack, other assignments and clock. A decline must preserve all original MIDI, actions and fingering. Include all 45 hosts to measure physical availability separately from the forecast.

| Route | Strictly isolated | Full selected and isolated | Mask dyads | Empty history | Score only |
|---|---:|---:|---:|---:|---:|
| R049 measured rise | 15 | 7 | 7 | 7 | 5 |
| Existing even comparator, post hoc | 21 | 9 | 9 | 7 | 5 |

Both routes decline 16 because the earliest key was not the lowest, and two for early bass release. The remaining 12 measured rises and six even rises are physically isolated but change only the host's recurrent activity bit from 0 to 1. All twelve measured cases have eight written events and no subsequent matching memory opportunity. The strict rule still excludes them. On the original long seed 25082, event 14, four prior dyads and five triples were available. All arms agreed on a rise. Width changed from zero to 111.0 ms with no outside or recurrent change.

The one positive history example requires the later, **post hoc** even comparison. The matched pair reg26/27 has a single shared prefix and draw at zero-based event 4. One earlier dyad, three triples and a carried-key observation yield .32749 full, .27561 with dyad hidden, .17239 empty and .15783 score-only versus draw .24658. Source width is 40.48 ms. The 158.18 ms rise changes the activity bit. The 125.17 ms even spread changes the opening in isolation with unchanged activity. The ending difference is not independent evidence, and hiding the dyad alone would not change the choice. These trials assess emitted mechanics and conditional capacity, without an audio judgement or automatic model change.

## Reproduction

Run in order using the locked training files and earlier local archives. The script writes summaries here, detailed diagnostic records to ignored local storage, and no music files. The initial conditional model remains frozen.

```sh
D=pretrain/round060/entry
.venv/bin/python -IB "$D/control.py"
.venv/bin/python -IB "$D/playback.py"
.venv/bin/python -IB "$D/routes.py"
.venv/bin/python -IB "$D/even.py"
```
