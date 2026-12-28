import unittest
from engine import annotate, references, inspect, CASES
from desk import ADVISORIES, DRAFTS

def scene(k, step):
    return inspect([r for r in ADVISORIES if r['station']==k],CASES[k]['times'][step])

class EditorChecks(unittest.TestCase):
    def test_shared_alias_remains_ambiguous_with_one_notice(self):
        state=scene('quincy-adams',0)
        line=next(x for x in DRAFTS if x['id']=='q03')
        self.assertEqual(annotate(state,'quincy-adams',[line])[0]['action'],'review')

    def test_place_alone_needs_an_access_instruction_for_a_hold(self):
        examples=['Use the ticket machine at the busway.', 'Take a bus from Lewis Courtyard.',
                  'Use the Lewis Courtyard entrance.', 'Take the busway lift.']
        actions=annotate(scene('maverick',1),'maverick',
                         [dict(id=str(i),text=x) for i,x in enumerate(examples)])
        self.assertEqual([x['action'] for x in actions],['review','review','hold','hold'])

    def test_shuttle_advice_requires_two_affirmative_sources(self):
        example=scene('maverick',3)
        self.assertEqual(example['status'],'updated')
        self.assertIsNone(inspect(example['notices'][:1],example['at'])['revision'])
        for text in ['There is no shuttle.', 'No shuttle bus is available.', 'Ask about the shuttle.']:
            with self.subTest(text=text):
                rows=[dict(n,text=text) for n in example['notices']]
                self.assertIsNone(inspect(rows,example['at'])['revision'])

    def test_excluded_target(self):
        for phrase in ['instead of',', not',', rather than']:
            self.assertEqual([x['to'] for x in references(f'Take elevator 966 {phrase} lift 965.')],['966'])
        self.assertFalse(list(references('Elevator 965 is currently unavailable.')))

    def test_address_warning_and_alias(self):
        texts=['Stop at 966 Main St.', 'Lift 965 is unavailable.', 'Avoid using the Lewis Courtyard entrance.',
               'Ask the busway cashier.', 'Take lift 966.']
        lines=annotate(scene('maverick',1),'maverick',[dict(id=str(i),text=x) for i,x in enumerate(texts)])
        self.assertEqual([n['action'] for n in lines],['unchanged','unchanged','review','review','hold'])

    def test_expired_or_withdrawn_never_clears_previously_held_copy(self):
        for station in ('chinatown','assembly','quincy-adams','wonderland'):
            docs=[x for x in DRAFTS if x['station']==station]
            held={x['id'] for x in annotate(scene(station,1),station,docs) if x['action']=='hold'}
            self.assertTrue(held)
            for i in [2,3]:
                for d in annotate(scene(station,i),station,docs):
                    if d['id'] in held:
                        self.assertIn(d['action'],('hold','review'))

    def test_cross_station_exit_only(self):
        self.assertEqual({e['use'] for e in scene('chinatown',1)['conflicts']},{'exit'})
        self.assertIn('891',scene('chinatown',3)['unverified'])

    def test_an_alternative_is_not_verified(self):
        self.assertEqual(scene('wonderland',1)['unverified'],['702'])
