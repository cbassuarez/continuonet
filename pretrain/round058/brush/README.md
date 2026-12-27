# A declined brush keeps the final spread

**All 24 declines now reproduce ordinary playing exactly**, up from 18 on [R056](../../round057/brush/native/README.md). Harpsichord cases 0, 2, 4, 6, 8 and 10 retain the original automatic spread, including closing fingers, attack ticks and releases. Those six are the only directed MIDI changes. All 24 ordinary MIDI files, hands, clocks and marked destinations match R056.

[Results](results.json) · [Plan](PLAN.md) · [Frozen exercises](../../round057/transfer/panel.json)

The 48 R058 calls use six exposed designs, both meters and both keyboards at 80 quarter notes per minute. Each arm has 2,304 contacts, 40 marked motions, 153 prior destinations and 16 literal seventh crossings. Each pair has identical decoded keys, complete ledger, left and right fingers including transfers, tuning, registrations and voice decisions. The explicit request recorded the ordinary reading's source digest and evidence. All 368 slot refusals match the original order, including 221 committed lines, 112 reserved events and 35 incompatible grips. Neither arm produced three alternating sweeps. This is a regression test of declines and supports no claim about successful execution.

Run `.venv/bin/python -IB pretrain/round058/brush/check58.py` from the repository root. The first harness loaded the earlier audit under the player's own verifier name, invalidating that attempt. The corrected run imports the audit under a distinct name and checks the native verifier path against the sealed player. It reruns the complete panel.
