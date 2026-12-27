# R046 deferred rehearsal checks

Eight exposed R040 requests were chosen for their earlier defects. This is a regression check on the sealed Python reader. It does not estimate rates on new music or test audio, historical style or preference.

| R040 index | Accepted extra action (zero-based slot) | R045 incomplete joins | Change in RH attacks | Change in binds |
|---|---|---|---:|---:|
| 10 | Earlier inversion 5 | 6, 14 | +2 | −2 |
| 14 | Earlier inversion 5 | 6, 14 | −7 | −2 |
| 41 | Earlier inversion 11 | 12, 19 | −8 | −2 |
| 44 | Earlier inversion 18 | 5, 12, 19 | −3 | −2 |
| 47 | Earlier inversion 18 | 12, 19 | +6 | −1 |
| 77 | Reserve third 7, 15 | 6 | −7 | −1 |
| 120 | Unpinned preparation before the bind | None | −5 | −1 |
| 124 | Reserve third 6, 13 and prepare before the bind | None | −1 | −1 |

**Obligations.** R046 completed all 21 retained sevenths, up from 9. All 15 marked directions that had been physically played in the initial drafts survived at the same ranks and pitches. The independent test reconstructs the descending bass and the motion of each upper rank, one uninterrupted key across the seventh, at least 20% coverage of each moving pitch on its respective side, and the requested third without its opposite at the one-fifth probe. It requires an actual release and attack at the marked boundary. These conditions allow gaps elsewhere in the chord.

**Binding and timing.** The first drafts matched across seals. In R045 #120 and #124 a G4 arrived on time in rank 0 of slot 12, whose written grip actually assigned C5 to that rank. R046 avoids both promises. Each of the 43 remaining binds matched the outgoing gesture, incoming rank, grip and fresh physical strike at the exact tick. In #77 the short minor third at 7 arrived 6.12 ms earlier, now on the beat. Slot 15 was already on time. In #120 two pinned retries failed. Only the unpinned attempt passed, changing three final tempo values and one left release from tick 19176 to 19188. Every left pitch, attack tick and assigned finger survived. All other requests preserved their prior left rows and tempo maps exactly.

**Upper costs.** Right attacks fell from 781 to 758. Attacks excluding place, resolution and spread fell from 521 to 499. Within-slot rank groups with ≥3 attacks and ≥2 pitches fell from 95 to 93. Binds fell from 55 to 43. The single omitted slot in #41 moved from 11 to 16. Only attacks are matched to rank labels since rank segments can end while the same physical key continues. Coverage and releases come from the decoded physical score. The short-reservation hook can run when the third would already sound on time. No branch in isolation receives credit for the whole outcome.

**Scope.** All eight standalone R046 readings matched empty transport on every captured field except the handoff itself. Their committed rows and tempo maps were identical and no edits or pauses were needed. R045 had refused six of those empty transports. The three cadence studies, three projected openings, three one-event prefix commits and three calls carrying those exact commits were unchanged across versions. Extra search never ran in these 12 calls. The projected opening for #77 and resumed hand for #10 still refused. Refusal equality covers the public reason only.

**Isolation.** Cancellation immediately after the first changed inversion (#10, slot 5) and the first new short-third duty (#77, slot 7) restored the observed native hooks and context. Refusing every extra attempt (four for #10 and three for #77) returned each R045 unresolved standalone fallback with the extra refusal log and preserved the empty-transport refusal. Repeated cadence studies and ordinary solves then matched the saved readings. Direct checks rejected a forged rank and a one-tick-late strike on both readings. The evidence verifier also rejected those two alterations and a false retry flag on each.

## Reproduce from the repository root

Use the two sealed local installations. The capture verifies both archive and installed file hashes. Run serially. Existing evidence is compared byte for byte.

```sh
.venv/bin/python -IB pretrain/round046/guard/capture.py 45
.venv/bin/python -IB pretrain/round046/guard/capture.py 46
.venv/bin/python -IB pretrain/round046/guard/report.py
.venv/bin/python -IB pretrain/round046/guard/isolation.py
```

Full snapshots, retry hook observations and per-slot attack differences stay under the ignored local/round046/guard directory. Hook observations may repeat during internal rehearsals. The table lists distinct changes on the accepted attempt.
