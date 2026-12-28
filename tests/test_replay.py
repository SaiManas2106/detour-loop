"""Only offline evidence. No account, external request or private database."""
import unittest
from unittest.mock import patch

import desk
from tools import replay, watch


class ReplayTests(unittest.TestCase):
    def test_exact_record_replays_without_gateway(self):
        with patch.object(desk.gateway, 'search', side_effect=AssertionError('Network attempt')):
            runs = replay.observations(desk.read('sprite-trace.json'))
        self.assertEqual(len([s for series in runs.values() for s in series]), 20)
        early, pair, elapsed, later = runs['maverick']
        self.assertEqual(early['connector'], 'connected')
        self.assertEqual(pair['status'], 'loop')
        self.assertEqual(elapsed['connector'], 'idle')
        self.assertEqual(later['connector'], 'cached')
        self.assertNotIn('Wood Island', str(elapsed))
        self.assertIn('Wood Island', later['revision'])

    def test_detects_altered_rank_and_hold(self):
        for field in ('hits', 'held'):
            with self.subTest(field=field):
                trace = desk.read('sprite-trace.json')
                if field=='hits':
                    trace[0]['hits'][0]['score'] += 0.1
                else:
                    trace[0]['held'] += ['m05']
                with self.assertRaises(ValueError):
                    replay.observations(trace)

    def test_recorded_benchmarks_and_standalone_html(self):
        output = replay.page()
        self.assertIn("connect-src 'none'", output)
        self.assertIn('id="recording"', output)
        self.assertNotIn('src="/', output)
        self.assertNotIn('href="/', output)
        self.assertNotIn('pcsk_', output)

    def test_south_station_open_ends_and_old_notice(self):
        record = desk.read('south-station.json')
        result = watch.review(record['notices'],record['at'],record['scope'])
        self.assertEqual(result,record)
        self.assertEqual(result['status'],'possible')
        self.assertFalse(result['conflicts'])
        self.assertEqual({(e['from'],e['to']) for e in result['possible']},
                         {('901','918'),('918','901')})
        self.assertEqual([x['id'] for x in result['notices'] if x['disposition']=='stale_open'],
                         ['1017299'])
