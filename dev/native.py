"""Replay an explicitly selected historical R021 or R022 player. R023 needs no adapter."""

import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
from types import SimpleNamespace


TIMEOUT = 25
KEYS = "C G D A E F Bb Eb Am Em Bm F#m Dm Gm Cm Fm".split()
METERS = (2, 3, 4, "4/4", "2/2", "2/4", "3/4", "3/2", "3/8", "6/8", "6/4", "12/8")
FIELDS = {"text", "finish", "key", "meter", "seed", "bpm", "passes", "tries",
          "instrument", "school", "florid", "timing", "closing", "silent", "light", "hands"}


def _score(text, *, read=False):
    """Bound the expanded performance before starting either Python process."""
    if not isinstance(text, str) or len(text) > 8192:
        raise ValueError("Expected a short bass line")
    notes = text.replace("|", " ").split()
    for token in notes:
        if read and len(token) <= 64:
            continue  # Let the site's parsers flag individual unreadable notes.
        match = re.fullmatch(r"[A-G][#bn]?[1-5](?::[^*]{1,48})?(?:\*(\d{1,2}(?:\.\d{1,2})?))?", token)
        if not match or not .25 <= float(match[1] or 1) <= 64:
            raise ValueError("Expected a bass note with a duration of 0.25 to 64 beats")
    return len(notes), len(notes) + text.count("-")


def _validate(message):
    if not isinstance(message, dict) or message.get("kind") not in ("read", "realize"):
        raise ValueError("Expected read or realize")
    read = message["kind"] == "read"
    c = message if read else message.get("config")
    if not isinstance(c, dict) or c.get("key") not in KEYS:
        raise ValueError("Choose a key from the score")
    count, slots = _score(c.get("text"), read=read)
    if read:
        if slots > 256:
            raise ValueError("R021 accepts up to 256 figure positions")
        return
    if not count or c.keys() - FIELDS:
        raise ValueError("R021 requires a bass and supports only the score controls")
    if c.get("instrument", "harpsichord") not in ("harpsichord","organ"):
        raise ValueError("Unknown instrument")
    if c.get("school","continuo") not in ("couperin","continuo","diruta","santamaria"):
        raise ValueError("Unknown ornament practice")
    if type(c.get("florid", 1)) not in (int, float) or not 0 <= c.get("florid", 1) <= 1:
        raise ValueError("Unknown ornament amount")
    light = c.get("light", [])
    if not isinstance(light, list) or any(type(x) != int or not 0 <= x < 256 for x in light):
        raise ValueError("Invalid passing figures")
    if c.get("timing", "auto") not in ("auto", "micro", "inegal") or c.get("closing", "key") not in ("key", "open", "italian"):
        raise ValueError("Unsupported timing or closing")
    if type(c.get("meter")) not in (int, str) or c.get("meter") not in METERS:
        raise ValueError("Choose a meter from the score")
    for name, default, low, high in (("seed", None, 0, 2**32-4), ("passes", 1, 1, 9),
                                     ("bpm", 78, 30, 200), ("tries", 1, 1, 4)):
        value = c.get(name, default)
        if type(value) is not int or not low <= value <= high:
            raise ValueError(f"Expected {name} between {low} and {high}")
    end, extra = _score(c.get("finish", ""))
    if slots * c.get("passes", 1) + extra > 256:
        raise ValueError("R021 accepts up to 256 figure positions including repeats")
    silent, hands = c.get("silent", []), c.get("hands", [])
    def valid(index):
        return type(index) is int and 0 <= index < count + end

    if not isinstance(silent, list) or len(silent) > count + end or not all(map(valid, silent)):
        raise ValueError("Invalid rests")
    if not isinstance(hands, list) or len(hands) > slots + extra:
        raise ValueError("Invalid hand directions")
    for row in hands:
        if not isinstance(row, list) or len(row) != 4:
            raise ValueError("Invalid hand direction")
        index, start, stop, mode = row
        if (not valid(index) or mode not in ("solo", "tacet", "unison")
                or not all(type(x) in (int, float) for x in (start, stop)) or not 0 <= start < stop <= 1):
            raise ValueError("Invalid hand direction")


class Native:
    def __init__(self, player: Path, bridge: str):
        self.player = player.resolve(strict=True)
        self.bridge = bridge
        self.worker = Path(__file__).read_text()  # Freeze this adapter with the model and site.
        for path in ("reader.py", "mr06/perform.py", "mr06/mr09.py", "verify34.py"):
            if not (self.player / path).is_file():
                raise ValueError(f"Missing R021 file {path}")

    def request(self, message: dict):
        try:
            if isinstance(message, dict) and isinstance(message.get("config"), dict) and "study" in message["config"]:
                c = dict(message["config"])
                study = c.pop("study")
                if not (self.player / "r022/manifest.json").exists():
                    raise ValueError("The selected player does not support this study")
                if (not isinstance(study, dict) or study.keys() - {"mode","event","direction","genre"}
                    or not isinstance(study.get("mode"), str) or type(study.get("event", 1)) is not int):
                    raise ValueError("Invalid study controls")
                _validate(dict(message, config=c))
            else:
                _validate(message)
            packet = json.dumps([self.bridge, message], allow_nan=False)
        except (ValueError, TypeError) as exc:
            return {"error": str(exc)}
        # The trial runs its own MR06 child. Give both a single wall-clock budget.
        with subprocess.Popen(
            [sys.executable, "-IB", "-c", self.worker], cwd=self.player,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, start_new_session=True,
        ) as proc:
            try:
                output, _ = proc.communicate(packet, timeout=TIMEOUT)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                proc.communicate()
                return {"error": f"R021 exceeded {TIMEOUT} seconds. Try a shorter score."}
        if proc.returncode:
            return {"error": "R021 failed to run. See the local server log."}
        return json.loads(output)


def _run(source, message):
    sys.path.insert(0, str(Path.cwd()))
    import reader

    digest, checked = None, None
    trial = (Path.cwd() / "r022/manifest.json").exists()

    def continuo(*, rh_options, **config):
        nonlocal digest, checked
        if rh_options != {"school": "continuo"}:
            raise ValueError("R021 requires Mixed and Florid")
        try:
            p = reader.round022(**config) if trial else reader.continuo(**config, placement="free")
        except reader.NoReading:
            raise ValueError("No verified R021 reading for this score and seed") from None
        except RuntimeError:
            raise ValueError("R021 could not perform this score") from None
        if p["mr06"]["mode"] != "free" or p["mr09"]["policy"] != "mr09":
            raise ValueError("Unexpected R021 policy")
        if trial:
            reader.verified22(p)
            digest = p["round022"]["sha256"]
            checked = p
        else:
            reader.verified06(p)
            digest = p["mr06"]["sha256"]
        return p

    # Only the server's trusted bridge snapshot is code. Request data stays JSON.
    # Reuse its parsers, seed retries, rests, hand edits, 960-tick clock and digest.
    bridge = {}
    exec(compile(source, "bridge.py", "exec"), bridge)
    bridge["reader"] = SimpleNamespace(chains=continuo)
    if message["kind"] == "read":
        return bridge["readable"](message["text"], message["key"])
    config = {"school": "continuo", "passes": 1, **message["config"]}
    entry = "reader.round022" if trial else "reader.continuo"
    if (config.get("instrument","harpsichord") != "harpsichord"
            or config["school"] != "continuo" or config.get("florid",1) != 1
            or any(config.get(k) for k in ("light","silent","hands"))):
        return dict(entry=entry, note=None, error="Historical replay needs Mixed, Florid harpsichord "
                    "and an unedited bass. Use the unified model for other settings.")
    result = json.loads(bridge["realize"](json.dumps(config)))
    result["entry"] = entry
    if "error" not in result and (not digest or result.get("sha256") != digest):
        raise ValueError("Site bridge returned an unverified native performance")
    if trial and "error" not in result:
        result["trace"] = checked["round022"]
        result["contacts"] = contacts(checked, result["notes"])
    return result


def contacts(p, notes):
    """Keep hand, written-bass identity and finger alongside the exact Web Audio schedule."""
    import record
    sec = record.clock(p)[1]
    fingers = {(a["tick"],a["end"],a["pitch"],a["track"]):a for a in p["fingering"]["assignments"]}
    out = []
    for n, (key, on, off, _) in zip(p["actions"], notes, strict=True):
        start, end = round(n["on"]*960), round(n["end"]*960)
        track = 0 if n["bass"] else 1 if n["hand"] == "L" else 2
        a = fingers[(start,end,key,track)]
        if n["m"] != key or n["hand"] != a["hand"] or (sec(start/960),sec(end/960)) != (on,off):
            raise ValueError("Incorrect physical contact in web schedule")
        row = dict(hand=n["hand"], finger=a["finger"], bass=bool(n["bass"]), kind=n["kind"], event=n["event"])
        if "transfer" in a:
            sub = a["transfer"]
            row["transfer"] = dict(start=sec(sub["start"]/960), end=sec(sub["end"]/960), fingers=sub["fingers"])
        out.append(row)
    return out


if __name__ == "__main__":
    json.dump(_run(*json.load(sys.stdin)), sys.stdout, allow_nan=False)
