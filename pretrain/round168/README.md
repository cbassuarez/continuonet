# Literal fifths on an unmarked third-degree bass

This is a source proposal for the main reader. R165, R167 and the site are unchanged. [PLAN](PLAN.md), [the reported example](DIAGNOSTIC.md) and [the selection record](SELECTION.md) cover intent, isolation and the controls. [Evidence](evidence.json) includes the parent checksums, independent results and full return witnesses. The reserved 1370000–1379999 range is used only for synthetic tests and diagnosis. No weights were fitted.

## What changes

The compact R165 parser reads an unmarked F in D minor as F A C. Its optional structural vocabulary can still propose F A D. The checked schedule confirms that the held D can entirely replace C. Written `53` already has a different guarantee from a bare F. A moving D on the way to C is legitimate in both.

For the owner’s numbered build, call `round168.stage168.stage(p,edit)` on the staging directory with the existing `round025.build.edit` function. The only payload file is [plain168.py](plain168.py). The two splices in [stage168.py](stage168.py) wrap the common reader and constrain the ordinary grip graph on a refused rehearsal. No new public option, UI field, figure encoding, model, or lower-hand shortcut is required. The owner sets the candidate name, pin and port separately.

| File | SHA256 |
|---|---|
| plain168.py | `c6b0a519ce7c15fd71688eebce7f8afd6708f80157a16c3279ee7d5822c1bb94` |
| stage168.py | `7b67cb4f702f7806f85e2f11f13fa34e6b8ad7457fb302ca93541155c79e79bc` |

The complete ordinary proposal is evaluated before returning it to playback. An unmarked major or minor triad on degree three with a perfect fifth may not give its fifth to a different structural pitch. A genuine sixth, leading-note shorthand, diminished chord, explicit interval, moving ornament or held preparation retains its previous treatment. A wrong grip in the unused preview alone cannot trigger a rewrite. A rejected reading costs a second solve on the same seed and incoming hand, with the same verification, worker budget and context. The conditional solve removes the offending pitches from every corresponding structural layer so subsequent revoicings inherit the restriction. It prefers keeping the neighbouring grips fixed, widening the search if the hand's obligations require it. If the second proposal is still wrong it must decline through the ordinary failure path. A correct first proposal returns untouched.

The outer rehearsal converts a new infeasible-path ValueError, a changed-seed result or a stale substitution to `reader.NoReading` with stage `literal168`. It propagates an existing NoReading and leaves unexpected assertions visible. The context resets even when the replay throws. An absent or unknown cut causes a full inspection, never a silent exclusion. An ordinary native join already rejects malformed user cuts. Its valid cut counts bass events, including any split figures attached to them. See [guards168.py](guards168.py) for synthetic failure and cut tests, with four malformed native joins.

## Test results

| Panel | Requests | Wrong structural sixth before → after | Sixth alone at least half the span before → after | Preserved MIDI | Actual right-hand attacks before → after |
|---|---:|---:|---:|---:|---:|
| Development | 128 | 23 → 0 | 19 → 0 | 105 | 5,230 → 5,275 |
| Fresh | 128 | 29 → 0 | 22 → 0 | 99 | 5,823 → 5,899 |
| Written controls | 96 | 0 → 0 | Expected sixths included | 96 | 3,683 → 3,683 |

Each main split contains eight original exercise families and sixteen variations per family, with different meters, keyboard instruments, articulation, schools, amounts and seeds. All 352 paired requests played. All scores passed bass, written-interval, counterpoint and physical rechecks in both arms. Each of the 204 unaffected main readings and all 96 explicit 5/3, 6, 6/3, 6–5, 4–3 and 5–6 controls retained its MIDI and fingers. Repaired performances can also change surrounding notes, rhythm, release and endings. The left-hand action lists changed on ten development and nineteen fresh readings. The written bass lists stayed fixed. An unmarked grip may still be reduced, and an ornament can occupy the voice that would have supplied the fifth. Fourteen development and sixteen fresh hosts have no sounded fifth after repair, down from 28 and 34. One fresh example has a 115 ms passing sixth without a fifth. No listening preference follows from these counts.

All six primary result files were byte-identical between sealed R165 and R167, each with and without the staged intervention. Each of the 352 paired requests kept its requested seed. Additional R167 register and sustain checks preserved the same 127 performances and one refusal on both sides. These include 4,643 contacts, 481 upper contact crossings over slot boundaries, 31 verified retained sevenths, 32 written sixths, four leading-note sixths supplied in C and 144 octave-rank attacks across six 8′+4′ registrations. Seed 1379123 over the D minor retained seventh failed the ordinary coverage check in both arms. This single-try refusal remains recorded.

The [mixed exercises](mixed168.py) put the correction and the written motion in the same reading. All 32 R167 pairs played, changing only the 12 with a substitution. Both arms verified 120 explicit intervals, 24 named sixths and eight retained sevenths. Each repaired grip stayed within the triad.

## Browser and staff

The captured browser made six R165 worker requests. All six replies reissued exactly, with no structural substitution in that sample. The first spin was 35434. The address seed 531607 describes the piece and character. It does not fix each Play seed. The actual `audio.js` scheduler and `take.js` notation helpers, run silently on the captured replies, matched the 337 captured sampler calls to within one trillionth of a second. Some calls are future scheduling. This is a transport check. The fourth column shows new attacks, so the C over F can be a tenuto from the preceding C while only A is freshly struck. The accidental and staff spelling code round-trips pitch. Existing letters and accidentals need no UI intervention.

The first six worker statements extend to sixteen with ten synthetic draws and no changes there. Eight fixed-seed statements also stay exact. One of eight stepped Studio-style draws changes. In a deliberate worker-range reproduction, [joins168.py](joins168.py) reuses the second captured spin as the fourth statement and continues through eight. The same 708940 gives a passing D on the second statement and a held D throughout the fourth F. The verified R165 and R167 proposals move from F4 A4 D5 to F4 A4 C5. C sounds for 1,667 of 1,789 ms and the two D passing notes total 321 ms over C, with zero D-only time. The other seven MIDI schedules stay exact.

Each complete concatenated hand passed, with 552 contacts before and 556 after. The bass roles, all left attacks, releases, fingers, pauses, promises and cuts match across all eight. On the changed statement, F2 stays on finger 2 at ticks 8640–10789 and the last D2 at 20160–23020. The right exit pitches stay F4 A4 D5 but the top finger changes from 4 to 3, with two small timing differences below. This also removes one required finger reassignment at the next entrance. These are verified keyboard changes, not a claim that the original human take used these spins.

In the controlled same-request reproduction at synthetic seed 1371015 the F lasts 1,746 ms. The old grip holds F4 A4 D5, with D sounding throughout and no C. The proposal selects F4 A4 C5. C sounds for 1,034 ms and D moves for 181 ms. Explicit `53` and explicit `6` on the same seed stay exact. This synthetic seed lies outside the ordinary browser draw range and is used by direct request only. In 432 screened first-grip proposals the completed reading kept the wrong sixth in 192 cases, 174 for at least half the bar without the fifth. Rehearsal changes exactly those 192 readings and removes all these structural substitutions. Eight hosts still omit the fifth. All 432 accept the original performance seed. This is an enriched diagnostic kept separate from fitting and selection.

## Reproduction

Run from the repository root in a new process per arm. The test overlay checks the R165 zip and all original sources. It places only three modified source files in `local/round168/overlay-165` before imports, with no write to the pinned player. The other local reports are ignored.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
for split in dev controls fresh
do
  for mode in base staged
  do
    .venv/bin/python -IB pretrain/round168/study168.py "$split" "$mode"
  done
done
for mode in base staged
do
  .venv/bin/python -IB pretrain/round168/diagnose168.py "$mode"
done
node --experimental-default-type=module pretrain/round168/staff168.mjs local/round168/responses-*.json
for mode in base staged
do
  for split in dev fresh controls
  do
    .venv/bin/python -IB pretrain/round168/study168.py "$split" "$mode" 167
  done
  .venv/bin/python -IB pretrain/round168/holds168.py 167 "$mode"
  .venv/bin/python -IB pretrain/round168/mixed168.py "$mode"
  for parent in 165 167
  do
    .venv/bin/python -IB pretrain/round168/joins168.py "$parent" "$mode"
  done
done
.venv/bin/python -IB pretrain/round168/guards168.py 167
.venv/bin/python -IB pretrain/round168/trace168.py
.venv/bin/python -IB pretrain/round168/diagnose168.py panel
.venv/bin/python -IB pretrain/round168/evidence168.py
```

Bridge tests require the checked sibling site tree. The browser regressions and aggregate evidence step require the private local capture. The exploratory dev modes are `raw`, `condition`, `literal`, `full` and `local`. The final source overlay reproduces the local dev arm exactly.
