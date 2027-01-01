# Preparing a ContinuoNet release

The model download and the keyboard lab use the same sealed player. The browser adapter adds score entry, form, continuation, registration and saved playback. The [listening trainer](../dev/training/README.md) is a separate loopback application. Nothing in this directory creates a remote repository, uploads a file or edits the website.

## Public versions

[ContinuoNet 1.0.0](../pretrain/round183/README.md) is research checkpoint R183. The [Hub release](https://huggingface.co/cbassuarez/ContinuoNet/tree/v1.0.0) and [GitHub source](https://github.com/cbassuarez/continuonet/tree/v1.0.0) use the same tag. [DOI 10.57967/hf/12854](https://doi.org/10.57967/hf/12854) cites the model.

The release table in [versions.py](versions.py) ties each published version to the research name and the full SHA-256 of `player.zip`. For a new release, add a new entry and keep earlier entries unchanged. The site and evaluation record the public number in `releaseVersion`. The site's `version` remains the cache key for its assets.

After checking the public files, tag the verified Hub commit and the corresponding GitHub commit. Keep download URLs pinned to the full Hub revision. For a model with a new DOI, check the revision at DataCite and update the citation. Never move an existing release tag.

## R183 packaging update

[Version 1.0.1](../pretrain/round183/README.md#packaging-update) keeps the original weights and inference behavior. Start from the pinned 1.0.0 archive. The builder validates its digest before reading it. The comparison uses the original 1.0.0 receipts, so the old package need not be run. With the original four per-keyboard and per-seed JSON reports in `$out/pairs/player-1451f4af6467/`, run the following from the repository root.

~~~sh
set -eu
py=.venv/bin/python
out=local/r183-1.0.1
parent=local/round183/player-1451f4af6467
"$py" -IB release/patch183.py "$parent.zip" --out "$out"
cmp "$out/candidate.json" pretrain/round183/candidate-1.0.1.json
player=$out/player-02b7d57f2435
"$py" -IB pretrain/round183/verify.py "$player.zip"
"$py" -IB pretrain/release_parameters/audit.py "$player.zip"
for instrument in harpsichord organ; do
    for seed in 71102 71107; do
        "$py" -IB release/compare.py --one "$player" "$instrument" "$seed" --out "$out/pairs/player-02b7d57f2435"
    done
done
"$py" -IB -c 'import sys; from pathlib import Path; sys.path.insert(0,"release"); import compare; a,b,c=map(Path,sys.argv[1:]); compare.summarize(a,b,[71102,71107],c)' "$player" "$parent" "$out/pairs"
cmp "$out/pairs/comparison.json" pretrain/round183/comparison-1.0.1.json
"$py" -IB release/lab.py --player "$player" --out "$out/site"
node release/test_lab.mjs "$out/site"
"$py" -IB release/package.py --player "$player" --lab "$out/site" --comparison "$out/pairs/comparison.json" --study release/STUDY.md --out "$out/model" --video "${VIDEO:?path to the reviewed recording}"
"$py" -IB "$out/model/example.py"
node release/test_preview.mjs "$out/site" "$out/model"
~~~

## R183 original research build

[R183](../pretrain/round183/README.md) builds the general reader from the compact R175 base and tracked articulation code. For this release, set `PARENT=182` and `ROUND=183`. Use the local R182 candidate to locate the research parent for the paired comparison. The R183 builder itself has no dependency on that private player. Keep the comparison parent and listening data out of the model folder.

## Original build procedure

Start at the research root with a Python 3.14 environment containing NumPy 2.4.2, Node, Chrome, the portfolio checkout next to this repository with its dependencies installed and the pinned research parent under `local/roundNNN/`. The build needs the original portfolio editor at `dev.serve.SITE_REFERENCE`. The reference and keyboard samples stay in their own repository. If the numerical runtime has never been cached, run the [local player](../dev/README.md) with `--fetch-runtime` once.

Choose the verified parent and the next agreed round. Use an empty output directory for each evaluation and package. Set `PARENT` and `ROUND` to their three-digit numbers before running the commands.

~~~sh
set -eu
py=.venv/bin/python
base=local/round${PARENT:?}
out=local/round${ROUND:?}
if [ "$ROUND" = 183 ]; then
    test "$PARENT" = 182
    source=$base/player-e13f104675c6
    "$py" -IB pretrain/round183/seal.py --out "$out"
    cmp "$out/candidate.json" pretrain/round183/candidate.json
else
    source=$base/$( "$py" -c "import json; print(json.load(open('pretrain/round$PARENT/candidate.json'))['source'])" )
    "$py" -IB release/build.py --parent "$PARENT" --version "$ROUND" --compact --out "$out"
fi
player=$out/$( "$py" -c "import json; print(json.load(open('$out/candidate.json'))['source'])" )
"$py" -IB release/compare.py --parent "$source" --player "$player" --out "$out/pairs" --seed 71102 --seed 71107
"$py" -IB release/lab.py --player "$player" --out "$out/site"
node release/test_lab.mjs "$out/site"
"$py" -IB release/package.py --player "$player" --lab "$out/site" \
    --comparison "$out/pairs/comparison.json" --study release/STUDY.md --out "$out/model"
"$py" -IB "$out/model/example.py"
node release/editor/tab_test.mjs "$out/site/public/labs/continuonet"
node release/editor/repeats_test.mjs "$out/site/public/labs/continuonet"
node release/test_preview.mjs "$out/site" "$out/model"
~~~

The build verifies the parent ZIP against its archived ledger and candidate. It writes an inference package in a temporary directory, removes study entry points and private exercises, preserves the input validators and credits, and stores the touch bank as lossless columns. Verification compares full per-preset schedules, reader digests and replays across both instruments. A change to any comparison needs investigation. These tests do not measure preference.

The manifest digest covers file names and content hashes before the manifest itself is added. The archive hash covers every byte of the finished ZIP. Save the new candidate, paired comparison and release notes for this round in the research tree. Keep the actual player, site staging tree and worker logs under `local/`.

To rebuild the illustrated R183 card, pass `--video /path/to/passacaglia-r183.mp4` to `release/package.py`. Use the [published screen recording](https://huggingface.co/cbassuarez/ContinuoNet/resolve/ae5fa7f1c5afc6c01bff5bafe5c3ab9137eb84d3/passacaglia-r183.mp4). The packager checks its SHA-256 and includes the video in the checksum list. Omitting the flag gives a text link to the saved take.

## Written repeats and playback

Each pair of signs plays its passage twice per round. Select a bass note, open **Repeats** beside the whole-piece count, then choose the first and last notes. Each binary dance starts with one pair for A and one for B. Both can be switched independently. The rondeau keeps its written refrain and couplets.

The optional `z` field lists disjoint, one-based, inclusive pairs in order. For example, `1-2.3-4` plays bass notes 1, 2, 1, 2, 3, 4, 3, 4. A reserved closing note stays outside the pairs. Old addresses without `z` play literally. The player and take keep the expanded timeline. The playhead and upper staff follow the corresponding written notes even after a delayed animation frame. A suspended audio scheduler skips missed attacks when it resumes.

## Review

~~~sh
"$py" -IB release/preview.py --lab "$out/site" --model "$out/model" --port 8862
~~~

The [local player](http://127.0.0.1:8862/labs/continuonet/) links to a plain-text copy of the card. It uses the staged worker, bridge, samples and archive with a local Python runtime. The preview keeps Share links local and disables the service worker. The public build uses the site shortener and a versioned offline cache. Run the production keyboard and browser checks on the staged files, including the offline reload, before rollout.

A pre-release may also be heard on the private trainer. Prepare a [partition](../dev/training/PREPARE.md) before listening. Keep UI test marks, previously exposed diagnostics, exports, recordings, alternate checkpoints and listener comments off the Hub and the site. Single-take votes are local evidence at the marked scope. Document any subsequently adopted change and rerun the build and verification against its new parent.

## Publication order

Review the final model card and player with the owner. With approval, use the reviewed model directory alone for the Hub release. Check every file against SHA256SUMS and confirm the anonymous download at the new commit. Then copy the changed assets identified by the site's release.json and that manifest into the portfolio, rebuild the short-link worker with the same address, take and engraving modules, verify the site and publish. Compare the deployed ZIP with the Hub download. The old site builder targets an earlier reader and must not regenerate the release.

## Evidence

* [Touch-bank round trip and paired runtime tests](test_compact.py)
* [Precision study](../pretrain/release_precision/DECISION.md) and [speed study](../pretrain/release_speed/README.md)
* [Reinforcement ablation](../pretrain/release_reward/README.md) and [post-training comparison](../pretrain/posttraining/HANDOFF.md)
* [Prepared fourths](../pretrain/release_preparation/README.md)
* [Catalogue inputs and credit links](../dev/practice/PORTABLE.md)
