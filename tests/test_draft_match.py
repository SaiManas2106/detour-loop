"""Offline tests. The two recorded sets are development checks only."""
import json
from pathlib import Path
import unittest

from draft_match import select


DATA = Path(__file__).resolve().parents[1] / 'data'


def load(name):
    return json.loads((DATA / name).read_text(encoding='utf-8-sig'))


def choose(query, *lines):
    docs = {str(i): {'text': line} for i, line in enumerate(lines)}
    return [int(row['id']) for row in select(query, docs, [{'id': key} for key in docs])]


class DraftMatchTests(unittest.TestCase):
    def test_requests_more_specific_than_the_named_object(self):
        lines=('Take elevator 607 to the bridge.', 'Transfer at Civic Plaza.')
        for query in ('Which end of the bridge has elevator 607?',
                      'Where inside the bridge can I find lift 607?',
                      'Which lift does 607 replace?',
                      'Do I need a second fare to transfer at Civic Plaza?'):
            with self.subTest(query=query):
                self.assertEqual(choose(query,*lines),[])

    def test_all_known_hits_survive_both_prior_frozen_studies(self):
        from tools.lookup_eval import evaluate
        fresh=evaluate(final=True)
        self.assertEqual(sum(r["refined"]["questions"] for r in fresh.values()),90)
        self.assertEqual(sum(r["refined"]["correct"] for r in fresh.values()),69)
        self.assertEqual(sum(r["refined"]["extra"] for r in fresh.values()),0)
        self.assertTrue(all(not r["lost"] for r in fresh.values()))

    def test_recorded_development_sets(self):
        docs = {d['id']: d for d in load('bulletins.json')}
        for prompts, results in [('editor-queries.json', 'search-transfer.json'),
                                 ('editor-challenge.json', 'search-challenge.json')]:
            hits = load(results)['hits']
            for prompt in load(prompts):
                with self.subTest(prompt=prompt['id']):
                    selected = select(prompt['query'], docs, hits[prompt['id']])
                    self.assertCountEqual([row['id'] for row in selected], prompt['expected'])
                    self.assertLessEqual(len(selected), 2)
                    for row in selected:
                        self.assertEqual(set(row), {'id', 'evidence'})
                        self.assertTrue(row['evidence'])
                        self.assertEqual(row['evidence'], sorted(set(row['evidence'])))

    def test_lower_ranked_line_and_exact_identifier(self):
        lines = ('Use lift 325 to exit at the pier.', 'Use lift 32 to board.',
                 'Use elevator 32 to leave at the pier.')
        self.assertEqual(choose('Exit at the pier using lift 32', *lines), [2])
        self.assertEqual(choose('Lift 3 to the pier', *lines), [])
        self.assertEqual(choose('Exit at the pier using lift 32', *lines[:2]), [])

    def test_hybrid_order_deduplication_and_scope(self):
        docs = {key: {'text': 'Use the riverside lift.'} for key in ('x', 'y', 'z')}
        hits = [{'id': key} for key in ('y', 'y', 'x')]
        self.assertEqual(select('both riverside elevators', docs, hits),
                         [{'id': key, 'evidence': ['lift', 'riverside']} for key in ('y', 'x')])
        self.assertEqual(select('riverside elevators', docs, []), [])
        self.assertEqual(select('please tell me', docs, hits), [])

    def test_subject_overlap_does_not_supply_an_attribute(self):
        lines = ('Take lift 52 to the marina.', 'The fare desk can help.',
                 'Allow extra time for the journey.', 'The kiosk accepts cards.')
        for q in ['When does lift 52 return to service?', 'How wide is lift 52?',
                  'Marina parking fee', 'How much is a ticket?', 'How many extra minutes?',
                  'Can I pay with cash at the kiosk?', 'Is lift 52 open for bicycles?',
                  'What are the fare desk hours?', 'Does the kiosk accept debit cards?']:
            with self.subTest(query=q):
                self.assertEqual(choose(q, *lines), [])

    def test_distinguish_cost_help_and_sides_of_barrier(self):
        lines = ('Use the paid lobby.', 'Use the unpaid lobby.',
                 'The customer service desk can help with fares.')
        self.assertEqual(choose('Where can I ask about the price of a ticket?', *lines), [2])
        self.assertEqual(choose('Which lobby is before the ticket gates?', *lines), [1])
        self.assertEqual(choose('Which lobby is after the ticket gates?', *lines), [0])

    def test_fact_guards_and_combined_requests(self):
        lines = ('Use the Oak entrance for step-free access.', 'The bay shuttle serves the Red Line.',
                 'The customer service desk can help with fares.', 'Take the main lobby lift.')
        for request in ('Is fare help available after the final train?',
                        'Which door is nearest to the main lobby lift?',
                        'Can the main lobby lift accommodate two scooters?'):
            with self.subTest(request=request):
                self.assertEqual(choose(request, *lines), [])
        self.assertEqual(sorted(choose('Which line is affected and which entrance avoids stairs?', *lines)), [0, 1])

    def test_multipart_requests_and_unrelated_lookalikes(self):
        lines = ('Keep the street clear.', 'Board at Hill Street.', 'Exit onto Fern Street.')
        self.assertEqual(choose('Show the entry at Hill Street and the exit on Fern Street.',
                                *lines), [1, 2])
        self.assertEqual(choose('Board at Fern Street', *lines), [])
        self.assertEqual(choose('How can I board and exit on Fern Street?', *lines), [])
