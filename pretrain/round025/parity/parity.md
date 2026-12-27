# R025 default performance parity

**R025 `1acd560c21ab` matched R024 `5ac06f1b0ab5` on all 185 direct readings and 220 complete bridge responses.** All four previously refused first attempts and the malformed figure returned the same bridge errors.

| Direct panel | Same MIDI hash | Identical ledger | Decoded contacts |
|---|---:|---:|---:|
| Original requests | 175/175 | 175/175 | 13,811 |
| Additional repertoire | 10/10 | 10/10 | 561 |

The original requests yielded 153 distinct MIDI hashes and 164 distinct ledgers. Including the ten repertoire entries raises those counts to 161 and 172. No reading in this panel selected the new anticipation repair. These controls establish preservation of earlier performances where the repair did not intervene.

Of the 175 requests, 171 played at the submitted seed. Three Durezze e ligature requests declined 71102 at the harmony, preparation and cadence check, then played at 71103. One later Descending tetrachord request declined 71302 at MR09 committed motions, then played at 71303. All ten additional entries played on the first attempt.

## Reproduction

Run from the repository root with the local archives and ledgers available.

```sh
.venv/bin/python -IB pretrain/round025/parity/check.py local/round025/player-1acd560c21ab
```

[The runner](check.py) checks both manifests and every extracted file against the corresponding archive. It pins the R024 archive, ledger index, request and figure banks, R024 repertoire definitions, prior results and the local Python bridge by SHA-256. It uses the sibling `cbassuarez.github.io` checkout unless `CONTINUONET_SITE` names another checkout. [The metrics](metrics.json) retain both archive hashes, the test inputs’ hashes, ordered output digests and individual first refusals.

## Direct comparison

The 175 requests comprise 92 ordinary and 40 mixed inputs, 24 combinations of instrument, school and amount, 13 study modes and six more controls. The ten R024 repertoire entries are separate. Each request starts at its submitted seed, honors its original attempt limit and retains every refusal. The test calls the public R025 reader without overriding any new defaults. It checks each verified MIDI hash and compares the canonical performance record byte for byte with the saved R024 ledger. It decodes the emitted MIDI, checks all contact pitches, tracks, attack and release ticks and tempo against the record, then runs the key scanner.

## Bridge comparison

Each archive loads the same pinned adapter in its own Python process. The two passes run serially with a single numerical thread. The runner uses the recorded 175 inputs and their hand and rest instructions. For the 18 requests without a school, the prior parity convention supplies `continuo` explicitly to match the direct reader. The bridge alone would default to `couperin`. The runner adds 12 held, 12 signed and 12 moving figures plus nine separate hand or rest instructions. These 45 cases also have independent saved note schedule hashes.

The comparison hashes complete parsed JSON responses with sorted keys, including scheduled notes after edits, registration flags, bass timing, duration, pluck count, chosen seed and underlying MIDI hash. For each known refused seed the runner also sends a single-attempt request. It compares the error payload and checks that an invalid figure is located at the second note.

This is a serial native Python regression. Concurrent requests, browser workers, rendering, playback, musical preference and the effectiveness of the new choices require separate evidence.
