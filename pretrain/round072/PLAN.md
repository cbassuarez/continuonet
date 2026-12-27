# A gesture can outlive contact with the key

**Playing instruction.** Let the hand leave a chord. Remember how the upper voice answered the bass even after a new hand position has made the old fingering irrelevant. Hear a tiny lift between statements as a breath. Do not turn it into extra written time or carry a finger across it.

## Reproduction on the R071 reader

Commit A and B from the displaced-ground study (8 attacks, seed 7318004). Commit C and D (8 more, seed 752000). The second state holds 16 printed bass entries, one retained block starting at zero and only eight earlier attacks for the phrase observer. Resolving how to join two chords requires only a short physical trace. Recognizing the first statement requires more. [The boundary probe](../round071/hand/boundary.json) also found three untyped fields in a re-sealed observation.

## Implementation contract

Use the same score, timing, pulse predictor and sealed hand. Leave pruning and finger checks alone. Store the lost part of the last 16 eligible written entries as integer intervals for the upper keys and actual bass onsets. Keep only committed events. Align them in score time, ignoring the millisecond pause in the performance clock. Preserve overlaps at the left edge, order and multiplicity. Never make temporal gaps mean silence. Break the run if the signature, beat, an unknown observation, a split figure, a missing bass attack or a short bar makes the alignment uncertain. If the state predates this addition, use only its verified physical reach.

No second return path and no new player argument. Validate memory against measured history on input, bind it into the same checked hand on output. Neither future choices nor notes discarded beyond a cut may enter it. Verify the previous one- and two-stage cases identically, including fixed and variable tempo and both instruments. Construct three-stage pairs differing only in a far gesture. Independently reconstruct them from pressed keys and include a multi-step check of eviction. Track state size and test corrupted or partial envelopes. Require a different signed pulse response at 16 with identical recent contacts, bass, pressure on held keys, intended resolutions and closure. Distinguish an available response from an invitation that crossed all physical gates.
