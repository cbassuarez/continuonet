# Keep the octave already chosen at the final tonic

The thirteen previously incomplete R038 readings had 16 failures across 32 written joins. The private retry repaired **both joins in G minor #92** and left the other twelve readings exactly as played. Fourteen joins still fail. This is a post hoc test of one exposed reversal.

| Comparison | Result |
|---|---|
| #92 vs the original organ performance, seed 38161 | The first retry passed at the normal approach cutoff of 7680 ticks. All 56 committed assignments survived, including the complete 18 left-hand contacts. No additional omissions, tempo or registration changes. The revised right hand replaces 63 contact tuples with 48 after the cutoff. |
| #92 vs the first rejected retry | All 105 decoded contacts, including 88 right-hand contacts, match with identical timing. The only extra contact is the original G3 at ticks 23061–24925 above G2 on the **separate final tonic**. |
| Two D major arrivals | D4 now sounds continuously through ticks 9600 and 21120. Both other lines reach their written ranks with the early major third. |
| Other failures | Nine had no prior octave. In #60, #61 and #62 the forecast never reversed the existing octave decision. All twelve preserve stock MIDI, assignments, clock, actions, structure and planner trace. |

The same draw of 0.713920 fell below the original probability of 0.733445 and above the revised 0.683121. [The private policy](commit.py) uses the old two width inputs only during the native octave decision inside the reservation schedule. It requires an actual prior octave and fingering, identical final slot, score, grip and draw, a verified probability reversal and available original key. The native constructor still applies all its own vetoes. It suggested tick 23059 and the existing keybed schedule pinned the original 23061 before fingering. The new forecast is preserved separately. No attacks or fingers are edited after solving.

[The paired replay](results.json) checks stock hashes, keyboard, fingering including transfers, tuning and joins. On a selected reading it also checks counterpoint, score, exact prefix and left-hand equality. [An independent replay](witness.json) captured all three stock rejection hashes and compared the first to the accepted retry. Nine synthetic negative gate checks cover missing or withheld choices, inappropriate slots, changed grip or draw, stale or unchanged forecasts and insufficient recovery. The six constructor calls are internal passes on one offer.

The revised forecast reacts to different upper activity. A blanket override could thicken the ending or interfere with a crossing or an explicit withdrawal. Keep this restricted to identical prior commitments with every physical and musical veto intact. One reversal gives no estimate of listening preference or safety across fresh scores. This experiment did not change the reader or archive.

## Replay

From the repository root with the pinned R038 player, transfer observations and [R039 failure trace](../failures/README.md) present, run one interpreter at a time.

```sh
.venv/bin/python -IB pretrain/round039/octave/run.py
.venv/bin/python -IB pretrain/round039/octave/witness.py
```

The scripts verify the sealed files and write detailed evidence under ignored `local/round039/octave/` and compact results here.
