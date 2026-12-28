"""Offline tests with only miniature synthetic readers, temporary exports and fake votes."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
TRAINING = Path(os.environ.get('CONTINUONET_TRAINING', HERE)).resolve()
sys.path[:0] = [str(HERE), str(TRAINING)]
import prepare as p
import store

A = 'C3*4 D3*4 E3*4 F3*4'
B = 'E3*4 C3*4 F3*4 G3*4'
CATALOG = [dict(work='a', split='development', basses=[A, 'F3*4 D3*4 B2*4']),
           dict(work='b', split='holdout', basses=[B])]


class PrepareTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.adapter = self.root/'adapter'
        self.player = self.root/'player'
        self.adapter.mkdir()
        (self.player/'r999').mkdir(parents=True)
        files = {'reader.py': b'# synthetic reader'}
        ledger = {k: p.digest(v) for k, v in files.items()}
        ck = p.digest(json.dumps(ledger, sort_keys=True).encode())
        meta = dict(entry='reader.round999', files=ledger, sha256=ck)
        files['r999/manifest.json'] = p.encode(meta)
        with ZipFile(self.player.with_suffix('.zip'), 'w') as z:
            for k, v in files.items():
                z.writestr(k, v)
                (self.player/k).write_bytes(v)
        model = p.digest(self.player.with_suffix('.zip').read_bytes())
        bridge = b"""import json, reader
def realize(data):
    seed = json.loads(data)['seed']
    return json.dumps(dict(seed=seed,sha256='1'*64,length=4,bass=[0,1,2,3],
                           notes=[[60+i+seed%10,i,i+.6,0] for i in range(4)]))
"""
        (self.adapter/'bridge.py').write_bytes(bridge)
        (self.adapter/'organ_return.py').write_text('# empty')
        (self.adapter/'audio.js').write_text("""export class Performance {
          add(r,step) {
            this.notes=r.notes; this.length=r.length; this.rounds=[0]; this.closed=step.last;
            this.bass=r.bass.map((t,i)=>[t,i,1]);
          }
        }""")
        (self.adapter/'map.mjs').write_bytes((TRAINING/'map.mjs').read_bytes())
        self.info = dict(bridge=p.digest(bridge), model=model, session='b'*64, source='player',
                         checkpoint=ck, training=True)
        (self.adapter/'checkpoint.json').write_bytes(p.encode(self.info))
        self.plan = p.freeze(CATALOG, self.adapter)
        here = patch.object(p, 'HERE', TRAINING)
        here.start()
        self.addCleanup(here.stop)

    def make(self, text=A, seed=1, marks=None):
        piece = dict(notes=p.parse(text), instrument='organ', key='C', meter='4/4', seed=27, passes=1)
        step = dict(seed=seed, input=dict(text=text, seed=seed, key='C', instrument='organ'),
                    last=True, start=0, end=4, count=4, rounds=1, sha256='1'*64)
        run = dict(source='generated', piece=piece, adapter=self.info['bridge'], session=self.info['session'],
                   count=4, segments=[step], length=4, completed=True, closed=True, finished=True,
                   heardUntil=4, rounds=[0], bass=[[i,i,1] for i in range(4)],
                   notes=[[60+i+seed%10,i,i+.6,0] for i in range(4)])
        code = """import fs from 'node:fs';import {targets} from './map.mjs';
                  console.log(JSON.stringify(targets(JSON.parse(fs.readFileSync(0,'utf8')))))"""
        run['targets'] = json.loads(subprocess.check_output(['node', '--input-type=module', '-e', code],
                                     input=p.encode(run), cwd=self.adapter))
        return dict(runId=str(uuid4()), revision=1, checkpoint=self.info['checkpoint'], run=run,
                    marks={'r1-m1': dict(rating='good')} if marks is None else marks)

    def export(self, *inputs):
        for row in inputs:
            self.assertEqual(store.save(self.root, self.info, row)[0], 200)
        store.export(self.root)
        return p.snapshot(self.root/'export')[0]

    def prepare(self, data):
        return p.examples(data, self.plan, self.player, self.adapter)

    def lasso(self, sample, ids, rating='good', scope='notes', note=''):
        run = sample['run']
        notes = [run['notes'][i] for i in ids]
        target = dict(id='lasso-' + str(uuid4()), kind='lasso', label='Lasso', scope=scope,
                      round=1, measure=1+ids[0], start=min(n[1] for n in notes),
                      end=max(n[2] for n in notes), noteIndices=ids)
        run['targets'].append(target)
        sample['marks'][target['id']] = dict(rating=rating, note=note)
        return target

    def test_r175_undo_preserves_plan_and_take_identity(self):
        old, _, new = store.R175_CONTROLS
        self.info.update(session=old, lasso=True)
        (self.adapter/'checkpoint.json').write_bytes(p.encode(self.info))
        self.plan = p.freeze(CATALOG, self.adapter, lasso=True)
        first = self.make(seed=1, marks={})
        self.lasso(first, [0])
        self.info.update(session=new)
        second = self.make(seed=2, marks={})
        self.lasso(second, [2])
        records, omitted = self.prepare(self.export(first, second))
        self.assertEqual((len(records), omitted), (2, 0))
        self.assertEqual({r['session'] for r in records}, {old, new})
        first['revision'] += 1
        first['run']['session'] = new
        self.assertEqual(store.save(self.root, self.info, first)[0], 409)
        first['run']['session'] = 'c'*64
        with self.assertRaisesRegex(ValueError, 'Different training session'):
            store.save(self.root, self.info, first)

    def test_exact_lassos_keep_gaps_and_do_not_duplicate_one_rating(self):
        plan = p.freeze(CATALOG, self.adapter, lasso=True)
        sample = self.make(marks={'r1-m4': dict(rating='bad')})
        outer = self.lasso(sample, [0,2], scope='transition', note='private')
        self.lasso(sample, [1], rating='bad')
        self.lasso(sample, [3], rating=None, note='ungraded')
        data = self.export(sample)
        legacy, _ = self.prepare(data)
        self.assertEqual([r['target']['id'] for r in legacy], ['r1-m4'])
        self.plan = plan
        rows, blocked = self.prepare(data)
        self.assertEqual((len(rows), blocked), (2,0))
        selected = {r['rating']: r for r in rows}
        self.assertEqual(selected['good']['target'], outer)
        self.assertEqual(selected['good']['selectedNotes'], [sample['run']['notes'][i] for i in (0,2)])
        self.assertEqual(selected['bad']['selectedNotes'], [sample['run']['notes'][1]])
        self.assertNotIn('private', str(rows))
        self.assertNotIn('ungraded', str(rows))
        # The unheard context is never graded but still has to match the issued schedule.
        data['runs'][0]['run']['notes'][3][0] += 12
        with self.assertRaisesRegex(ValueError, 'replay failed'):
            self.prepare(data)

    def test_lasso_shared_note_overlaps_only_and_clear(self):
        self.plan = p.freeze(CATALOG, self.adapter, lasso=True)
        first = self.make(marks={})
        self.lasso(first, [0,2])
        self.lasso(first, [1,2], rating='bad')
        extra = self.lasso(first, [3], rating='bad')
        after = deepcopy(first)
        after.update(revision=2)
        del after['marks'][extra['id']]
        after['run']['targets'].pop()
        data = self.export(first,after)
        self.assertEqual(len(data['retractions']), 1)
        review = []
        result = p.examples(data, self.plan, self.player, self.adapter, review=review)
        self.assertEqual(result, ([],2))
        self.assertEqual(len(review), 1)
        self.assertFalse(review[0]['fit'])
        self.assertEqual(sorted(r['target']['noteIndices'] for r in review[0]['judgments']), [[0,2],[1,2]])

    def test_lasso_hearing_threshold_and_ending(self):
        self.plan = p.freeze(CATALOG, self.adapter, lasso=True)
        sample = self.make(marks={})
        sample['run'].update(heardUntil=3.59, completed=False)
        self.lasso(sample, [0,2], scope='ending')
        self.lasso(sample, [1], scope='measure')
        self.lasso(sample, [3])
        data = self.export(sample)
        self.assertEqual(len(data['eligible']),2)
        rows, blocked = self.prepare(data)
        self.assertEqual(([r['target']['noteIndices'] for r in rows],blocked), ([[1]],0))

    def test_lasso_invalid_and_moved_contacts(self):
        info = dict(self.info,lasso=True)
        with self.assertRaisesRegex(ValueError, 'Draw a lasso'):
            store.save(self.root,info,self.make())
        first = self.make(marks={})
        target = self.lasso(first,[0,2])
        for ids in [[],[2,0],[0,2,2],[-1,2],[0,4],[False,2],[0,2.0]]:
            with self.assertRaises(ValueError):
                store.validate_lassos(dict(first['run'],targets=first['run']['targets'][:-1]+[dict(target,noteIndices=ids)]))
        self.assertEqual(store.save(self.root,info,first)[0],200)
        first['revision'] += 1
        target['noteIndices'] = [0,1,2]
        self.assertEqual(store.save(self.root,info,first)[0],409)
        target['noteIndices'] = [0,2]
        target['scope'] = 'transition'
        self.assertEqual(store.save(self.root,info,first)[0],200)
        self.assertEqual(len(self.export()['retractions']),1)

    def test_custom_development_keeps_unseen_work_and_protects_held_motion(self):
        self.plan = p.freeze(CATALOG, self.adapter, custom=True)
        fresh = self.make('F3*4 C3*4 A2*4 E3*4')
        held_variant = self.make('E3*2 C3*4 F3*6 G3*4',seed=2)
        rows,blocked = self.prepare(self.export(fresh,held_variant))
        self.assertEqual(blocked,0)
        self.assertEqual([(r['runId'],r['work'],r['split']) for r in rows],
                         [(fresh['runId'],'custom','development')])

    def test_cli_reconciles_corrections_and_separates_held_answers(self):
        catalog = self.root/'catalog.json'
        catalog.write_bytes(p.encode(CATALOG))
        plan = self.root/'plan.json'
        base = ['--adapter', str(self.adapter)]
        cmd = ['prepare.py','plan',*base, '--catalog',str(catalog),'--out',str(plan)]
        with patch.object(sys,'argv',cmd), redirect_stdout(StringIO()) as log:
            p.main()
        sealed = log.getvalue().strip()
        before = self.make(marks={'r1-m1':dict(rating='good'), 'r1-m4':dict(rating='bad')})
        after = dict(before, revision=5, marks={'r1-m1':dict(rating='bad',note='private correction'),
                                             'r1-m3':dict(note='comment only')})
        held = self.make(B, seed=2, marks={'r1-ending':dict(rating='good')})
        data = self.export(before, after, held)
        self.assertEqual(len(data['retractions']), 2)
        out = self.root/'out'
        cmd = ['prepare',*base,'--directory',str(self.root),'--player',str(self.player),'--plan',str(plan),
               '--digest',sealed,'--out',str(out)]
        with patch.object(sys, 'argv', ['prepare', *cmd]), redirect_stdout(StringIO()):
            p.main()
        dev = p.decode((out/'development.jsonl').read_bytes())
        self.assertEqual((dev['revision'], dev['rating'], dev['target']['kind']), (5,'bad','measure'))
        self.assertNotIn('private correction', str(dev))
        self.assertEqual(p.decode((out/'holdout.jsonl').read_bytes())['target']['kind'], 'ending')
        plan.write_bytes(plan.read_bytes() + b' ')
        with self.assertRaisesRegex(ValueError, 'Plan changed'), patch.object(sys,'argv',['prepare',*cmd]):
            p.main()

    def test_omit_unheard_replays_reserved_and_unlisted(self):
        replay = self.make()
        replay['run'].update(source='replay', segments=[])
        unfinished = self.make()
        unfinished['run'].update(completed=False, heardUntil=.99)
        paused = self.make(marks={'r1-ending': dict(rating='bad')})
        paused['run'].update(heardUntil=3.9995)
        reserved_input = self.make()
        reserved_input['run']['segments'][0]['input']['seed'] = 531607
        unknown = self.make('A2*4 F3*4 E3*4 G3*4')
        data = self.export(replay, unfinished, paused, reserved_input, self.make(seed=531607), unknown)
        self.assertEqual(self.prepare(data), ([],0))

    def test_early_stop_keeps_finished_scopes(self):
        for endless in (True, False):
            sample = self.make(marks={k:dict(rating='good') for k in ('r1-m1','r1-m2-r1-m3','r1-m4')})
            run = sample['run']
            run.update(completed=False, heardUntil=2.5)
            if endless:
                run.update(finished=False, closed=False)
                run['segments'][0].update(last=False)
                run['segments'][0]['input']['finish'] = 'C3*4 D3*4'
                run['targets'] = [t for t in run['targets'] if t['kind'] != 'ending']
                run['piece'].update(passes=0)
            # Each export is evaluated independently.
            saved = self.root
            self.root = saved/str(endless)
            rows, blocked = self.prepare(self.export(sample))
            self.root = saved
            self.assertEqual((len(rows),blocked), (2,0))
            self.assertEqual([r['target']['kind'] for r in rows], ['measure','transition'])
            self.assertTrue(all(r['targetCompleted'] and not r['takeCompleted'] for r in rows))

    def test_ending_needs_last_release_and_completed_take(self):
        marks = {'r1-ending':dict(rating='good')}
        no_release = self.make(marks=marks)
        no_release['run']['notes'][-1][2] = 4.1
        incomplete = self.make(marks=marks)
        incomplete['run']['completed'] = False
        self.assertEqual(self.prepare(self.export(no_release,incomplete)), ([],0))

    def test_early_development_marks_excluded(self):
        old = '2000-01-01T00:00:00+00:00'
        data = self.export(self.make())
        data['runs'][0]['createdAt'] = old
        self.assertEqual(self.prepare(data), ([],0))
        data = self.export()
        for k in ('eligible','labels'):
            data[k][0]['markedAt'] = old
        self.assertEqual(self.prepare(data), ([],0))

    def test_overlap_duplicate_and_adjacency(self):
        marks = {k: dict(rating='good') for k in ('r1-m1','r1-m1-r1-m2','r1-m2','r1-m3','r1-ending')}
        data = self.export(self.make(marks=marks), self.make(marks={'r1-m3':dict(rating='bad')}))
        rows, blocked = self.prepare(data)
        self.assertEqual((blocked, [r['target']['id'] for r in rows]), (5, ['r1-ending']))
        self.assertEqual(p.conflicts([dict(takeDigest='t', windowDigest=k, target=dict(start=i,end=i+1))
                                      for i,k in enumerate('ab')]), set())

    def test_review_keeps_scopes_distinct_without_inflating_evaluation(self):
        first = self.make(marks={'r1-m1':dict(rating='bad'), 'r1-m2':dict(rating='good'),
                                 'r1-m1-r1-m2':dict(rating='good')})
        corrected = dict(first, revision=4, marks={
            'r1-m1':dict(rating='good'), 'r1-m1-r1-m2':dict(rating='bad', note='private annotation'),
            'r1-m3':dict(note='comment only'), 'r1-m4':dict(rating='bad'),
            'r1-ending':dict(rating='good')})
        held = self.make(B,seed=2,marks={'r1-m4':dict(rating='good'), 'r1-ending':dict(rating='bad')})
        data = self.export(first,corrected,held)
        review = []
        rows, blocked = p.examples(data, self.plan, self.player, self.adapter, review=review)
        self.assertEqual((rows, blocked), ([],6))
        self.assertEqual(len(review),2)
        self.assertTrue(all(g['fit'] is False for g in review))
        judgments = [r for group in review for r in group['judgments']]
        self.assertEqual({r['target']['id']:r['rating'] for r in judgments},
                         {'r1-m1':'good','r1-m1-r1-m2':'bad','r1-m4':'bad','r1-ending':'good'})
        self.assertTrue(all(r['use']=='context only' and r['revision']==4 for r in judgments))
        self.assertNotIn(held['runId'], str(review))
        self.assertNotIn('private annotation', str(review))
        self.assertNotIn('comment only', str(review))

    def test_join_links_adjacent_measures_without_merging_their_votes(self):
        marks = {'r1-m3':dict(rating='good'), 'r1-m3-r1-m4':dict(rating='bad'),
                 'r1-m4':dict(rating='good'), 'r1-ending':dict(rating='bad')}
        for done in (True,False):
            sample = self.make(marks=marks)
            sample['run']['completed'] = done
            saved = self.root
            self.root = saved/str(done)
            data = self.export(sample)
            self.root = saved
            groups = []
            rows, blocked = p.examples(data, self.plan, self.player, self.adapter, review=groups)
            self.assertEqual((rows,blocked,len(groups)), ([],3+int(done),1))
            judgments = groups[0]['judgments']
            self.assertEqual({r['target']['id']:r['rating'] for r in judgments},
                             {k:v['rating'] for k,v in marks.items() if done or k!='r1-ending'})
            self.assertEqual(len({r['labelDigest'] for r in judgments}),blocked)

    def test_review_withholds_transitive_held_connections_and_respects_adjacency(self):
        def row(take, start, end, window, split='development'):
            return dict(takeDigest=take, target=dict(start=start,end=end), windowDigest=window, split=split)
        linked = [row('first',0,1,'one'),row('first',.75,1.25,'bridge'),
                  row('first',1,2,'two'),row('other',4,5,'two'),
                  row('other',4.8,5.1,'held','holdout')]
        separate = row('first',2,3,'three')
        review = []
        self.assertEqual(p.separate(linked+[separate],review),([separate],len(linked)))
        self.assertEqual(review,[])
        self.assertEqual(p.conflict_groups(linked),[list(range(5))])

    def test_scope_and_grouping(self):
        shifted = 'D3*2 E3*2 F#3:6*2 G3*2'
        self.assertEqual(p.contour(p.parse(shifted)), p.contour(p.parse(A)))
        data = self.export(self.make(shifted,marks={'r1-m1-r1-m2':dict(rating='bad')}))
        row = self.prepare(data)[0][0]
        self.assertEqual(row['work'], 'a')
        self.assertEqual(row['target'], data['eligible'][0]['target'])
        for fragment in [shifted, 'G3*1 A3*2 B3*1', 'G3*1 E3*2 C3*4']:
            with self.assertRaisesRegex(ValueError,'Shared bass'):
                p.freeze([CATALOG[0], dict(CATALOG[1], basses=[fragment])], self.adapter)

    def test_prior_exposure_retires_whole_held_family(self):
        data = self.export(self.make(B, marks={}), self.make(B,seed=3))
        data['runs'][0]['createdAt'] = '2000-01-01T00:00:00+00:00'
        self.assertEqual(self.prepare(data), ([],0))
        data['runs'][0]['run']['piece']['notes'] = p.parse('F3*2 D3*1 G3*3')
        self.assertEqual(self.prepare(data), ([],0))

    def test_reject_mixed_labels_and_unverified_performance(self):
        data = self.export(self.make())
        for which, patcher in [
            ('labels', lambda x: x.update(revision=0)),
            ('eligible', lambda x: x.update(rating='bad')),
            ('runs', lambda x: x['run'].update(adapter='3'*64)),
            ('runs', lambda x: x['run']['segments'][0].update(sha256='0'*64)),
            ('runs', lambda x: x['run']['notes'][0].__setitem__(0, 15)),
            ('runs', lambda x: x['run']['piece']['notes'][0].update(step=28)),
            ('labels', lambda x: x['target'].update(end=1.000001)),
            ('labels', lambda x: x.update(heardUntil=2)),
        ]:
            bad = deepcopy(data)
            patcher(bad[which][0])
            with self.assertRaises(ValueError):
                self.prepare(bad)
        for table in ('runs','labels','eligible'):
            bad = deepcopy(data)
            bad[table].append(bad[table][0])
            with self.assertRaises(ValueError):
                self.prepare(bad)
        (self.adapter/'audio.js').write_text('changed')
        with self.assertRaisesRegex(ValueError, 'Adapter changed'):
            self.prepare(data)


if __name__ == '__main__':
    unittest.main()
