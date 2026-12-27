# R022 · Where the bar leads

```text
I want the player to distinguish a projected ending from a repeat or an
interior arrival, and a triple bar from a compound bar of equal length.
It knows the written bass, exact signature, position in the bar and
written endpoint. It can anticipate the next two bass events, without
seeing future playing. From the credited keyboard editions, learn whether
an upper part attacks again strictly inside this bass note. Include the
quiet opportunities. Compare duration, a downbeat flag, grouped meter
and distance to a structural close on independent work groups. If meter
or the close loses against its simpler rival on development or transfer,
retain the descriptors for inspection only. Show me the preparation,
approach, arrival and return on the same clock as the bass.
```

## Questions and rivals

* A moving line may leave more space at a final arrival than over the same bass returning to the beginning. The score's release and repeat marks describe formal placement. A long bass duration alone may explain more intervening notes.
* 3/4 and 6/8 have equal written lengths. Their simple and compound pulses imply different opportunities between bass attacks. Mere downbeat position or composer identity may account for the effect.
* A prepared suspension might continue over an arrival without a fresh attack. Counting onsets deliberately asks only about a new upper attack and says nothing about the value of sustained notes. Tie continuations, grace signs, other parts and historical authority are separate observations.

## Frozen comparison

Use the existing S01 DCML keyboard edition checksums and splits, treating the entire Handel set as one external work group. Keep Couperin's excluded item and Scarlatti numbers above 60 out. Equal collection, work-group, then event weights. These scores were used for earlier research. No independent confirmation beyond these collections is claimed. The endpoint must be an explicit occurrence in the score. A repeat that can either return or exit is ambiguous and is measured separately. No written onset can distinguish how a performer varied a second pass.

Take an unambiguous fresh bass on the lower staff, join ties in their own layer, and reject a lower replacement inside a held bass. Use only contiguous lower events to assign preparation and approach. For internal goals use explicit, singly annotated HC, PAC or IAC at a fresh bass. The known last lower event of a repeat or movement supplies a separate structural goal even without a cadence annotation. Preserve meter changes and breaks. Predict any fresh attack strictly inside the bass interval on the upper staff, excluding ties and grace marks. Keep the attacked endpoint out of this window.

Fit deterministic ridge logistic regressions with intercept, standardized training statistics and development-selected penalty from 0.0001, 0.001 or 0.01. Compare duration and bass motion alone, adding downbeat, adding meter grouping or close position separately, then both. The simple rival includes bar length in quarters. Test the 3/4 and 6/8 subset independently and displace meter and goal features within movement as controls. Report log loss, Brier loss, per-collection reversals, endpoint support and pre-ending loss. Require better development and test loss than the matching ablation and improvement on at least three of four external collections before considering a feature for future use. A predictive advantage does not authorize a change to sound in this round. All runtime descriptors are deterministic and expose uncertainty.
