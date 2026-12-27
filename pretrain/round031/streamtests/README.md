# Streaming left-hand turn

R030 reported 14 applications whose three required contacts did not survive. R031 a3989ae6308c reduced that count to zero. These 25 adversarial checks repeat one original C study, seed 813, with fixed variations in routing and retention. They measure the scheduled notes. They do not estimate a population failure rate, assess the music by ear, or run browser playback.

| Case | Checks | R030 aaf652a923e2 | R031 a3989ae6308c |
|---|---:|---|---|
| All three contacts retained | 10 | Applied | Same 10 applied |
| Two bass entries retained, target excluded | 4 | Claimed | Declined, discarded preview |
| Target silenced | 4 | Claimed | Declined, lost scheduled contact |
| Part removed or edited by one tick | 6 | Claimed | Declined, lost scheduled contact |
| Organ guard | 1 | Declined | Declined |

Each of the 15 candidate declines exactly preserved its corresponding plain MIDI bytes by hash, actions, fingering, registration, projected schedule including velocities, and retained continuation object. All 25 plain continuation digests and all 10 successful result rows matched across versions. Under the synthetic written-bass-only projection, R030 left D3 shortened to 84 ticks. R031 restored the full 718 ticks. The site's solo instruction removes upper voices and correctly preserves the left-hand ornament on both versions.

The turn begins on bass index 2 at tick 2880. It requires left fingers 3, 4, 3 on D3, C3, D3 at exact intervals [2880,2964), [2977,3045), [3064,3598). A cut after two bass entries is at tick 2880. A cut after three is at 3840. The uncontinued control also checks the other 31 assignments. The probe verifies MIDI and retained-state physical checks, projects the contacts independently, and compares their pitch and time with the committed schedule. Maximum error was below 1e-15 seconds. The JSON field `heard` means all three exact contacts were scheduled. Four checks run through the local generated Python bridge with a single attempt.

Run in separate processes from the repository root. The adjacent site checkout supplies `public/labs/continuonet/bridge.py`. Set `CONTINUONET_SITE` to override its root.

```sh
.venv/bin/python -IB pretrain/round031/streamtests/probe.py
.venv/bin/python -IB pretrain/round031/streamtests/probe.py local/round031/player-a3989ae6308c
```

The first command reproduces and checks the exact R030 failure set. Add `--strict` to make those failures fatal. Any other archive must have zero false applications and preserve all controls. Each run records the manifest, bridge, probe and plan hashes in the checkpoint-specific JSON.
