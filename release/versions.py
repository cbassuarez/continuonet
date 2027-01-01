"""Public releases are bound to exact player bytes, independently of web caching."""

# Append new releases here. Existing versions always identify the same archive.
RELEASES = {
    '1.0.0': ('ContinuoNet R183', '83c36fb0ada0b8db32fcabeb294490c05c0130bd9c6615272fef6ae52bfca919'),
    '1.0.1': ('ContinuoNet R183', '34e0648f84da67b340328602cc2364629036ae890ae8fc84015ba07410394ab0'),
}


def public_version(name, archive):
    for version, (label, digest) in RELEASES.items():
        if digest == archive:
            if name != label:
                raise ValueError('Archive has the wrong research checkpoint name')
            return version
    return None
