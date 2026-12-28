# Preparing a suspension on the return of B

The [fresh viol panel](../../pretrain/instrument_practice/SLUR.md) exposed a failed repeat in the Sarabanda. Its second strain begins on E, then A with a written ninth resolving to the octave. The player needs to prepare B over E, hold it as the bass moves to A, then let it descend to A. At seed 71128 the player could find the notes in the first statement. It declined the repeat before the viol received any notes.

## Diagnosis

A and A used section seeds 71128 and 79047. B used 86966. The ordinary guide for the next B at 94885 introduced parallels. The existing near and thin choices were allowed to change the first two grips. That placed the resolution just outside their reach. Of nine possible starting grips seven could follow the previous hand. Holding the third grip fixed left 35 candidate paths. Twenty-eight lost the B to A motion in one voice, and seven lacked preparation. Four also had parallel motion. The same refusal occurred on all four section attempts through 94888. Increasing the preceding preview to three, four or five bass events did not fix it.

The same error occurred on the stock R120 reader with just the sectional adapter and on both sides of the bowing change. The unsectioned 82-event input could play, but lost the independent return histories. The shared reader owner received the [exact native request](../../local/instrument_practice/bow_slur/request.json), including the prior hand, and the [bounded test](suspension_case.py).

## Local proposal

[The entrance study](suspension.py) runs inside the same reader lock. A successful layout returns immediately. When the entrance search fails and the second and third grips belong to one bass event with a directed resolution, visit alternative third grips in order of distance from the original. Require an edge to the original fourth grip when present. Rerun the native two-grip search against that candidate. All entrance, preparation, resolution, counterpoint, physical hand and end-of-section checks remain in force. A failed attempt restores the original guide. No emitted note is edited.

The guide search found 3, 3, 2 and 3 valid paths out of 210 candidates at the four seeds. At 94885 it selected B4–E5–G♯5, B4–C♯5–E5, A4–C♯5–A5 and returned to the original fourth guide. The normal realization could subsequently revoice the other parts. The final finger assignments retained the preparation and resolution at all four seeds. At 94885 finger 2 holds B4 from tick 0 through tick 3840. Finger 1 takes A4 at 3840. The join uses 48 ms. The next three seeds needed no pause. Within the wider search the original section seed now succeeds.

The recovered 71128 schedule has 422 harpsichord contacts, 387 organ contacts and 128 bass viol contacts. The A, A and first B requests, responses and hand histories all matched the old prefix. The bass viol receives the keyboard proposal and chooses its own feasible string contacts. The keyboard suspension is not a requirement to play B4 on the viol.

## When to try the extra grip

The [first experiment](../../local/instrument_practice/bow_slur/suspension_forms.json) widened the search at the first failed near approach. Forty-nine of the 50 previously successful fresh readings remained identical. Alongside the recovered reading, the 71107 Sarabanda accepted the final B at 94864 instead of retrying until 94867. An additional 71102 check found the same effect on the first B, which accepted 86940 instead of 86943. Its return used 94859 instead of 94860. The bass viol changed from 142 to 144 contacts, the harpsichord from 423 to 574 and the organ from 388 to 429. Each was valid, but the difference could be substantial.

The current [practice adapter](preview.py) gives the ordinary reader all its usual tries. Only if it reports an unsuccessful continued hand does the adapter try the same request from the exact incoming state with the extended search. If this also fails, the original diagnostic is returned. The [regression](suspension_retry.py) checks the complete outputs on all three instruments at 71102 and 71107 and compares both the notes and the fingerprints of the previously successful fresh readings. The earlier intervention remains available with `CONTINUONET_ENTRANCE=1`. The current trial uses `2`.

The [final comparison](../../local/instrument_practice/bow_slur/retry.json) retained all 50 previous schedules and recovered the missing one, for 51 of 51 completed bass viol readings. The complete responses for all three instruments at 71102 and 71107 stayed identical. The recovered 71128 output matched the early proposal on all three instruments. Exhausting the ordinary attempts first costs extra time on a failed continuation.

## Hear the return

In the [harpsichord excerpt](../../local/instrument_practice/bow_slur/join-harpsichord.wav) the second B strain starts at 4.96 seconds. The right hand prepares B4 and releases it to A4 at 7.76. In the [organ excerpt](../../local/instrument_practice/bow_slur/join-organ.wav) the same motion is easier to follow because the pipe holds its level. It starts at 4.87 and resolves at 7.68. In the [viol excerpt](../../local/instrument_practice/bow_slur/join-viol.wav) listen for a double stop after the bow turns on the long A. The low A then returns alone an octave higher. Each excerpt uses the verified native schedule rendered through the mounted instrument and room, with a short fade at the edges and no leveling.

[Open the complete Sarabanda on the bass viol](http://127.0.0.1:8856/labs/continuonet/?seed=71128#k=A&m=3%2F2&n=1&s=71128&b=G%233%3A6*1+F%233*1+G%233*1+E3*1+A3*1+A2*1+%7C+E3*1+D%233*1+E3*1+F%233*1+G%233*1+E3*1+%7C+F%233%3A7*2+B2%3A7%233*4+%7C+E3*6+%7C+A3%3A9-8*4+C%234%3A6*2+%7C+B3%3A7%233*4+E3*2+%7C+A3%3A65*1+F%233*1+B3%3A4*2+B2%3A%23*2+%7C+E3*6+%7C+G%233%3A6*1+F%233*1+G%233*1+E3*1+A3*1+A2*1+%7C+E3*1+D%233*1+E3*1+F%233*1+G%233*1+E3*1+%7C+F%233%3A7*2+B2%3A7%233*4+%7C+E3*6+%7C+A3%3A9-8*4+C%234%3A6*2+%7C+B3%3A7%233*4+E3*2+%7C+A3%3A65*1+F%233*1+B3%3A4*2+B2%3A%23*2+%7C+E3*6+%7C+E3*2+A3%3A9-8*4+%7C+D3*2+E3*2+C%233%3A6*2+%7C+B2*2+C%233%3A6*2+A2*2+%7C+D3*6+%7C+F%233*2+B2*4+%7C+E3*2+C%233%3A6*2+D3*2+%7C+B2*2+E3%3A4-3*4+%7C+A2*6+%7C+E3*2+A3%3A9-8*4+%7C+D3*2+E3*2+C%233%3A6*2+%7C+B2*2+C%233%3A6*2+A2*2+%7C+D3*6+%7C+F%233*2+B2*4+%7C+E3*2+C%233%3A6*2+D3*2+%7C+B2*2+E3%3A4-3*4+%7C+A2*6&g=sarabande&r=italian&i=viol&e=0.75&q=83&c=key&t=micro). The [browser check](../../local/instrument_practice/bow_slur/suspension_browser.json) exercised Play and reopened the saved take. After four initial live contacts it advanced the transport clock through all 82 bass positions. All 128 contacts used the expected recordings, with the bow tags and 5 ms saved timing intact. This verifies scheduling. Only the excerpts were auditioned.

## Reproduce

The desktop study uses the sealed R120 reader. The first command needs only the pinned reader and the native request. Use `--capture` to rebuild the request and three instrument receipts from the practice adapter.

~~~sh
.venv/bin/python -IB dev/practice/suspension_case.py
.venv/bin/python -IB dev/practice/suspension_forms.py
.venv/bin/python -IB dev/practice/suspension_retry.py
export CONTINUONET_ROUND=120 CONTINUONET_SPEAK=2 CONTINUONET_BOW_RHYTHM=1
export CONTINUONET_SLUR=1 CONTINUONET_ENTRANCE=2
.venv/bin/python -IB dev/practice/slur_issued.py --current --fresh
.venv/bin/python -IB dev/practice/preview.py --port 8856
~~~

Use the session printed by the server in place of the example identifier if the checkout revision has changed.

~~~sh
node dev/practice/suspension_browser.mjs 7aad126d868d
node dev/practice/suspension_listen.mjs 7aad126d868d
~~~
