# R074 · How many independent editions survived?

[Source ledger](credits.json) · [Inclusion rules](PLAN.md) · [Partitions](SPLIT.md) · [Deduplication](harvest.json) · [Vocal study](../round076/README.md)

The local PDMX table contains 254,077 records. Of 222,820 passing the initial terms filter, 6,600 were catalogue, title, instrument or earlier-edition leads. The [part survey](survey.json) checked the source and license fields before the score inspection. This is a search inventory. An instrument code can describe an incidental or arranged part.

Of 108 individually listed editions, 97 passed the timing and layout checks. The [harvest](harvest74.py) compares the normalized timing and intervals of 17 consecutive attacks against the earlier keyboard bank and the new editions. Earlier bars, shared movements, sister editions, three-staff organ writing and uncertain identifications are kept separate. An edition, a work family and a press have different denominators.

| Partition | Editions | Families | Bars |
|---|---:|---:|---:|
| New keyboard | 9 | 8 | 493 |
| Earlier keyboard bars | 3 | 3 | 247 |
| Reserved keyboard | 36 | 24 | 2,524 |
| Reserved pedal | 10 | 9 | 1,258 |
| New paired parts | 20 | 20 | 976 |
| Reserved paired parts | 19 | 19 | 1,342 |

The nine new keyboard editions contain 3,738 upper and 2,084 lower attacks. The staff identifies where the notes are written. It cannot say by itself which hand took a part, whether a finger substituted, or how fast a written trill unfolded. Eighteen of the new paired editions have a singer. The two instrumental parts are separate in [R076](../round076/results.json).

## Reader checks

The [reader](score74.py) uses a common integer resolution, follows the cursor through multiple voices, records pickups, keeps grace notes separate and leaves repeats folded. A tied note crossing a change of voice needs matching pitch, staff and time with an unambiguous source. The [tests](test_score.py) include independent part alignment, omitted time, transposition, malformed chords, mismatched ties and multiple resolutions. Run `.venv/bin/python -IB pretrain/round074/test_score.py` from the project root.

The search yielded substantially less new keyboard evidence than the catalogue implied. This round adds no weights, audio or independent performance examples. Retain the exclusion of both listening references.
