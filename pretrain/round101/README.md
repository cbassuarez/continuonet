# R101 · Prediction on a performed continuo

[Protocol](PLAN.md) · [Read-only source checks](../round059/contacts/observations.py) · [Inventory](sample.json) · [Learning](fit.json) · [Transfer and controls](transfer.json)

The existing local alignment contains 175 takes, seven players and five works. Complete contiguous bars yield 7,991 fit pulses, 1,200 development pulses and 4,102 reserved pulses. Matching the upper hand by pitch relative to the bass is a proxy. Interpolation inside measured bass intervals supplies the pulse labels only. The player sees printed bass and completed upper history. The development work has no wholly sustained bass pulses. The test work has 719. All of these sources had earlier uses in the project.

R098 scored 2.599 on work 4. Refitting its output scored 2.175 and updating the entire model reached 2.170. A new 32-unit model at epoch 24 scored 2.031, with 1.748 on the held-player check. All values are macro negative log probabilities in nats. On the reserved work, the selected model scored 1.782 against 2.017 for the fitted rate, 2.805 for R098 and 1.830 with its recurrent state erased. Quantizing the selected weights changed 17 of 4,102 preferred classes. Quantizing the training gradients as well changed 54.

The preferred performance model scored 2.651 on the printed work split where R098 scored 1.064. It stays experimental. The [next joint fit](../round108/README.md) uses one evolving state whose inputs can be observed on either kind of music. No listening reference was used.

With the earlier local data and pinned R098 and R099 fits, run `windows101.py`, `fit101.py`, then `transfer101.py` using the repository Python with `-IB` and one numerical thread.
