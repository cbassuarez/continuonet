# R175 · Local keyboard pre-release

[R174 integration](../round174/README.md) · [Build and release procedure](../../release/README.md) · [Paired results](evaluation.json) · [Listening notes](study.md)

This is the compact listening copy of R174. The reader, training interface and no-feedback preview all use the archive pinned in [candidate.json](candidate.json). The public site and Hub have not been updated. Keep local listening judgments private and separate from the previous checkpoint.

## Rebuild

From the repository root with the archived parents available, use a fresh output directory for the lab and model. Verify each regenerated candidate against the corresponding tracked file.

~~~sh
py=.venv/bin/python
"$py" -IB pretrain/round174/build.py
cmp local/round174/candidate.json pretrain/round174/candidate.json
"$py" -IB release/build.py --parent 174 --version 175 --compact --out local/round175
cmp local/round175/candidate.json pretrain/round175/candidate.json
player=local/round175/player-537da23231fb
"$py" -IB pretrain/round175/verify.py "$player"
~~~

Follow the paired evaluation procedure in the release instructions with versions 174 and 175, seeds 71102 and 71107, and `pretrain/round175/study.md` as the study. The verifier checks the recorded evidence, the package, tenor path behavior and the model-card example. It does not repeat the browser tests.

## Observations at this checkpoint

- Full and compact readers agreed on all 156 catalogue requests. All played, including the organ Siciliana. The 28,770 contacts passed saved playback. The browser loaded 39 presets on the staged lab and played a cached preset offline.
- In a separate muted Chrome check, the integrated trainer scheduled all 1,300 keyboard calls for seven fixed performances. The saved copies matched at 5 ms precision. A further 160 calls in three continuous rounds matched with both joins intact. This verifies scheduling. Listening preference remains open.
- On the 218 requests played by both the previous keyboard audition and R175, the lowest key above the bass exceeded an octave at 2,065 and 380 of 2,932 harmonic positions respectively. Count the minimum pitch above each written bass during the first 240 ticks of the position, including held keys. This proxy can count a short embellishment as support and does not measure sustained voice identity. Across 12 fresh runs of one reported opening the count went from 10 to zero. One later position still exceeded an octave.
- This narrower register changes the available gestures. The 218 common readings went from 23,522 to 21,767 key contacts. Among 96 wave examples the number of one-direction runs of at least four notes went from 84 to 47. In 32 pickup tests, openings beyond an octave went from 10 to 11, even though the overall number of wide positions in those tests fell. An isolated two-hand check found six shared attacks across 49 examples. A changing-bass pickup may still retain the old grip after the physical checks.
- The 220 requests included 219 playable R175 results and one refusal. On the verified keys no rapid wide alternation met the six-attack detector. It examines single right-hand attack columns separated by 45–180 ms, excluding simultaneous attacks and shorter turns. A long gap can break the sequence.
- UI tests on disposable data verified five lasso judgments over two takes, including older visible ink, phone input, comment, replay, clearing and export. No actual listener judgments informed this release.
