# How far should a gradient travel?

**Keep two previous joins for automatic movement scoring.** A longer recurrent state, even with quantized error transport, lost on the development work. The winning test loss alone would have selected a different system. All nine numerical variants chose the same music on a small panel of actual register offers.

[Plan](PLAN.md) · [optimizer and storage](train24.py) · [gradient checks](fit.json) · [evaluation](evaluate24.py) · [calibration and latency](metrics.json) · [physical decisions](physical.json)

The [original movement study](../../round022/movement/README.md) supplies the credited ACoRD inputs and masks. Reuse 105 takes of three training works and 35 takes each on works 4 and 5. The same seven musicians recur. Equalize musician, composition, take and supported join. Reuse seed 22031, hidden width 12, 120 optimizer updates and penalty .003. Check development every five updates. This is a comparison on known works. It cannot determine performance on an unseen musician.

| Context or arithmetic | Work 4 loss | Work 5 loss | Changed modal labels vs full, works 4 / 5 |
|---|---:|---:|---:|
| Recent | .474567 | .333313 | 7 / 6 |
| Full | .486469 | .333742 | 0 / 0 |
| Detach every 8 | .484945 | .333288 | 1 / 0 |
| Detach every 16 | .485336 | .333409 | 1 / 0 |
| Float32 forward and backward | .486469 | .333742 | 0 / 0 |
| Rounded backward signals | .477683 | .332183 | 7 / 2 |
| Quantization-aware 8-bit | .486465 | .333726 | 1 / 0 |
| Post-training 8-bit | .486481 | .333748 | 1 / 0 |
| Post-training 4-bit | .487232 | .333630 | 7 / 2 |

Truncation preserves the forward state. Central differences with frozen boundaries agree with analytical gradients within 6e-12. The backward experiment rounds and rescales signed errors, recurrent adjoints and gradients before floating-point computation. Master parameters and Adam remain double precision. The [R023 integer experiment](../../round023/precision/README.md) separately tested actual int32 products.

The packed numeric arrays occupy 3,688 bytes for double, 2,200 for mixed, 1,404 for 8-bit and 1,226 for 4-bit. Signed nibbles share a byte. Only W, E and V are quantized. Means, scales and offsets limit the savings. Compressed models reconstitute 3,680 bytes of inference tensors. The diagnostic measures warmed NumPy forward steps on one stream and records tensor bytes separately from NPZ container bytes. It provides no browser speed or integer-kernel claim. All compressed variants stayed within the .001 loss tolerance on each work. Recent context had lower calibration error than full or backward rounding on both.

Of 48 deliberately marked joins spanning twelve seeds, two instruments and two ornament amounts, 29 had only one outcome. None of the remaining 19 changed the physical choice. This tests the old coarse four-way decision on the updated guard. It does not validate the later [grip given breath](../join/README.md) split.

~~~sh
.venv/bin/python -B pretrain/round024/sequence/train24.py
.venv/bin/python -B pretrain/round024/sequence/evaluate24.py "$player"
~~~

Use the local R022 arrays with their original checksums. Timings vary by run.
