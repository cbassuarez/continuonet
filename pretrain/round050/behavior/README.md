# Ordinary Play and the dance name in R049

**At matched settings, all 32 pairs produced identical MIDI, key assignments, registration and tempo.** This held through the site's configuration and checkpoint bridge, again when passing the style name directly to the ordinary reader, and again with every beat fixed. All 256 native performances passed the physical checks and the whole-reading judge. There were no retries. The panel has eight original bass designs, so the two keyboards and repeated statements are paired observations.

## What reaches the reader

The [lock](lock.json) pins the [plan](PLAN.md), [eight scores](panel.json), transport sources and R049 archive. The scores are distinct from R033 under transposition. Each is four bars, played twice followed by a tonic finish. The four minor lines include the 763 approach and both V and v across lines. All requests fit the checkpoint's counted whole-score limit. The same fixed piece seed and playback seed are used on both sides of each comparison. Live Play can use a fresh seed.

[Wire data](wire.json) come from the actual local note and character modules and the pure configuration function, evaluated in Node. [Transport records](transport.json) include the native bridge's captured reader arguments, returned schedule hash, direct style argument, effective placement style and both verified MIDI digests per case. Only the matched-settings jobs were played. Other settings below compare dispatched input, not generated notes.

| Difference in the two job inputs | 3/4 chaconne and passacaille | 6/8 sicilienne and gigue |
|---|---:|---:|
| Genre chosen, remaining settings automatic | 8 tempo alone, 8 tempo and other fields | 16 tempo and ornament amount |
| Additionally set 80 bpm | 8 identical, 8 change school with possible timing or amount changes | 12 identical, 4 change amount |
| Also fix mixed school, full amount, micro and key closing | 16 identical | 16 identical |

The site computes the genre but omits its name from the player job. The worker's Python bridge consequently sees unspecified style. At matched settings, forwarding a style directly produced the same MIDI as the actual bridge on 62 of 64 calls. The two differences were the same C minor harpsichord score in 6/8, index 4. Both named versions changed its clock and fingering together, yet remained identical to each other.

### Source map at the lock

All site paths below are relative to the sibling checkout's public/labs/continuonet. This was source inspection and native execution, without UI, server, browser audio or WebAssembly testing.

* character.js lines 12, 17, 21 and 26 define the keys and localized labels. Lines 109–134 choose school, clock and amount. The UI keys are chaconne (also ciaccona, chacona), passacaille (passacaglia, pasacalle), sicilienne (siciliana) and gigue (giga). Sicilienne is manually chosen.
* script.js lines 258–270 serialize school, tempo, amount, timing and closing but drop genre. The ordinary job is built at lines 912–917. players.js line 55 posts the config. worker.js line 61 invokes bridge.realize. bridge.py lines 85–100 convert school and amount to right-hand options and call reader.chains, forwarding any other config fields.
* dev/serve.py lines 218–229 enable whole readings and the R029 transport. The trial-only genre hook at 242–248 is conditional on R022. dev/sequence.py lines 18–23 retain the config while adding projection. Lines 62–68 spread the same configuration into later requests and add continuation when needed. Only whole jobs were executed here.
* In the R049 archive, reader.py lines 65–68 select the ordinary placement prior with priority.dance. priority.py lines 17–24 map passacaille to unspecified. positions.json has no passacaille coefficients. legacy06.py lines 175–177 do not accept that raw name. priority_runtime.py lines 49–81 center the eligible rank and ornament scores on peers of the same length, then apply a bounded tilt in the continuo school.
* r033/music33.py lines 11–18 require the separate upper study option. r033/pulse33.py lines 5–13 recognize the four internal keys in the supported meters, plus ciaccona, ciacona, chacone, passacaglia, passacalio, siciliano, siciliana, siciliene, giga and jig. They omit the Spanish chacona and pasacalle. Forwarding internal genre keys avoids localized spelling loss.

## What changed at a fixed clock

[Case ledger](cases.csv) and [measurements](results.json) use MIDI ticks verified against the native assignments and actions. The nominal clock asks for 80 bpm and allows performance timing. The strict control follows the R033 replay by setting clock33 to 750,000 μs per quarter and verifying every tempo entry. Within each comparison the meter, bass, seed, instrument, school, ornament amount and ending are identical.

| Route | Different 3/4 MIDI pairs | Different 6/8 MIDI pairs |
|---|---:|---:|
| Matched site configuration, native checkpoint bridge | 0/16 | 0/16 |
| Ordinary style argument, nominal tempo | 0/16 | 0/16 |
| Ordinary style argument, exact tempo | 0/16 | 0/16 |
| Explicit R033 upper dance study, exact tempo | 2/16 | 7/16 |

No within-pair differences were tempo alone. In the separate diagnostic, the 3/4 changes were the same D minor line on both keyboards, with changes to both statements and to one left hand. In 6/8 seven first statements and five returns changed across four lines. Five changed the left hand. Neither meter's label changes altered the separate finishing chord's contacts or registration. Counting one correct guess per identical pair and two per distinguishable pair gives an upper bound of 50% for the ordinary route and 56.25% and 71.875% for the diagnostic, even with perfect knowledge of every distinct performance. These bounds do not measure listener performance.

At exact tempo every group of 16 performances retained its 16 complete seventh joins. For each name, 11/16 joins in 3/4 and 12/16 in 6/8 had both full grips sounding for ≥80 ms around a continuous root. The nominal route had 14/16 for each name. Exact-clock ordinary performances shared about 26% of upper attack positions between statements in 3/4 and 25% in 6/8, measured as mean intersection divided by union after rounding to a twelfth of a quarter. Ornament sites refer to right-hand actions other than place, spread and resolution.

## Integration implications

The [additional comparison](conditions.json) is post hoc. Switching from fixed ordinary to the entire R033 study on the same name changed right-hand body contacts in 58/64 calls, left-hand contacts in 46, actual bass contacts in 45 and finishing upper contacts in 24. First statements lost 90–94 right-hand attacks per 16 calls, against 2–15 on returns. This broad effect cannot be attributed to the labels alone. In particular, the upper option bypasses the ordinary classification at r043/rehearse43.py lines 8–13, memory gate at r042/memory42.py line 255 and return40 step at reader.py lines 128–130.

A second diagnostic counts pulses with exactly two distinct upper attack times, one exactly at the beat. With no grid rounding the second attack landed at half the 3/4 pulse in 3/43 opportunities per ordinary name and 7/43 versus 7/39 in the explicit study. It landed at two thirds of the 6/8 pulse in 0/28 opportunities per ordinary name and 4/22 sicilienne versus 0/18 gigue in the study. Full counts also retain denser pulses. This is sparse evidence for placement, with different denominators after changing policy.

A targeted next step is to forward the internal genre as style at configuration time for a versioned checkpoint, preserve the ordinary planning path and confirm the effective name on each request. Retain a separate neutral placement fallback where no title coefficients exist. A future timing intervention could be tested on already fresh, uncommitted contacts against the exact ordinary reading, with the existing hand, held notes, registration, tempo, returns and cadential guarantees intact. The present panel does not establish a preferred rhythm.

## Subsequent checkpoint adapter check

After this baseline was frozen, the local development adapter gained a [seven-line insertion](serve-insertion.txt) guarded by the presence of r050/style50.py. The preserved R049 adapter is local/round050/behavior/serve-before.py. Its SHA-256 is 613e1672cd736cffbb75168e0964ebe0629501a2964de04dd43f350512c6e48a. The next snapshot's SHA-256 is 54cb0264e1db8e630dd48f85395902655d331528e67f341eed63976380f8d576. Removing exactly the seven lines reconstructs the baseline byte for byte. The R049 archive has no such marker, so its configuration stays unchanged.

A [separate source check](insertion.json) applied the two literal edits to the configuration function after the existing transport transformation. All 192 serialized jobs across the three setting profiles gained only the expected style field. This check did not run R050, a server or a browser. To inspect the actual checkout delta locally, compare the archived file with dev/serve.py using diff -u. The reproduction uses the archived adapter hash and the unmodified live sequence.py. Without the local snapshot it can recover the pinned R049 source from the exact R050 insertion.

## Reproduce

Use the pinned R049 archive, its unpacked directory and matching local site sources. No server is needed. CONTINUONET_SITE may point to the lab directory.

```sh
d=pretrain/round050/behavior
.venv/bin/python -IB "$d/freeze50.py"
.venv/bin/python -IB "$d/run.py"
.venv/bin/python -IB "$d/compare.py"
.venv/bin/python -IB "$d/conditions.py"
.venv/bin/python -IB "$d/check_insertion.py"
```

The native runner uses two separate single-thread processes. Full records remain under local/round050/behavior/records.json. The source pins ensure an updated site or adapter cannot silently overwrite this baseline.
