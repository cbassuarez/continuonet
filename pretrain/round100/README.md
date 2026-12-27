# R100 · Printed rhythms on generated hands

[Plan](PLAN.md) · [Prefix extraction](hear100.py) · [Three contact windows](transfer.json)

On 144 ordinary air realizations from the R095 style panel, 2,880 completed pulses cover six meters. Each prediction uses only the completed upper prefix and printed bass. At a 60 ms grouping threshold the gated model scored 2.412 nats against 2.663 for affine history. A uniform forecast over eleven classes would score 2.398. Shifting the same-position observation by a pulse scored 2.391. This is a poor basis for transferring the numerical forecast straight into generation.

The byte model changed 13 top classes at 60 ms. Narrowing or widening the window to 35 or 90 ms changed this count to 12 or 14. The corresponding full-precision losses were 2.506 and 2.316. The grouping rule describes the observation. It does not move any played onset. This experiment led to [measured transfer](../round101/README.md).

Run `hear100.py` with repository Python and `-IB` after building R095's style panel and the R098 and R099 fits.
