"""Exercise the production reply path against temporary loopback storage only."""
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
import json
from pathlib import Path
import sys
import tempfile
from threading import Thread
import unittest
from uuid import uuid4

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import serve
import store


class Handler(serve.Handler):
    def do_GET(self):
        if not store.handle(self):
            super().do_GET()

    def do_POST(self):
        if not store.handle(self):
            super().do_POST()


def sample():
    targets = [
        dict(id='one', kind='measure', round=1, measure=1, start=0, end=2),
        dict(id='join', kind='transition', round=1, measure=1, start=1, end=3),
        dict(id='two', kind='measure', round=1, measure=2, start=2, end=4),
        dict(id='last', kind='ending', round=1, measure=2, start=2, end=4),
    ]
    run = dict(piece=dict(title='Test'), segments=[dict(seed=32)], notes=[[60, 0, 2, 0]],
               bass=[[0, 0, 1], [2, 1, 1]], rounds=[0], length=4, closed=False,
               heardUntil=1.98, source='generated', targets=targets)
    return dict(runId=str(uuid4()), revision=0, checkpoint='a'*64, run=run,
                marks=dict(one=dict(rating='good', note='yes'),
                           join=dict(rating='bad', note=''),
                           last=dict(rating=None, note='Only a comment.')))


class TestStore(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server = cls.server = serve.Server(('127.0.0.1', 0), Handler)
        server.host = f'127.0.0.1:{server.server_port}'
        server.info = dict(checkpoint='a'*64, model='b'*64, source='player-test')
        cls.thread = Thread(target=server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.thread.join()
        cls.server.server_close()

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = self.server.training_dir = Path(tmp.name)
        self.data = sample()
        self.detail = 'runs/' + self.data['runId']

    def call(self, path='save', data=None, status=200, **headers):
        post = data is not None
        if post:
            headers = {'Origin': 'http://' + self.server.host, 'Content-Type': 'application/json', **headers}
            data = data if isinstance(data, bytes) else json.dumps(data).encode()
        conn = HTTPConnection(self.server.host, timeout=5)
        try:
            conn.request('POST' if post else 'GET', store.PREFIX + path, data,
                         {k:v for k,v in headers.items() if v is not None})
            reply = conn.getresponse()
            self.assertEqual(reply.getheader('Content-Type'), 'application/json')
            self.assertEqual(reply.getheader('Cache-Control'), 'no-store')
            self.assertIsNone(reply.getheader('Access-Control-Allow-Origin'))
            content = json.loads(reply.read())
            self.assertIn(reply.status, status if isinstance(status, tuple) else (status,), content)
            self.assertEqual(content['ok'], reply.status == 200)
            return content
        finally:
            conn.close()

    def rows(self, name):
        data = (self.directory / 'export' / (name + '.jsonl')).read_text()
        return [json.loads(line) for line in data.splitlines()]

    def test_snapshot_and_clear(self):
        self.assertEqual(self.call('runs')['runs'], [])
        self.call(self.detail, status=404)
        first = self.call(data=self.data)
        self.assertEqual(first, self.call(data=self.data))
        self.assertEqual(first['marked'], 3)
        self.assertEqual((first['good'], first['bad'], first['notes']), (1, 1, 2))
        self.assertEqual(self.call(self.detail)['run'], self.data['run'])
        self.call(data=dict(self.data, marks={}), status=409)
        second = dict(self.data, revision=2, marks=dict(one=dict(rating=None, note='')))
        self.call(data=second)
        self.assertEqual(self.call(data=self.data, status=409)['revision'], 2)
        self.assertEqual(self.call(self.detail)['marks'], {})
        self.assertEqual(self.call('runs')['runs'][0]['marked'], 0)
        self.assertEqual(store.export(self.directory), dict(runs=1, labels=0, eligible=0, retractions=3))
        self.assertTrue(all(r['cleared'] and not r['eligible'] for r in self.rows('retractions')))

    def test_only_heard_generated_ratings_are_eligible(self):
        first = self.call(data=self.data)
        self.assertEqual(store.export(self.directory), dict(runs=1, labels=3, eligible=1, retractions=0))
        self.assertEqual(self.rows('eligible')[0]['target']['id'], 'one')
        self.assertEqual(self.rows('runs')[0]['run'], self.data['run'])
        row = self.rows('labels')[-1]
        self.assertFalse(row['eligible'])
        self.assertIsNone(row['rating'])
        self.assertEqual(row['note'], 'Only a comment.')
        self.assertEqual(row['model'], self.server.info['model'])
        self.assertEqual(row['markedAt'], first['createdAt'])
        self.data['run'].update(heardUntil=4, closed=True)
        self.data['revision'] += 1
        self.data['marks']['one']['rating'] = 'bad'
        self.call(data=self.data)
        replay = sample()
        replay['run'].update(heardUntil=4, source='replay')
        self.call(data=replay)
        self.assertEqual(store.export(self.directory), dict(runs=2, labels=6, eligible=2, retractions=1))
        self.assertTrue(all(r['source'] == 'generated' and r['rating'] == 'bad' for r in self.rows('eligible')))
        self.assertEqual(self.rows('retractions')[0]['priorRating'], 'good')
        self.data['run']['heardUntil'] = 1
        self.call(data=dict(self.data, revision=2), status=409)

    def test_local_only(self):
        for headers in ({'Origin': None}, {'Origin': 'null'}, {'Origin': 'https://example.com'},
                        {'Host': 'example.com'}, {'Sec-Fetch-Site': 'cross-site'}):
            self.call(data=self.data, status=403, **headers)
        self.call('runs', Origin='http://127.0.0.1:1111', status=403)
        self.call('runs', Host='example.com', status=403)
        self.call(data=self.data, status=415, **{'Content-Type': 'text/plain'})
        self.call(data=b'{}', status=413, **{'Content-Length': str(store.LIMIT+1)})
        self.assertEqual(list(self.directory.iterdir()), [])

    def test_malformed(self):
        self.call(data=dict(self.data, checkpoint='wrong'), status=409)
        for body in (b'{', b'{"run":1,"run":2}', dict(self.data, revision=True),
                     dict(self.data, runId='not-an-id'), dict(self.data, marks={'unknown': {}}),
                     dict(self.data, marks={'one': dict(rating='neutral')}),
                     dict(self.data, marks={'one': dict(note='x'*8193)}),
                     dict(self.data, run=dict(self.data['run'], length=float('nan')))):
            self.call(data=body, status=400)
        for change in (dict(round=0), dict(measure=-1), dict(id='two'), dict(kind='section'), dict(end=0)):
            self.data['run']['targets'][0] = dict(sample()['run']['targets'][0], **change)
            self.call(data=self.data, status=400)
        self.assertEqual(self.call('runs')['runs'], [])

    def test_arrival_order(self):
        def post(rev):
            data = dict(self.data, revision=rev, marks={'one': dict(note=str(rev))})
            self.call(data=data, status=(200, 409))

        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(post, [4, 1, 7, 3, 0, 5, 2, 6]))
        result = self.call(self.detail)
        self.assertEqual(result['revision'], 7)
        self.assertEqual(result['marks']['one']['note'], '7')


if __name__ == '__main__':
    unittest.main()
