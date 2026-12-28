# ContinuoNet R{ROUND}

A figured bass player for harpsichord and organ. Run from this directory using Python 3.14, NumPy 2.4.2 and assertions enabled. The browser uses the same entry point with a separate adapter for the score editor.

```python
import reader

take = reader.chains(text='C3*4 | F3*4 | G3*4 | C3*4', key='C', meter='4/4',
                     instrument='harpsichord', bpm=84, passes=1, seed=71102)
midi = reader.verified24(take)
events = reader.performance(take)
print(len(take['actions']), len(midi))
```

Use a new process for each independent worker. The physical checks require assertions. A request can raise `reader.NoReading`. The archive contains the inference code, weights, reference statistics, source ledgers and file hashes. Raw study exercises, local feedback, audio, the browser runtime and full training datasets are excluded. Only the reader above is the supported API.

## Sources and changes

Read SOURCES.md, MR06-SOURCES.md, ACoRD-LICENSE.txt, the edition and credit ledgers, and studies/repeats/tavern/LICENSE. ACoRD-derived models and adaptations retain CC BY-NC-SA 4.0. The separate TAVERN models retain CC BY-SA 4.0. The external score editions credited for evaluation retain their individual terms. The archive includes fitted pitch, timing and movement policies, constrained placement, hand verification and memory across returns. The source ledgers describe the adaptations and earlier versions. Historical instructions for private studies refer to earlier research packages. Their example CLI and scores are absent here.
