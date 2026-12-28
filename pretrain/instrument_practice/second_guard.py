"""Try another fingering for the same double stop only after a refused next note."""
import viol_gesture
from hands import pitches, shapes


def reroute(grip, previous_hand, start, span, connected, strong, lift, following, *, allow_return=None):
    """Return a grip, leaving commitment and all error handling to the player.

    following(grip) must give the ordinary deterministic next play arguments,
    excluding state. Both previews read the same incoming hand. play returns
    a new hand, so a declined lift can be replayed without moving the bow.
    """
    if len(grip) != 2:
        return grip
    bass, upper = pitches('viol', grip)
    pairs = shapes('viol', bass, (upper,))
    if len(pairs) < 2 or grip not in pairs:
        return grip

    def preview(pair):
        opts = dict(connected=connected, strong=strong, allow_return=allow_return)
        result = viol_gesture.play(pair, start, span, previous_hand, lift=lift, **opts)
        # An unsupported return leaves a real single-course bow exit.
        # Only an infeasible lift is replayed as an undivided double.
        if lift and not result[1]['division'] and 'upperExit' not in result[1]:
            result = viol_gesture.play(pair, start, span, previous_hand, lift=None, **opts)
        return result[2]

    try:
        after = preview(grip)
    except ValueError:
        return grip
    next_note = following(grip)
    try:
        viol_gesture.play(state=after, **next_note)
        return grip
    except ValueError as exc:
        if str(exc) != 'Viol: insufficient time for string or hand change':
            return grip

    # There are at most two adjacent course pairs for any given two
    # pitches on this six-course instrument. Preserve the next shape too.
    for pair in pairs:
        if pair == grip or following(pair) != next_note:
            continue
        try:
            viol_gesture.play(state=preview(pair), **next_note)
        except ValueError:
            continue
        return pair
    return grip
