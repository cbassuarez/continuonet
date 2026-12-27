# R059 · The second strike inside a pulse

**Keep title out of this timing choice.** Once the upper staff attacks at the pulse start and again inside it, does the first new strike fall at or after the midpoint? The title improved the average chaconne and gigue prediction but worsened both passacailles and both siciliennes. Conditioning on the written lower part did little consistently. The evidence concerns written subdivisions. It supplies no timing jitter, performance delay, or reason to add an attack.

[Locked plan](PLAN.md) · [R056 editions and credits](../../round056/dance/editions.json) · [Aggregate counts and tests](results.json) · [Historical motivation](../../round050/history/README.md)

Of 3,434 bars in 39 previously screened movement selections, 3,251 were complete and clear. Of 8,835 quarter or dotted-quarter pulses, 1,616 had no fresh upper attack at the start, 2,111 had only that start, and 5,108 had at least one further attack. A strike may use a different key or voice. Simultaneous attacks count once. Tied continuations do not count.

## Primary keyboard comparison

Match exact meter, beat position, and first internal lower onset (absent, early, or at/after halfway). Withhold composer in 3/4, movement in the single 6/8 attribution group. Require both labels in each training cell. The counts below are raw. The scores weight movements equally within composer and composers equally per title. Lower loss is better. Pooled balances titles, neutral ignores labels, and beat omits lower timing from neutral. The [fixed estimator](../../round056/dance/evaluate.py) also compares the opposite title and the average of both predictions to cancel title with equal smoothing.

| Dance | At/after half / scored / eligible | Pooled | Title | Opposite | Neutral | Beat | Brier pooled → title |
|---|---:|---:|---:|---:|---:|---:|---:|
| Chaconne | 592 / 859 / 859 | .601 | .568 | .649 | .578 | .577 | .205 → .188 |
| Passacaille | 140 / 323 / 334 | .796 | 1.049 | .721 | .662 | .696 | .290 → .371 |
| Sicilienne | 29 / 112 / 136 | .647 | .893 | .577 | .540 | .528 | .227 → .321 |
| Gigue | 98 / 1115 / 1115 | .352 | .303 | .345 | .342 | .340 | .097 → .080 |

The held lower-key subset also worsened passacaille (.850 → 1.133), with only six scored sicilienne pulses. Here a single written note spans the pulse with no lower restrike. This conservative check omits ties split within a pulse. Keeping exact paired bar onset grids once per movement left passacaille .697 → .882 and sicilienne .555 → .669. Of scoreable whole-work title assignments, 19/20 in 3/4 and 21/21 in 6/8 matched or exceeded the observed pooled gain. Support varies, so these ranks are descriptive. Matching roles left no triple comparison and no scored sicilienne. Excluding shared uploaders left zero scored gigues. No lane passed all preregistered checks.

The keyboard beat-only predictor tested on other first parts with composer and uploader held out favored the opposite title for the sole triple passacaille (.327 vs .397). In 6/8 the title worsened both gigue (.605 → .641) and sicilienne (1.232 → 1.341). Fitting within the other first parts helped both 6/8 labels but again hurt sicilienne in 12/8. The contrast depends on role, source and meter.

## If exactly two strikes are already intended

* In 3/4 keyboard writing the second strike was exactly halfway in 376/499 chaconne and 82/87 passacaille pulses. Altogether 579/586 fell at or after half. Later alternatives occur, especially in the chaconnes.
* In 6/8 keyboard writing it fell at two-thirds in 70/82 gigue and 3/6 sicilienne pulses. The six sicilienne decisions provide no two-sided matched held score. Independent first parts had 101/101 and 54/54 respectively at two-thirds. These counts support testing a **shared** two-strike subdivision at two-thirds without inferring how the time between neighboring keys of a roll should vary. Density and role matter. Only 88 of 1,251 moving 6/8 keyboard pulses had exactly two strikes.

From the project root, run `.venv/bin/python -IB pretrain/round059/dance/count.py` then `.venv/bin/python -IB pretrain/round059/dance/test.py`. Uses the existing local licensed score archive, indices and R056 estimator dependencies. Local output is confined to aggregate counts and per-work scores under `local/round059/dance/`. No music, reader changes or listening results are included.
