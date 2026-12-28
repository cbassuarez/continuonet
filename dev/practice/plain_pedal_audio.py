"""Check seed 71111 in two plain_pedal.mjs renders and pair their first five bars."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import wave

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from pedal_audio import HERE, LOCAL, SR, energy, extract


def read(folder):
    report = json.loads((folder / "plain-pedal.json").read_text())
    assert not report["errors"] and folder.name == report["session"][:12]
    assert report["seed"] == 71111 and report["opening"]["cut"] == report["bass"][5]
    path = folder / "plain-pedal.wav"
    assert sha256(path.read_bytes()).hexdigest() == report["voice"]["sha256"]
    with wave.open(str(path), "rb") as wav:
        assert (wav.getframerate(), wav.getsampwidth(), wav.getnchannels()) == (SR, 2, 2)
        audio = np.frombuffer(wav.readframes(wav.getnframes()), "<i2").reshape(-1, 2)
    return report, audio


def attack(audio, t):
    # Emphasize the pluck over any sustained sound in the mixed signal.
    i = round(t * SR)
    x = np.diff(audio[i:i + round(.05 * SR)].mean(axis=1))
    return x / np.linalg.norm(x)


def verify_turn(old, original, new, candidate):
    # The D4 fundamental overlaps D3's second harmonic. Match the transients
    # to the same harpsichord keys struck elsewhere in the original take.
    templates = {}
    for key in (50, 57, 60, 62, 64, 65, 67):
        t = next(on for m, on, off, _ in old["notes"] if m == key and off - on > .05
                 and sum(on - .07 <= a < on + .05 for _, a, _, _ in old["notes"]) == 1)
        templates[key] = attack(original, t)
    start, stop = new["bass"][3:5]
    turn = [(key, on) for key, on, _, _ in new["notes"] if start < on < stop]
    assert [k for k, _ in turn] == [64, 62, 60, 62]
    for key, on in turn:
        # Allow sample rounding in the two WebAudio schedules.
        frames = [attack(candidate, on + shift / SR) for shift in range(-2, 3)]
        scores = {k: max(x @ v for x in frames) for k, v in templates.items()}
        match = scores.pop(key)
        other = max(scores.values())
        print(f"{on:.3f}s key {key} attack correlation {match:.3f}, next best {other:.3f}")
        assert match > .4 and match > other + .2


def compare(before, after):
    old, original = read(before)
    new, candidate = read(after)
    for field in ("source", "checkpoint"):
        assert old[field] == new[field]
    assert old["url"].split("?", 1)[1] == new["url"].split("?", 1)[1]
    # The two opening chords differ in scheduling order. Their PCM agrees
    # to one quantization step until the first altered release.
    end = min(off for r in (old, new) for _, on, off, _ in r["notes"] if on < 1)
    n = int(end * SR)
    delta = np.max(abs(original[:n].astype(int) - candidate[:n]))
    print(f"Common opening {end:.3f}s, maximum difference {delta} PCM units")
    assert delta <= 1
    verify_turn(old, original, new, candidate)
    hz = json.loads(subprocess.check_output([
        "node", "--input-type=module", "-e",
        "import {frequency} from './strings.js';"
        "console.log(JSON.stringify([50,57,58,64,65,67].map(frequency)))"
    ], cwd=HERE))
    # Compare the same bar and beat in each take, not the same wall time.
    for key, freq, bars in zip([50, 57, 58, 64, 65, 67], hz,
                               [[5], [5], [4], [3], [5], [2, 4]], strict=True):
        for bar in bars:
            left, right = old["bass"][bar - 1], new["bass"][bar - 1]
            assert any(m == key and t == right for m, t, _, _ in new["notes"])
            db = 10 * np.log10(energy(candidate, right, freq) / energy(original, left, freq))
            print(f"Bar {bar} {right:.3f}s key {key} {freq:.1f} Hz band {db:+.1f} dB")
            assert abs(db) < 2 if key == 50 else db > 6
    # Preserve both native gains and attacks. Only the final 90 ms fade.
    parts = []
    for report, audio in ((old, original), (new, candidate)):
        stop = report["bass"][5]
        x = audio[:round(stop * SR)].astype(float) / 32768
        peak = 20 * np.log10(abs(x).max())
        rms = 10 * np.log10(np.mean(x**2))
        print(f"{stop:.3f}s peak {peak:.1f} dBFS, RMS {rms:.1f} dBFS")
        parts.append(extract(audio, stop))
    gap = np.zeros((round(.65 * SR), 2), dtype="<i2")
    pcm = np.concatenate([parts[0], gap, parts[1]]).astype("<i2").tobytes()
    path = after / "plain-pedal-pair.wav"
    with wave.open(str(path), "wb") as wav:
        wav.setparams((2, 2, SR, 0, "NONE", "not compressed"))
        wav.writeframes(pcm)
    with wave.open(str(path), "rb") as wav:
        assert wav.readframes(wav.getnframes()) == pcm
        print(f"{path.name} {wav.getnframes() / SR:.3f}s, second take "
              f"{(len(parts[0]) + len(gap)) / SR:.3f}s")


if __name__ == "__main__":
    compare(LOCAL / sys.argv[1], LOCAL / sys.argv[2])
