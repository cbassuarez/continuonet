"""Optional written onset coordinate for a viol strain's remembered grips."""
from math import floor


def onset_bar(section, slot, parts, each, width):
    """Count bars from the first written event, including a partial pickup bar.

    `parts` indexes (slot index, Slot) pairs by bass event within one full pass.
    Section boundaries are absolute event indices, while Slot.t starts again on
    each pass.  Width, phase and Slot.t use nominal quarters throughout.
    """
    first = parts[section['first'] % each][0][1]
    elapsed = slot.t - first.t
    phase = section.get('phase', 0.)
    if width <= 0 or not 0 <= phase < width or elapsed < -1e-7:
        raise ValueError('Invalid written strain position')
    # Match the reader's barline tolerance. A held grip belongs to its attack
    # bar, even if the next onset skips one or more entire measures.
    return floor((elapsed + phase + 1e-7) / width)
