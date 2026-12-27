"""One guarded performance graph, including all supported instruments and practices."""
import legacy06
import validate06
import verify34


def generate(job):
    try:
        p = legacy06.perform(**job['config'], mode=job['placement'], style=job['style'])
    except legacy06.Rejected as exc:
        raise ValueError('No verified reading', exc.attempts) from None
    info = p['mr06']
    audit = validate06.validate(info['exercise'], p, legacy06.encode(p), {})
    if audit['motions'].get('hammer_pairs') or audit['motions'].get('no_fingering'):
        raise ValueError('Key or grip failed verification')
    info.update(choice=info['mode'], midi=info['sha256'], registration=p['registration'],
                checks={k:audit[k] for k in ('literal','summary','motions','routes','opportunities')},
                declined=[r for r in info['attempts'] if not r['passed']])
    # Keep the research harpsichord's fixed drawing, and the organ's planned ranks.
    if p['instrument'] == 'harpsichord':
        p['registration'] = {'rank':'8', 'from_event':0}
    legacy06.encode(p)
    return p


def respond(job):
    return verify34.protected(generate, job)
