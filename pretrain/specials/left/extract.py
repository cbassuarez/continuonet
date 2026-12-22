"""Rebuild folded bass attack opportunities from DCMLab and PDMX archives."""
import argparse
import csv
import hashlib
import io
import json
import re
import tarfile
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict, deque
from dataclasses import dataclass
from fractions import Fraction as Q
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
LOCAL = HERE.parents[2] / "local"
DATA = LOCAL / "specials/left"
MANIFEST = json.loads((HERE / "sources.json").read_text())
TRILLS = {"ornamentShortTrill", "ornamentTrill", "ornamentTremblement", "ornamentUpPrall",
          "inverted-mordent", "trill-mark"}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def marks(signs, grace):
    """Keep compound signs separate from single mordents."""
    if not signs:
        return "grace" if grace else "plain"
    if grace or len(signs) != 1:
        return "other"
    if signs[0] in ("ornamentMordent", "mordent"):
        return "mordent"
    return "trill" if signs[0] in TRILLS else "other"


@dataclass
class Note:
    on: Q
    end: Q
    key: int
    staff: int
    bar: int
    segment: int
    beat: Q
    meter: Q
    signs: tuple = ()
    grace: bool = False
    reject: str = ""


def opportunities(notes, bottom, counts):
    """Take one clear attack. A tie head or continuation still blocks other voices."""
    active, result = [], []
    events = defaultdict(list)
    for n in notes:
        assert n.end > n.on and 0 <= n.key <= 127
        events[n.on].append(n)
    times = sorted(events)
    for i, t in enumerate(times):
        active = [n for n in active if n.end > t] + events[t]
        attacks = [n for n in events[t] if n.staff == bottom]
        if not attacks:
            continue
        counts["bottom_heads"] += len(attacks)
        target = attacks[0]
        if len(attacks) != 1:
            counts["chord_or_simultaneous"] += len(attacks)
            continue
        if not 0 <= target.beat < target.meter:
            counts["unclear_beat"] += 1
            continue
        if target.reject:
            counts[target.reject] += 1
            continue
        overlapping = [n for n in active if n is not target]
        j = i + 1
        while j < len(times) and times[j] < target.end:
            overlapping.extend(events[times[j]])
            j += 1
        if any(n.staff == bottom for n in overlapping):
            counts["second_lower_note"] += 1
        elif any(n.key <= target.key for n in overlapping):
            counts["crossing_or_unison"] += 1
        else:
            result.append(target)
    for i, n in enumerate(result):
        prev = result[i - 1] if i else None
        nxt = result[i + 1] if i + 1 < len(result) else None
        if prev and (prev.end != n.on or prev.segment != n.segment):
            prev = None
        if nxt and (n.end != nxt.on or n.segment != nxt.segment):
            nxt = None
        x = dict(bass=n.key, duration=float(n.end - n.on), beat=float(n.beat), meter=float(n.meter),
                 prev=prev.key if prev else None, nxt=nxt.key if nxt else None,
                 prev_d=float(prev.end - prev.on) if prev else None,
                 next_d=float(nxt.end - nxt.on) if nxt else None)
        yield dict(bar=n.bar, time=str(n.on), x=x, label=marks(n.signs, n.grace),
                   signs=n.signs, grace=n.grace)


def table(z, path):
    return list(csv.DictReader(io.StringIO(z.read(path).decode("utf-8-sig")), delimiter="\t"))


def dcml_split(name, work):
    if name == "couperin_concerts":
        group = "parnasse" if work.startswith("parnasse") else work[:3]
        return group, "train" if group <= "c10" else "dev" if group <= "c12" else "test"
    if name == "couperin_clavecin":
        return "art", "exclude" if work.startswith("08_") else "test"
    if name == "scarlatti_sonatas":
        k = int(work[1:])
        return work, "train" if k <= 30 else "dev" if k <= 60 else "exclude"
    if name == "bach_en_fr_suites":
        return work.split("_")[0], "test"
    if name == "wf_bach_sonatas":
        return work.split("_")[0], "train"
    assert name == "cpe_bach_keyboard"
    return re.sub(r"[abc]$", "", work), "test"


def segments(bars):
    incoming = Counter()
    for bar in bars:
        bar["next_mc"] = list(map(int, bar["next"].split(",")))
        incoming.update(bar["next_mc"])
    group = 0
    prev = None
    for bar in bars:
        mc = int(bar["mc"])
        if (not prev or "start" in bar["repeats"] or "end" in prev["repeats"]
                or prev["next_mc"] != [mc] or incoming[mc] != 1
                or prev.get("volta") != bar.get("volta") or prev["timesig"] != bar["timesig"]):
            group += 1
        yield mc, group
        prev = bar


def read_dcml(z, work, counts):
    prefix = z.namelist()[0]
    notes, chords, bars = [table(z, f"{prefix}{tag}/{work}.{tag}.tsv")
                           for tag in ("notes", "chords", "measures")]
    groups = dict(segments(bars))
    bottom = max(int(n["staff"]) for n in notes)
    assert bottom >= 2
    xml_file = prefix + "reviewed/" + work + "_reviewed.mscx"
    if xml_file not in z.namelist():
        xml_file = prefix + "MS3/" + work + ".mscx"
    staff = ET.fromstring(z.read(xml_file)).find(f'./Score/Staff[@id="{bottom}"]')
    if staff.find('.//Spanner[@type="Trill"]') is not None:
        # Spanner anchors can be offset from individual chords. Avoid false plain labels.
        counts["movement_with_trill_spanner"] += 1
        return [], bottom
    xml = defaultdict(deque)
    for mc, measure in enumerate(staff.findall("Measure"), 1):
        for voice, part in enumerate(measure.findall("voice"), 1):
            xml[mc, voice].extend(part.findall("Chord"))
    by_id = defaultdict(list)
    for n in notes:
        by_id[n["chord_id"]].append(n)
    targets, graces = {}, set()
    for c in chords:
        if c["event"] != "Chord" or int(c["staff"]) != bottom:
            continue
        cid = c["chord_id"]
        chord = xml[int(c["mc"]), int(c["voice"])].popleft()
        keys = sorted(int(n["midi"]) for n in by_id[cid])
        assert keys and keys == sorted(int(n.text) for n in chord.findall("Note/pitch")), work
        arts = [e.text for e in chord.findall("Articulation/subtype")]
        assert (arts[-1] if arts else "") == c.get("articulation", ""), work
        tag = next((e.tag for e in chord if e.tag.startswith("grace") or e.tag in
                    ("acciaccatura", "appoggiatura")), "")
        assert tag == c.get("gracenote", ""), work
        counts["verified_lower_chords"] += 1
        host = c["mc"], c["voice"], c["quarterbeats_all_endings"]
        if tag:
            assert not Q(c["duration"])
            graces.add(host)
            continue
        ambiguous = (chord.findtext("staffMove", "0") != "0" or chord.findtext("small") == "1"
                     or chord.find("Arpeggio") is not None or chord.find(".//visible[.='0']") is not None)
        targets[cid] = (tuple(a for a in arts if a.startswith("ornament")), host, ambiguous)
    assert not any(xml.values()), work
    assert graces <= {h for _, h, _ in targets.values()}, work
    roll = []
    for r in notes:
        if r.get("gracenote"):
            continue
        mc, s = int(r["mc"]), int(r["staff"])
        t = Q(r["quarterbeats_all_endings"])
        a, b = map(int, r["timesig"].split("/"))
        signs, host, ambiguous = targets.get(r["chord_id"], ((), None, False))
        reject = "tie" if r["tied"] else "unclear_notation" if ambiguous else ""
        roll.append(Note(t, t + 4 * Q(r["duration"]), int(r["midi"]), s, mc,
                         groups[mc], 4 * Q(r["mn_onset"]), Q(4*a, b), signs, host in graces, reject))
    return roll, bottom


def read_mxl(raw, counts):
    with ZipFile(io.BytesIO(raw)) as z:
        name, = [n for n in z.namelist() if "/" not in n and n.endswith((".xml", ".musicxml"))]
        assert z.getinfo(name).file_size < 24_000_000
        data = z.read(name)
        assert b"<!ENTITY" not in data
        part, = ET.fromstring(data).findall("part")
    base, segment, meter, divisions = Q(0), 0, None, None
    notes = []
    for mc, bar in enumerate(part.findall("measure"), 1):
        if any(x.get("location") == "left" for x in bar.findall("barline")):
            segment += 1
        pos, end, anchor = Q(0), Q(0), None
        start = len(notes)
        grace = set()
        for e in bar:
            if e.tag == "attributes":
                assert e.find("transpose") is None
                if e.find("divisions") is not None:
                    divisions = int(e.findtext("divisions"))
                if e.find("time") is not None:
                    meter = Q(4*int(e.findtext("time/beats")), int(e.findtext("time/beat-type")))
                    segment += 1
            if e.tag not in ("backup", "forward", "note"):
                continue
            if e.find("grace") is not None:
                if e.get("print-object") != "no":
                    grace.add((pos, e.findtext("voice"), e.findtext("staff")))
                continue
            d = Q(int(e.findtext("duration")), divisions)
            if e.tag == "backup":
                pos -= d
                if pos < 0:
                    raise ValueError(f"Backup runs before measure {mc}")
                continue
            if e.tag == "forward":
                pos += d
                end = max(pos, end)
                continue
            if e.find("chord") is None:
                anchor, pos = pos, pos+d
            end = max(end, anchor+d)
            if e.find("rest") is not None:
                continue
            k = (12 * (1 + int(e.findtext("pitch/octave"))) + "C D EF G A B".index(e.findtext("pitch/step"))
                 + int(e.findtext("pitch/alter", "0")))
            staff = int(e.findtext("staff"))
            assert staff in (1, 2)
            owner = anchor, e.findtext("voice"), str(staff)
            signs = tuple(a.tag for a in e.findall("notations/ornaments/*"))
            reject = ("tie" if e.find("tie") is not None or e.find("notations/tied") is not None
                      else "unclear_notation" if e.get("print-object") == "no" or e.find("cue") is not None
                      else "")
            notes.append(Note(base+anchor, base+anchor+d, k, staff, mc, segment,
                              anchor, meter, signs, owner in grace, reject))
            grace.discard(owner)
        assert end > 0
        if grace or end > meter:
            counts["unclear_bars"] += 1
            for n in notes[start:]:
                n.reject = "unclear_bar"
        elif end < meter and (mc == 1 or bar.get("implicit") == "yes" or
                              bar.find('barline[@location="left"]') is not None):
            for n in notes[start:]:
                n.beat += meter-end
        if any(x.get("location") != "left" for x in bar.findall("barline")):
            segment += 1
        base += end
    return notes, 2


def pdmx_sources(data, archive):
    sources = MANIFEST["pdmx"]
    if archive:
        names = {v["member"].lstrip("./"): k for k, v in sources.items()}
        with tarfile.open(archive, "r|gz", bufsize=524288) as z:
            for f in z:
                if f.isfile() and f.name.lstrip("./") in names:
                    k = names.pop(f.name.lstrip("./"))
                    assert f.size < 8_000_000
                    raw = z.extractfile(f).read()
                    assert digest(raw) == sources[k]["sha256"]
                    (data / (k+".mxl")).write_bytes(raw)
        assert not names
    for k, info in sources.items():
        raw = (data / (k+".mxl")).read_bytes()
        assert digest(raw) == info["sha256"]
        yield k, raw


def build(data, archive):
    records, files = [], {}

    def collect(name, work, group, split, roll, bottom, counts):
        file = name + "/" + work
        domain = "ensemble" if name == "couperin_concerts" else "keyboard"
        rows = [dict(domain=domain, source=name, file=file, group=name + "/" + group, split=split, **r)
                for r in opportunities(roll, bottom, counts)]
        files[file] = dict(split=split, group=group, counts=counts, labels=Counter(r["label"] for r in rows))
        records.extend(rows)

    for name, info in MANIFEST["dcml"].items():
        path = data / info["file"]
        if not path.exists():
            path = (LOCAL / ("work/v20/corpus20" if name.startswith("couperin") else
                             "pretrain/round-009/sources")) / info["file"]
        assert digest(path.read_bytes()) == info["sha256"], name
        with ZipFile(path) as z:
            assert z.comment.decode() == info["revision"]
            works = sorted(Path(n).name.removesuffix(".chords.tsv") for n in z.namelist()
                           if n.endswith(".chords.tsv"))
            for work in works:
                group, split = dcml_split(name, work)
                if split == "exclude":
                    continue
                counts = Counter()
                roll, bottom = read_dcml(z, work, counts)
                collect(name, work, group, split, roll, bottom, counts)
        print(name, len(records), flush=True)
    for k, raw in pdmx_sources(data, archive):
        group = "BWV825" if k.startswith("557679") else "BWV827" if k.startswith("558") or k == "5592036" else k
        counts = Counter()
        if k == "1188146":
            # The MusicXML duration arithmetic runs backwards beyond a bar start.
            files["pdmx/"+k] = dict(split="exclude", reason="invalid backup")
            continue
        roll, bottom = read_mxl(raw, counts)
        collect("pdmx", k, group, "train", roll, bottom, counts)
    assert len({(r["file"], r["time"]) for r in records}) == len(records)
    splits = defaultdict(set)
    for row in records:
        splits[row["group"]].add(row["split"])
    assert all(len(v) == 1 for v in splits.values())
    raw = "".join(json.dumps(r, separators=(",", ":"))+"\n" for r in records).encode()
    (data / "rows.jsonl").write_bytes(raw)
    audit = dict(sha256=digest(raw), files=files)
    (data / "extraction.json").write_text(json.dumps(audit, indent=1)+"\n")
    print("Total", len(records), audit["sha256"])
    for key in sorted({(r["source"], r["split"]) for r in records}):
        print(*key, Counter(r["label"] for r in records if (r["source"], r["split"]) == key))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DATA)
    parser.add_argument("--pdmx", type=Path, help="Restore PDMX members from mxl.tar.gz")
    args = parser.parse_args()
    build(args.data, args.pdmx)
