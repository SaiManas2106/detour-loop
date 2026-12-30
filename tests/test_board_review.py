"""Independent checks for the structured evidence attached to a draft."""
from copy import deepcopy
from collections import Counter
import json
from unittest import TestCase

from tools import board_review as board


class BoardTests(TestCase):
    def test_followup_with_no_changes_carries_every_stop(self):
        pair = board.next_pair()
        self.assertEqual(pair["first"], board.locked()["second"])
        self.assertEqual(sorted(pair["first"]), sorted(pair["second"]))
        self.assertEqual(board.shift_evidence(), dict(shift_rows=12, shift_moved=66, shift_changed=0,
            shift_total=115, shift_stopped=16, shift_notes=12, shift_flagged=16, shift_unresolved=0,
            shift_routes=99, shift_omitted=16))
        actual = {k: board.handoff_facts(v) for k, v in board.samples().items()}
        self.assertEqual([(k, v["flagged"], v["notes"], v["omitted"]) for k, v in actual.items()],
                         [("ba", 17, 13, 16), ("shift", 16, 12, 16), ("prague", 3, 3, 2)])
        for row in actual.values():
            self.assertEqual(row["flagged"] + row["routes"], row["total"])

    def test_shift_keeps_duplicate_labels_cross_line_and_unknown_evidence(self):
        a = ["Operator", "A", "Same", "1", "X", "listed"]
        b = ["Operator", "B", "Same", "1", "X", "stopped"]
        c = ["Operator", "A", "Same", "2", "X", "listed"]
        refs = [row[:4] + ["Same"] for row in [a, a, b, c]]
        # a and c share an asset code in one source. The repeated draft still counts.
        first, second = [a, b, c], [a, b]
        tally = board.handoff_facts(dict(first=first, second=second, refs=refs))
        self.assertEqual(tally, dict(total=4, changed=0, stopped=1, unresolved=3,
                                    routes=0, notes=2, flagged=4, omitted=4))

    def test_existing_failures_and_new_report_counts(self):
        pair=board.locked()
        self.assertEqual(board.facts(pair), dict(board_size=115, board_first=17, board_old=0,
                                                board_changed=1, board_stopped=16, board_listed=98,
                                                board_rows=13, board_extra=12, board_missed=0, board_moved=69))
        self.assertEqual(len(pair["names"]),42)
        after={tuple(r[:4]): r for r in pair["second"]}
        delta=[(r,after[tuple(r[:4])]) for r in pair["first"] if r != after[tuple(r[:4])]]
        self.assertEqual(delta, [(["Emova","1","5","1","AN","stopped"],
                                  ["Emova","1","5","1","AN","listed"])])
        self.assertEqual({r[3]:r[4] for r in pair["second"] if r[2]=="502" and r[3] in ("1","4")},
                         {"4":"A1","1":"A4"})

    def test_key_does_not_depend_on_order_or_part_of_the_label(self):
        pair=board.locked()
        reports=deepcopy(pair)
        reports["second"].reverse()
        original, reordered=board.facts(pair),board.facts(reports)
        for key in ("board_changed","board_stopped","board_listed","board_first","board_old"):
            self.assertEqual(original[key],reordered[key])
        self.assertNotEqual(original["board_moved"],reordered["board_moved"])
        reports["second"].pop()
        with self.assertRaises(ValueError):
            board.facts(reports)
        reports=deepcopy(pair)
        reports["second"][0][4]="new"
        with self.assertRaises(ValueError):
            board.facts(reports)

    def test_pair_keeps_ambiguity_even_when_proposals_are_unique(self):
        sources=board.samples()
        b=sources["prague"]
        self.assertEqual((len(b["first"]),len(b["second"]),len(b["refs"])),(86,86,85))
        for side in ("first","second"):
            self.assertEqual(Counter(tuple(r[:4]) for r in b[side]).most_common(1),
                             [(("DPP","B","radlicka","417"),2)])
            self.assertTrue(any(r[3]=="012" and r[5]=="stopped" for r in b[side]))
            self.assertFalse(any(r[3]=="12" for r in b[side]))
        self.assertEqual(len(sources["ba"]["refs"]),115)

    def test_same_station_number_cannot_substitute_for_same_lift(self):
        pair=board.locked()
        a,b=pair["first"],pair["second"]
        self.assertEqual(a[18][1:],["1","13","3","A3","stopped"])
        self.assertEqual(b[18][1:],["1","13","1","A1","listed"])
        self.assertEqual(b[19],a[18])
        # A counterfactual swap may hide an actual change as well as invent one.
        pair["second"][19][-1]="listed"
        self.assertEqual(board.facts(pair)["board_changed"],2)
        pair["second"][18][-1]="stopped"
        self.assertEqual(board.facts(pair)["board_missed"],2)

    def test_union_retains_new_and_missing_references(self):
        a,b,c=(["Metro","A","01",id,"-","listed"] for id in ("12","012","13"))
        self.assertEqual([r[3] for r in board.proposals(dict(first=[a,b,b],second=[b,c]))],
                         ["12","012","13"])

    @staticmethod
    def fixture():
        lines=[dict(idLinea=n,nombre=str(n),fueraDeHorario=False,
                    estaciones=[dict(idEstacion=s,nombre=str(s),accesos=[])
                                for s in range(14+int(n==1))]) for n in range(1,7)]
        rows=lines[0]["estaciones"][0]["accesos"]
        rows.extend([dict(nombre="A4",descripcion="Ascensor N° 01: Andén 2",funcionando=False),
                     dict(nombre="C4",descripcion="Camino rodante N°4",funcionando=True)])
        return lines

    def test_preserve_zero_station_and_leading_zero_ignore_other_equipment(self):
        self.assertEqual(board.project(self.fixture()),
                         ([["Emova","1","0","01","A4","stopped"]],{"1/0":["1","0"]}))

    def test_unknowns_and_incomplete_operator_report(self):
        for mutation in (dict(nombre=" "),dict(funcionando=0),dict(funcionando="false"),
                         dict(descripcion="Ascensor con acceso a vía 2"),dict(descripcion="Ascensor 01a")):
            lines=self.fixture()
            lines[0]["estaciones"][0]["accesos"][0].update(mutation)
            with self.assertRaises(ValueError):
                board.project(lines)
        for mutation in (dict(nombre="A5"),dict(descripcion="Ascensor 2")):
            lines=self.fixture()
            rows=lines[0]["estaciones"][0]["accesos"]
            rows.append({**rows[0],**mutation})
            with self.assertRaises(ValueError):
                board.project(lines)
        lines=self.fixture()
        lines[0]["fueraDeHorario"]=True
        with self.assertRaises(ValueError):
            board.project(lines)
        with self.assertRaises(ValueError):
            board.project(self.fixture()[1:])

    def test_rebuild_keeps_the_complete_captured_data_offline(self):
        content=board.page(portable=True).decode()
        raw=content.split('id="reportsData">',1)[1].split('</script>',1)[0]
        self.assertEqual(json.loads(raw),board.samples())
        self.assertIn("connect-src 'none'",content)
        self.assertEqual(content.count("'sha256-"),4)
        for marker in ('src="/','href="/','/api/','fetch(','localStorage','sessionStorage','innerHTML',
                       'funcionando','descripcion','private-reviews','TR1-','DL1-'):
            self.assertNotIn(marker,content)
