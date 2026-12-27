# R022 • Frozen inference replay

```text
I want to know whether eight-bit inference with the actual R022
cadence weights changes anything a player could hear on the prescribed
major and minor examples. Preserve the complete bass, seed, timing
options, placement controls, native validators and candidate bank.
Report both probability drift and divergence of the final note stream.
Hold this experiment on any broken validation or loss of either accepted
change. No substitution of a scaled-study surrogate network.
```

Run exactly the 33 engineering cases in the frozen cadence playback bank, including the two accepted changes, a transposition, the 3.12 study, repetition, explicit interior requests, ordinary passage and tonic controls. These cases have already been seen. No external corpus, training, model selection or score-test evaluation. Use the built native package with its intact digest and the identical adapted checkpoint as the main R022 UI. Run original float64, float32 cast, eight-bit weights, and eight-bit weights and activations with int32 accumulation. Preserve feature extraction, cadence rules, and every other parameter. Reuse the previously frozen quantizer. Apply its output inside the isolated worker in memory only. No edits to packaged files. Use the same seed per case in all four arms.

For every arm compare actual pitch, onset, release, hand, registered octave, written bass, instrument and tempo map, effective MIDI digest and inferred sample scheduling inputs against the float64 reference. Record the actual offered model distributions separately from static descriptive scores. Record changes in the menu of proposals, sampled decisions, proposed MIDI before postflight and final applied MIDI after all checks. Report all failures. Absence of a mismatch in this small bank would support broader stress testing, without granting promotion or a perceptual equivalence claim.
