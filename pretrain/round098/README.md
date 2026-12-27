# R098 · Remembering a completed pulse

[Question and source rules](PLAN.md) · [Fit criteria](FIT.md) · [Edition audit](editions.json) · [R074 credits](../round074/credits.json)

A pulse describes a silence, a sounding continuation, a delayed entry or one of several attack groupings. The prediction also asks about a previous hold, chordal attack, retake, overlap and open end. The model sees the printed lower staff, meter and position, the last two completed upper pulses, the previous bar at this position and an evolving recurrent state. No attack is moved. A short bar, new meter or broken sequence resets the memory. This is a texture forecast. It has no direct labels for a dance, an instrument or a concert tempo.

The [68 fit editions](fit.json) represent 60 work groups, 19,548 pulse opportunities and 146 intact sequences. The two validation panels contain 4,983 pulses across 20 groups and 1,044 across ten composer-separated groups. These are further uses of screened local holdings. They do not add that many new works to the project inventory.

| Model | Parameters | Work loss | Composer loss |
|---|---:|---:|---:|
| Position | 192 | 1.843 | 2.195 |
| Position and bass | 384 | 1.843 | 2.294 |
| Add previous upper pulse | 640 | 1.347 | 2.066 |
| Add further history | 1,152 | 1.179 | 1.997 |
| Gated state, 12 units | 3,360 | 1.128 | 1.823 |
| Gated state, 32 units | 8,320 | 1.064 | 1.834 |

[Selection](selection.json) used mean group log loss in nats, lower is better. Another seed gave 1.112 and 1.869. Training on extra sustained-bass cases helped that subset but worsened mean calibration. The [locked model](lock.json) retained the earlier fit. The [separate nine-edition check](transfer.json) gave 1.390 on eight groups and 1.525 on the four stricter groups. Resetting memory gave 1.667 in the latter. A small shift of the previous bar was a weaker test at 1.547.

The [analytic derivative check](gradients.json) compares 3,360 derivatives with central differences on a small problem under complete and truncated recurrence. The training window is 24 pulses with the real state carried across the boundary. [Low precision tests](../round099/README.md) and [performed transfer](../round101/README.md) are separate from selection.

To reproduce from the original screened holdings use the repository Python with `-IB` and one numerical thread. In this directory run `editions98.py`, `observe98.py fit work composer check`, `check98.py`, `train98.py`, `lock98.py`, then `transfer98.py`. Keep the earlier manifests and temporary fit files. Short numerical reports and hashes live here. Anonymous pulse features and parameter trials stay local.
