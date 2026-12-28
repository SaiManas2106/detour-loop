import unittest

from station_watch import read_guide, reconcile, references, overview


def station(slug, key, direct="out", indexed="listed", kind="lift"):
    return dict(name=slug.title(), slug=slug, assets=[
        dict(type=kind, id=key, direct=direct, indexed=indexed)
    ])


class WatchTests(unittest.TestCase):
    def test_explicit_series_preserves_leading_zero_and_nested_markup(self):
        r = read_guide("<h1>A</h1><h3>OsV&nbsp;<b>009</b> a 010</h3>"
                       "<h4>OsV č. 251 / OsV 253</h4><th>Výtahů č. 251, 253</th>")
        self.assertEqual(["009", "251", "253"], r["literal"])
        self.assertEqual(["009", "010", "251", "253"], r["grouped"])
        self.assertEqual("h32,h42,th2", r["shape"])

    def test_no_expansion_or_dimensions(self):
        r = read_guide("<h1>A</h1><p>OsV 945</p><h3>OsV 126–129</h3>"
                       "<th>Výtah 1000 mm</th><h4>Plošina P 456</h4>")
        self.assertEqual(["126"], r["grouped"])

    def test_missing_heading_rejected(self):
        with self.assertRaises(ValueError):
            read_guide("<h3>OsV 305</h3>")

    def test_same_id_elsewhere_cannot_resolve_a_missing_guide(self):
        a,b = station("a","202"),station("b","202","listed","listed")
        rows = reconcile([a,b], {"b":dict(grouped=["202"])})
        self.assertEqual(1,len(rows))
        self.assertEqual(("a","disagree","whole guide"),
                         (rows[0]["slug"],rows[0]["reason"],rows[0]["scope"]))

    def test_incomplete_or_disputed_records_survive(self):
        a,b = station("a","201","out","out"),station("b","007","listed",None)
        c = station("c","100","listed","out")
        c["assets"].append(dict(id="100",type="lift",direct="out",indexed="out"))
        out = reconcile([a,b,c], {"c":dict(grouped=["100"])})
        self.assertEqual(["unavailable","incomplete","disagree"],[r["reason"] for r in out])
        self.assertEqual(("mixed","section"),(out[2]["direct"],out[2]["scope"]))

    def test_guide_only_and_platform_records(self):
        p = station("p","701",kind="platform")
        out = reconcile([p], {"p":dict(grouped=["002"])})
        self.assertEqual([("002","unlisted",None)],[(r["id"],r["reason"],r["direct"]) for r in out])

    def test_registered_ids_in_prose_and_cells_keep_their_source(self):
        html = ("<h1>A</h1><p>Osobní výtah ev. č. 096 v návaznosti na výtah ev.č. 097.</p>"
                "<h2>Výtah V 201</h2><p>Nákladním výtahem (NVD 332)</p>"
                "<th>Výtahů číslo 752 a číslo 756</th><td>Počet 4000</td>")
        result = references(html)
        self.assertEqual(["096","097","201","332","752","756"],result["grouped"])
        self.assertEqual(["p","h2","p","th"],[r["section"] for r in result["sections"]])
        self.assertEqual(sorted(range(1,5)),[r["position"] for r in result["sections"]])

    def test_avoid_accidental_codes_and_partial_inventory_numbers(self):
        html = ("<h1>A</h1><p>Výtah v 2020, zákon č. 106/1999</p><p>V 443, NVD 520</p>"
                "<td>Výtah ev. č. 803-3-774</td><p>Výtah v ulici 340</p>")
        self.assertEqual([],references(html)["grouped"])

    def test_comparison_reveals_disagreement_and_no_status_is_inferred(self):
        guides={"a":{"grouped":["101","111"]}}
        s=station("a","101","listed","out")
        base=reconcile([s],guides,compare=False)
        self.assertEqual([("111","unlisted")],[(r["id"],r["reason"]) for r in base])
        check=reconcile([s],guides)
        self.assertEqual(["disagree","unlisted"],[r["reason"] for r in check])
        self.assertEqual("listed",check[0]["direct"])
        self.assertEqual("out",check[0]["indexed"])

    def test_group_discrepancies_and_flags_without_double_counting_pages(self):
        rows = [dict(station("a","716"),path="/a"),dict(station("b","003"),path="/b")]
        result = overview(rows, {"a":dict(grouped=["716","717","718"])})["comparison"]
        self.assertEqual(2,result["pages"])
        self.assertEqual(2,len(result["flags"]))
        self.assertEqual(["717","718"],result["gaps"][0]["ids"])
        self.assertEqual("whole guide",result["flags"][1]["scope"])
