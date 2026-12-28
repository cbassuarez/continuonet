"""Rehearse general harpsichord holds, timing and runs before committing the hand."""
from collections import Counter
from contextvars import ContextVar
from functools import wraps
import json
import sys

import keyaudit
import substitution15
from playing import shared_grip
from r174.pickup import drafts


observer = ContextVar('articulation_observer', default=None)


def log(*items):
    output = observer.get()
    if output is not None:
        output.append(items)


def perform(read):
    @wraps(read)
    def execute(*args, **kw):
        import reader
        import passage182
        if kw.get('projection') or kw.get('pickup_protected'):
            return read(*args, **kw)
        slots = []
        with reader._LOCK, drafts.drafts(slots, True):
            base = read(*args, **kw)
        return passage182.rehearse(read, args, kw, base, slots, sys.modules[__name__])
    return execute
