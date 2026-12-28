"""Metamorphic checks. Generated wording exercises logic, not real-world accuracy."""
from itertools import product
from random import Random
import unittest

import engine
from tools import editor_search
from tools import transfer

def notice(lift, text='', **kwargs):
    row=dict(id='N'+str(lift),lift=str(lift),header='Central Elevator '+str(lift)+' unavailable.',
             text=text,modified=100,start=100,end=200,closed=None)
    row.update(kwargs)
    return row

def pairs(records):
    return {(r['from'],r['to']) for r in records}

class GeneralizationChecks(unittest.TestCase):
    def test_all_timing_combinations(self):
        periods={'active':{},'open':{'end':None},'expired':{'end':150},
                 'closed':{'closed':150},'scheduled':{'start':151},'missing':{'start':None},
                 'unpublished':{'modified':151},'invalid':{'start':145,'end':144}}
        for a,b in product(periods,repeat=2):
            rows=[notice(501,'Take elevator 502.',**periods[a]),notice(502,'Take elevator 501.',**periods[b])]
            result=engine.inspect(rows,150)
            with self.subTest(a=a,b=b):
                self.assertEqual(len(result['conflicts']),2 if a==b=='active' else 0)
                self.assertEqual(len(result['possible']),2 if {a,b}<={'active','open'} and 'open' in (a,b) else 0)

    def test_header_only_explicit_instruction(self):
        target=notice(951)
        for prefix,expected in [('Use nearby',True),('Do not use',False),('Maintenance on',False)]:
            row=notice(734,header=f'Central elevator 734 unavailable. {prefix} lift 951.')
            result=engine.inspect([row,target],150)
            self.assertEqual(bool(result['conflicts']),expected)
            if expected:
                edge=result['conflicts'][0]
                self.assertEqual(edge['field'],'header')
                self.assertEqual(row['header'][edge['offset']:edge['offset']+edge['length']],'951')

    def test_rotation_and_branch_invariance(self):
        rnd=Random(58321)
        for _ in range(250):
            ids=rnd.sample(range(100,999),rnd.randint(3,6))
            rows=[notice(a,f'To board the Green Line, use elevator {b} or 9999.')
                  for a,b in zip(ids,ids[1:]+ids[:1])]
            rows.append(notice(ids[0],'Use lift 9998.',modified=151))
            rnd.shuffle(rows)
            before=engine.inspect(rows,150)
            self.assertEqual(before['status'],'loop')
            self.assertEqual(before['unverified'],['9999'])
            self.assertEqual(pairs(before['conflicts']),{(str(a),str(b)) for a,b in zip(ids,ids[1:]+ids[:1])})
            self.assertEqual({e['use'] for e in before['conflicts']},{'board'})
            after=engine.inspect(rows,151)
            self.assertEqual(after['status'],'conflict')
            self.assertEqual(len(after['conflicts']),len(ids)-1)
            self.assertNotIn('9998',str(before))
            self.assertEqual(engine.inspect(rows[::-1],150),before)

    def test_warning_lists_and_scope(self):
        for phrase in ['Avoid lifts 302 and 303.', 'Elevators 302 and 303 are both unavailable.',
                       'Do not use lift 302 or 303.', 'Lift 302 is out of order.']:
            refs=engine.references(phrase+' Instead, use lift 304.')
            self.assertEqual([r['to'] for r in refs],['304'])

    def test_query_sets_disjoint(self):
        first,_=editor_search.questions()
        second,_=editor_search.questions(True)
        for key in ('id','query'):
            self.assertFalse({x[key] for x in first}&{x[key] for x in second})

    def test_elapsed_targets_regression(self):
        report=transfer.compare(transfer.load())
        self.assertEqual(report['metrics']['review']['fp'],0)
        self.assertEqual(report['metrics']['review']['fn'],0)
