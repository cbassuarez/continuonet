# R090 · A held key in a longer phrase

[Plan](PLAN.md) · [Fixed input list](inputs.json) · [Report](results.json) · [Hear the hand in R089](../round089/README.md)

All three readers played all 160 requests. Each had 64 paired draws for the major and minor arrivals and 32 controls with common tones. Sixteen pairs repeated. Counts below refer to occurrences, so they include both passes of those pairs. The four keys, four meters, four styles and instrument assignments test transfer to these phrases. They do not establish a style preference or an effect of the third.

| Reader | Clear on all tests | Upper doubling | Rising step | Bass and support | Correct third sounded |
|---|---:|---:|---:|---:|---:|
| R079 | 44 | 116 | 155 | 160 | 160 |
| R085 | 145 | 15 | 157 | 160 | 160 |
| R089 | 146 | 14 | 158 | 160 | 160 |

The joint test requires the specified bass on time, simultaneous third and sixth with it for at least the smaller of 80 ms and a fifth of the preparation, no unwanted upper doubling, an exact step up to the arrival and the correct third without a contradictory one. One arrival in each version has a neighbor sounding at the fixed snapshot. Its correct third starts on time, sounds for 166 ms and comes back at 280 ms. [Evidence](evidence90.py) is computed from final contacts and the performance clock.

R089 gained 102 complete results over R079 with no complete losses. Both modes improved together in 46 paired occurrences. Eight improved only in major and two only in minor. The other 24 were unchanged on this test. The new counts are 40 of 40 in F♯ minor, 36 in C♯ minor, 37 in B♭ minor and 33 in E♭ minor. Both remaining step failures share an E♭ minor draw. Six approaches lost marked motion and four gained it.

There were 1,216 upper keys held across a boundary in R089, counting a key once per crossing. Of these, 146 were struck again in that slot, 71 across barlines. The 200 subsequent presses allowed at least 85 ms to reset and 161 ms between attacks of the same key. Seven of 28 explicitly planned returns moved during final timing. Relative to R085, 26 readings changed, 24 changed tempo and nine changed some aspect of the lower hand. All written bass lines survived. One changed reading had no new carried-key return. These are limits on attributing every change to a single gesture.

Use the same pinned local archives. A subsequent fix developed on these cases must count this as development material.

~~~sh
D=pretrain/round090
Y=.venv/bin/python
$Y -IB "$D/inputs90.py"
for v in 079 085 089
do
  $Y -IB "$D/capture90.py" "$v"
done
$Y -IB "$D/analyze90.py"
~~~
