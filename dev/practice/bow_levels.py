"""Inspect verified stereo renders without rebuilding a take.

.venv/bin/python dev/practice/bow_levels.py [bow_length|bow_slur]
All times are relative to scheduled contacts. The wet mix includes the room,
compressor, other sounding courses, and any contact within a release window.
"""
from argparse import ArgumentParser
from hashlib import sha256
import io
import json
from pathlib import Path
import wave

import numpy as np


ROOT = Path(__file__).resolve().parents[2] / "local/instrument_practice"


def audio(out, record, rate):
    raw = (out / (record["name"] + ".wav")).read_bytes()
    assert sha256(raw).hexdigest() == record["sha256"]
    with wave.open(io.BytesIO(raw), "rb") as f:
        assert (f.getnchannels(), f.getsampwidth(), f.getframerate()) == (2, 2, rate)
        data = f.readframes(f.getnframes())
    return np.frombuffer(data, dtype="<i2").reshape(-1, 2).astype(float) / 32768


def db(amplitude):
    return round(float(20 * np.log10(max(amplitude, 1e-10))), 2)


def rms(x):
    return db(np.sqrt(np.mean(x*x))) if len(x) else None


def spectrum(x, rate):
    if not len(x):
        return None
    power = (abs(np.fft.rfft(x * np.hanning(len(x))[:, None], axis=0))**2).sum(axis=1)
    hz = np.fft.rfftfreq(len(x), 1/rate)
    return dict(centroidHz=round(float(power @ hz / power.sum()), 1),
                above800Db=db(np.sqrt(power[hz > 800].sum() / power.sum())),
                above5000Db=db(np.sqrt(power[hz > 5000].sum() / power.sum())))


def measure(x, rate, take, samples):
    previous = {}
    rows = []
    for (key, on, off, tag), file in zip(take["notes"], take["files"], strict=True):
        meta = next(r for r in samples[str(key)] if r["file"] == file)
        course = (tag >> 1) & 7
        earlier = previous.get(course)
        previous[course] = (key, off, tag)
        assert off - on >= .15

        def section(a, b, anchor=on):
            return x[max(0, round((anchor+a/1000)*rate)):round((anchor+b/1000)*rate)]

        body = x[round(on*rate):round(off*rate)]
        pre = section(-80, 0)
        steady = section(80, 150)
        attack = section(0, 80)
        row = dict(key=key, on=on, off=off, tag=tag, course=course,
                   file=file, layer=meta["layer"], sampleCentroidHz=meta["brightnessHz"],
                   prior80=rms(pre), attack0to50=rms(section(0, 50)),
                   attack40to80=rms(section(40, 80)), steady80to150=rms(steady),
                   attackPeak=db(abs(attack).max()), contactPeak=db(abs(body).max()),
                   contactRms=rms(body), final80=rms(section(-80, 0, off)),
                   post40=rms(section(0, 40, off)))
        if tag & 64:
            assert earlier
            row["legato"] = dict(
                previousKey=earlier[0], sameDirection=(tag ^ earlier[2]) & 1 == 0,
                gapMs=round((on-earlier[1])*1000, 3),
                priorSpectrum=spectrum(pre, rate), steadySpectrum=spectrum(steady, rate),
                rms10msFromMinus40=[rms(section(i, i+10)) for i in range(-40, 80, 10)],
                peakStep0to80=db(abs(np.diff(attack, axis=0)).max()),
                peakStep80to150=db(abs(np.diff(steady, axis=0)).max()))
        rows.append(row)
    return rows


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", default="bow_length", type=Path)
    directory = parser.parse_args().directory
    out = ROOT / directory if directory.name == str(directory) else directory
    report = json.loads((out / "report.json").read_text())
    samples = json.loads((ROOT / "banks/viol/manifest.json").read_text())["notes"]
    rate = report["sr"]
    results = {}
    for exercise in report["runs"]:
        for label in ("control", "trial"):
            take = exercise[label]
            voice = take["voice"]
            x = audio(out, voice, rate)
            results[voice["name"]] = measure(x, rate, take["fresh"], samples)
    print(json.dumps(results, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
