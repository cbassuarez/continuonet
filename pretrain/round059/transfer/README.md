# R058 at fixed tempo on eight new grounds

**The dance title alone changed none of 32 pairs.** Every keyed attack, release, finger and transfer in both hands matched within each pair. The 64 ordinary calls kept the same registration and 80 quarter notes per minute. No separate dance study was requested.

[Plan](PLAN.md) · [Eight original lines](panel.json) · [Interval screen](frozen.json) · [Results](player-19c3d6059941.json)

Each title below has 16 readings. Count interior pulses in the first eight bars, excluding the tonic finish. A fresh attack exactly on the pulse takes priority over a key already held. A nearby attack or release means one or more within 60 ms either side. Duty measures the share of elapsed time with at least one key of that hand down.

| Each title | Hand | Attack | Held only | Silent | Nearby attack | Nearby release | Duty |
|---|---|---:|---:|---:|---:|---:|---:|
| Chaconne or passacaille | Right | 83 | 161 | 12 | 141 | 150 | 98.72% |
| Chaconne or passacaille | Left | 68 | 181 | 7 | 68 | 58 | 92.85% |
| Sicilienne or gigue | Right | 66 | 57 | 5 | 85 | 73 | 98.92% |
| Sicilienne or gigue | Left | 64 | 64 | 0 | 64 | 37 | 92.44% |

No right-hand silence at a sampled pulse occurred away from a fresh written bass. The separate closing bars had 98.87% right-hand duty and 98.99% left in each title. The results separate pulse positions with a new bass from those without. Comparing raw counts across meters confounds the number of interior pulses per bar and the incidence of fresh bass attacks.

All 112 directed motions, 426 prior entries and 32 written seventh crossings sounded. Only 20 crossings retained ≥80 ms of full harmony on both sides with the particular crossing key. All 12 shorter cases belong to second statements. On line 6 in 6/8 the complete A♭2 grip sounds briefly with the initial G4, then C4 or F4 releases before G4 returns at tick 21352. Overlap with the returning G4 is zero. On line 7 the common D5 stays held, with only 37.5 ms of full upper and lower support on the approach. The written thirds still sound.

The notation screen excluded familiar draft shapes before any player calls. All eight final pitch interval sequences are distinct even as contiguous runs in 274 earlier shapes through R057, ignoring octave and transposition. The paired settings reuse those designs. This is a controlled native baseline with no recordings or listener inference.

## Reproduce

Run from the repository root. The script verifies the unpacked seal and keeps the full decoded hand records privately under local/round059/transfer. The baseline and freeze commands check existing results before writing.

~~~sh
d=pretrain/round059/transfer
.venv/bin/python -IB "$d/freeze59.py"
.venv/bin/python -IB "$d/play59.py"
.venv/bin/python -IB "$d/measure59.py"
~~~

## R059 repeat at the same clock

The [free timing build](player-eb77261b36e2.json) also played all 64 requests. The 32 title pairs remained identical. Compared with R058, 32 of the 64 performances changed MIDI, eight changed voicings and 18 changed at least one previously planned destination. All 410 current destinations, 112 directed motions and 32 seventh crossings sounded. Complete support on both sides for 80 ms rose from 20 to 24. The earlier support duration up to 80 ms was preserved in every case. Registration, clock and bass attack ticks held. These changes come from rerunning the player, including the consequences of changed earlier playing.

~~~sh
d=pretrain/round059/transfer
.venv/bin/python -IB "$d/play59.py" local/round059/player-eb77261b36e2 165370a8911a3060c3e9a500154317c185edb877d565ed173841fb3798d4f515
.venv/bin/python -IB "$d/measure59.py" player-eb77261b36e2
~~~
