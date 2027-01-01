# ContinuoNet 1.0.1 (R183)

[DOI 10.57967/hf/12854](https://doi.org/10.57967/hf/12854) · [Model tag](https://huggingface.co/cbassuarez/ContinuoNet/tree/v1.0.1) · [Source tag](https://github.com/cbassuarez/continuonet/tree/v1.0.1)

The DOI identifies Hub revision [`ae5fa7f`](https://huggingface.co/cbassuarez/ContinuoNet/commit/ae5fa7f1c5afc6c01bff5bafe5c3ab9137eb84d3). It cites version 1.0.0. The source and model tags for that version remain fixed.

R183 is the distribution build of the [R182 research player](../round182/README.md). It uses the same general keyboard path. The [Python example](../../README.md#run-in-python), saved organ demonstrations and [browser player](https://cbassuarez.com/labs/continuonet/) all use the same reader.

## Download

Download [player.zip](https://huggingface.co/cbassuarez/ContinuoNet/resolve/7df4f970ac937526037bf1037df9a93b34ed2b46/player.zip?download=true) from the verified R183 revision on Hugging Face. The [R183 files](https://huggingface.co/cbassuarez/ContinuoNet/tree/7df4f970ac937526037bf1037df9a93b34ed2b46) include the model card, evaluation, Bach demonstration, source credits, component licenses and checksums. The research repository keeps the version record in [candidate-1.0.1.json](candidate-1.0.1.json).

The R183 ZIP is 2,692,228 bytes. Its SHA-256 is `34e0648f84da67b340328602cc2364629036ae890ae8fc84015ba07410394ab0`. This archive contains Python code. Verify the archive before running it. With Python 3.14 and NumPy 2.4.2 installed, run the following from the repository root.

```sh
python -IB pretrain/round183/verify.py /path/to/player.zip
```

## Packaging update

Use 1.0.1 in a new directory. [Protect AI flagged the 1.0.0 ZIP](https://insights-db.paloaltonetworks.com/models/cbassuarez/ContinuoNet/13cb32d6db8c053d82a140a78cfaaf4efee4de58/files?blob-id=95e2d19dd0ef7f06e95f2ed89e8b602c16847ef4) under two TorchScript rules. ContinuoNet ships executable Python source and numeric data. It uses NumPy and contains no TorchScript archive or pickle checkpoint. The report does not identify individual source lines.

The [patch builder](../../release/patch183.py) removes the offline audio tools that started FFmpeg, a process pool and the training helpers that loaded external Python files. It keeps the tuning, registration, MIDI and timing functions used by the reader. Every NumPy archive now loads with pickle explicitly disabled. All 59 arrays loaded without object deserialization. Treat the remaining source as software and check its digest before use.

The [patch comparison](comparison-1.0.1.json) matched the recorded 1.0.0 results on the same 156 requests and 28,776 contacts, including saved replay. All model data and the [parameter inventory](../release_parameters/inventory.csv) are unchanged.

## Verification

The original [paired comparison](comparison.json) covers the 39 keyboard presets on harpsichord and organ at seeds 71102 and 71107. Both R182 and R183 played all 156 requests. They agreed on the selected seeds, MIDI, key schedules and saved replay for all 28,776 key presses. This includes the organ Siciliana transition that failed in R172. The comparison tests the distribution on these inputs. It cannot establish listener preference or equivalence on every score.

The four variations over the ground from Bach’s Passacaglia in C minor use the organ, four passes, 65 beats per minute and seed 374461. R183 reproduced all 380 key presses of the selected R182 performance, with identical MIDI and timing. The browser link stores the performance at 5 ms precision.

For the four-bar example at seed 426 the bass reaches G at 5.802 seconds. The plain version plays B with the right thumb there. In the suspension the right index finger keeps middle C down across the barline. The thumb plays B at 7.454 seconds. [verify.py](verify.py) checks both MIDI digests and the physical assignments in a fresh extraction.

## What ships

The [builder](seal.py) starts with the verified [R175 compact player](../round175/README.md). It adds the general [over-legato](../round181/README.md) and [arpeggio timing and scalar passage](../round182/README.md) code, together with the contact and hand checks those changes need. It reads no private weights or listening material. The 1.0.0 manifest identifies R182 as the comparison parent. The 1.0.1 manifest identifies the original R183 package. The base used for assembly is pinned separately in the builder.

The lasso studies apply only to selected contacts in specific performances. Personal timing adjustments, their trill permissions, per-performance protection lists and listener data remain local. The general reader can therefore differ from the personal player on a marked take. The browser supplies the keyboard samples and case response separately.

## Rebuild

To rebuild 1.0.1 from the original 1.0.0 archive, use the commands below. The patch builder checks the original digest before reading files and never imports code from that ZIP.

```sh
python -IB release/patch183.py /path/to/1.0.0/player.zip --out local/r183-1.0.1
cmp local/r183-1.0.1/candidate.json pretrain/round183/candidate-1.0.1.json
python -IB pretrain/round183/verify.py local/r183-1.0.1/player-02b7d57f2435.zip
```

### Original 1.0.0 build

With the archived R175 compact player available at the path in its local version directory, run the following from the research root. Repeating the full paired comparison also requires the private R182 parent. See the [release procedure](../../release/README.md) for the staged lab and package checks.

```sh
python -IB pretrain/round183/seal.py --out local/round183
cmp local/round183/candidate.json pretrain/round183/candidate.json
```
