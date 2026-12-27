# Vary the fingers that return

R126 is the first trial after R125. The earlier player could keep a long harpsichord chord in sound and slip into an endless cycle of the same three keys. A new proposal can let one key return, take two together, brush across a pair or answer the first key a little later. The hand keeps support through each lift. Earlier sounding keys inform the choice on a return. The code uses elapsed time, upper key decay and the room before the next gesture. It does not add harmonic changes to a stationary bass.

The existing R108 byte weights, read through R110, get a limited vote on the placement of a group within a pulse already selected for activity. The projection replaces the old held note with its proposed lifts before computing what the player has heard. Withdrawing the vote in observe126.py keeps the proposals and the rest of the reader available. This tests influence on performance. It doesn't measure the quality of a musician's choice of timing. No new recordings or fitted weights enter this round.

## How to read the tests

- The two bass phrases use four original seeds and two further draws of twelve seeds each. The later draw was set aside for R128. A different draw on one score is still the same score.
- The meter panel has seven signatures, two speeds and two levels. The long dominant covers three written lengths and five speeds at two levels. The main timing study therefore has 340 readings per condition.
- Each repetition count scans overlapping windows of single attacks. ABCABC requires three distinct pitches in the first three positions. Together attacks stop a run. The second count groups everything within 60 ms of the first attack. A different number of eligible windows changes the denominator.
- Time below the dry sample threshold estimates the sum of uncovered intervals, clipped by releases. It is neither room silence nor a listening result. The off-grip count covers every upper attack in the window, including independent gestures. The renewed keys themselves are traced to the recorded lifts and supporting hand.

One later rise changed five of the probabilities as reconstructed from the issued notes. See [R127](../round127/README.md) for the correction and [R128](../round128/README.md) for the paired results and replay commands.
