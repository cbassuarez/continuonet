# Keep the original R165 policy for this release

The four reinforcement residuals are a small part of this player. Signed 8-bit weights reduced the policy payload to 1,832 bytes from 9,392 in the archived ZIP. That saves only 7,560 bytes of 3,123,418 (0.242%) before the extra loader and manifest. There is no clear evidence of faster complete readings.

| Weights | Raw weights and scales | NPZ bytes | ZIP member bytes | Median read | Paired median time change (95% interval) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Installed float64 | 9,416 | 10,414 | 9,392 | 56.74 ms | Reference |
| Float32 | 4,708 | 5,706 | 4,761 | 61.18 ms | +0.26% (−2.30 to +3.22%) |
| Int8 with float32 scales | 1,333 | 3,323 | 1,832 | 61.74 ms | −2.12% (−5.42 to +2.14%) |

All 60 valid requests in each condition played. In each condition all 3,277 decoded key depressions and releases agreed with the assigned fingers. Every paired MIDI file was byte-identical. Tempo maps, registration, fingering and the issued policy choices matched too. The unsupported instrument was refused in all three conditions. An independent unmodified reissue of each request with a diagnostic observer reproduced every result.

The policy has 1,177 coefficients across phrase, strand, gesture and touch heads in models/reinforced.npz. The test loaded each candidate from disk into the existing complete reader. The only intervention replaced play.selected() in process. Each int8 row uses its own absolute maximum divided by 127. The reader still uses float64 contexts and matrix multiplication with mixed dtypes, then scales the result. No specialized integer kernel was measured. The recurrent model, random streams, rejection criteria, retries and physical verification stayed fixed.

In 4,938 calls to play.choose on unmodified inputs, no candidate changed either the top score or the sampled winner with matched Gumbel noise. These calls include internal rehearsals and retries. They are not independent musical examples. Int8 changed logits by up to 0.002909 and probabilities by 0.000504 in absolute units. The float32 maxima were below 1e−8 and 2.1e−9 respectively. A different draw could still cross a boundary.

The 10 newly authored exercises have distinct relative pitch and duration sequences. Across six settings per exercise the bank covers six time signatures, different practices, both keyboard instruments, zero ornament, and a repeated pass. There was no fitting or threshold selection on this bank. The independent unit for timing was the exercise. Each of the six variant orders occurred once per exercise. The table gives pooled wall-clock medians and separately the median across exercise medians of paired request ratios minus one. Those statistics can differ in sign. The intervals resampled 10 exercise medians with replacement 12,000 times. Each timed cell has one warm reader execution on a shared machine, excluding MIDI rechecking. These intervals do not capture all system load variation. This is single-thread native Python evidence. No browser latency, human judgment or later checkpoint equivalence is implied.

## Reproduce

Run in this directory with the pinned R165 player and archive locally available. Verify the saved results with verify.py alone. The verifier rebuilds both lower-precision matrices in memory. Re-running trial.py replaces its study outputs, including timings.

```sh
../../.venv/bin/python -B pilot.py
../../.venv/bin/python -B trial.py
../../.venv/bin/python -B verify.py
```

See PLAN.md for the selection and stop rule, inputs.json for all requests, timing.json for per-request records, and summary.json for hashes, numerical diagnostics, transfer sizes, family-level results and intervals. The two derived NPZs are local study artifacts under the original model terms. No release artifact or serving code was changed.
