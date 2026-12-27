# R047 replay against the frozen R046 contact study

**All 212 calls matched.** The [sealed candidate](checks.json) played 66 isolated turns in both whole and empty-continuation mode. In R038 case 34 at event 21, the single competing-onset refusal left the ordinary reading intact. All 66 previously saved timing pairs matched. The earlier 12 isolated public requests stayed isolated. Ten earlier refusals, 41 earlier unrelated musical changes and three earlier fingering changes became isolated turns. The remaining request previously disturbed two joins and is now the unchanged refusal.

Counting each whole/empty pair once, the 106 projected handoffs reproduced all 10,958 contacts and the exact MIDI. All 1,974 observation slots agreed with the on-key history. All 110 ordinary and 193 requested retained-seventh checks passed, including repeated checks of the same join under different requests. All earlier contact files retained their digests.

The [earlier experiment](../contact/README.md) supplied all 39 ordinary configurations and all 67 event requests. For each request, the reference is R046's verified insertion on a copy of its ordinary reading. The earlier public R046 variant remains available in the original evidence. No examples were dropped or reselected. These are exposed synthetic harpsichord cases. Different requested events can share the same ordinary performance.

[Replay](replay.py) verifies the candidate ZIP, installed manifest and file hashes, plus a combined digest of the 87 prior contact scripts, results, saved plans and playback files. It invokes the public R047 reader on the original configurations, first whole and then with empty continuation. It makes the ordinary call without a turn request and one new call per original event. The control request remains present even if the expected result is a refusal. Raw native captures stay under the ignored local/round047/replay directory.

[Verification](verify.py) reads the snapshots separately. It compares the whole and committed results with the old plan, including the reconstructed MIDI bytes, attacks and release times, fingers, transfers, voice duties, trajectory, scores and trial decisions. It checks the stored evidence, retained body fingerprint, native key and movement checks, all required seventh joins and every promised left-hand strike. It recomputes observed history from both decoded MIDI and committed contacts. Only the latest 16 observations are stored in the transport token. The test also projects the registered note schedule in seconds back onto the keyboard through the native judge and reconstructs the MIDI from those projected keys. It requires byte equality and the same finger for every key. This projection uses the exact unedited schedule. It does not simulate a live cut, an incoming hand, a browser or an acoustic test.

From the checkout root, run the capture in one process or split it into workers `0 2` and `1 2`. Both workers must finish before verification.

```sh
.venv/bin/python -IB pretrain/round047/replay/replay.py 0 1
.venv/bin/python -IB pretrain/round047/replay/verify.py
```
