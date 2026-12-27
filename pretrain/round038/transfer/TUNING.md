# Does a newly introduced key receive its frequency?

**Yes.** In a separate regression on the corrected R038 build, a C4 absent from the entire ordinary performance appears once between two D4 contacts on the harpsichord. The instrument adds exactly one frequency entry, 248.22789768272258 Hz at MIDI 60. The independent quarter-comma calculation from A4 at 415 Hz gives 248.22789768272264 Hz. Every prior frequency stays unchanged.

The 87 byte-ranked turns in the [external panel](README.md) used keys present elsewhere in those scores. The [first twenty short paired probes](tuning.json) suppressed unrelated ornament positions. All twenty declined. We then selected a single prospective witness for a regression from the recorded alternatives. On panel index 19, answer slot 11 with fixed fifth-first order gives the lower neighbor of D4. The default byte ordering at this slot chooses a different host. This extra trial is outside all reported ordering and feasibility totals.

The [exact request and evidence](alternate.json) preserve the exercise and checksums. The ordinary and requested schedules match the earlier recorded baseline and alternative, including the alternative's finger assignments. This tests the actual candidate through its public reader. Neither altered input tuning nor a mocked solver was needed.

```sh
.venv/bin/python -IB pretrain/round038/transfer/tuning.py
.venv/bin/python -IB pretrain/round038/transfer/alternate.py
```
