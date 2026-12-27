# Held seventh support in the exposed R059 readings

[Plan](PLAN.md) · [Diagnostic](probe.py) · [R059 full performance audit](../../round059/long/README.md)

This investigation stopped after the exposed diagnosis when the priority moved to recording evidence. The proposed fresh panel and comparison have not been run. No changes to the model.

| Case | Heard cause | Minimal tested release extension for 80 ms |
|---|---|---|
| R054 14, D minor | Six complete sonorities preceded the final A4 return at tick 18940. D4 had already lifted and G4 would only last another 52 ms. | D4 and G4 to tick 19018 gives 80.52 ms |
| R054 20, G minor | The bass ended at 813 ms, before the final D4 return at 2049 ms. Two early full statements cannot support the later held seventh. | E-flat3 to tick 14011 gives 80.29 ms |
| R059 transfer 7, jobs 28 and 30 | The first C5 releases 37.5 ms after G5 enters. The middle D5 stays through the change. | C5 to tick 18343 gives 80.47 ms |

The trials preserve every pitch, onset, finger and clock. All three pass the native substitution, key, written-join and MR09 checks on the altered assignment copies. Release targets at 120 ms work too. A 150 ms target fails the original fingering on line 7 as the thumb moves on to B-flat4. Line 6 in 6/8 already improved from R058 to 150.78 ms or more on both instruments. All R059 transfer examples use the earlier 80 quarter BPM test clock and the first title for each meter.

These are physical diagnostics only. An implementation would need to plan the events before key commitment and update performance evidence, including support, trajectories and voice records. Extending E-flat by over a second materially changes the bass articulation. The unrelated forced repeat and ending refusals in indices 20–21 are documented in the R059 long study. An incomplete roll and an earlier finger change differ from a support failure.

Run `.venv/bin/python -IB pretrain/round060/support/probe.py` to reproduce from the R059 seal. Detailed contacts stay under local/round060/support.
