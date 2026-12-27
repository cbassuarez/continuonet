"""Literal alias probe for the three requested dance names. No player mutation."""

NAMES = {
    'chaconne':'chaconne','chacone':'chaconne','ciacona':'chaconne','ciaccona':'chaconne',
    'sicilienne':'sicilienne','siciliene':'sicilienne','siciliano':'sicilienne','siciliana':'sicilienne',
    'passacaille':'passacaille','passacaglia':'passacaille',
}


def describe(name):
    """Return the request and its experimental mapping without silently classifying text."""
    title=NAMES.get(name.strip().casefold())
    if title is None:
        return
    effective='unspecified' if title=='passacaille' else title
    return dict(requested=name,title=title,policy=effective,has_weights=effective!='unspecified')
