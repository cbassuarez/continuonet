"""Install the close-bow trial after the R115 release adjustment."""
from pathlib import Path


def install(files, edit):
    helper = Path(__file__).with_name("bow_contact.js").read_text()
    for old, new in (
        ("export class Strings", helper + "\nexport class Strings"),
        ("const contact = c.createGain();", "let previous; const contact = c.createGain();"),
        ("const previous = same.get(g.course);", "previous = same.get(g.course);"),
        ("const offset = g.legato", "const baseOffset = g.legato"),
        ("const [v,amp] = voice(on,offset);",
         "const offset = bowContact(previous, contact, key, tag, on, off, row, rate, baseOffset);\n"
         "    const [v,amp] = voice(on,offset);"),
    ):
        edit(files, "strings.js", old, new)


def slur(files, edit):
    helper = Path(__file__).with_name("bow_slur.js").read_text()
    for old, new in (
        ("export class Strings", helper + "\nexport class Strings"),
        ("const [v,amp] = voice(on,offset);",
         "const body = {buffer, row, offset, rate, level, on, off, duration, tag, key};\n"
         "    const entry = slurEntry(previous, contact, body);\n"
         "    const [v,amp] = voice(on,offset);"),
        ("amp.linearRampToValueAtTime(level, on +", "amp.linearRampToValueAtTime(level*entry, on +"),
        ("const [a,b] = row.loop;", "resumeBow(amp, level, entry, on, duration);\n    const [a,b] = row.loop;"),
        ("amp.setValueCurveAtTime(left,begin,width);",
         "body.ending = {at:duration-width, width, tail, left, right};\n"
         "    amp.setValueCurveAtTime(left,begin,width);"),
    ):
        edit(files, "strings.js", old, new)
