import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import render
class TestRender(unittest.TestCase):
    def test_missing_optional(self):
        s=render.research("s4",4,"法說",[],[],False)
        self.assertIn("暫選",s)
        self.assertNotIn("article",s)
        self.assertIn("尚無可確認",s)
    def test_ranks(self):
        r=render.ranks([{"name":"測試","code":"1234","amount":10,"shares":1000}],"amount")
        self.assertIn("100.000%",r)
        self.assertIn("+10.00 億",r)
    def test_chart(self):
        self.assertNotIn("<svg",render.chart([],"pct20"))
        self.assertIn("<svg",render.chart([{"date":"2026-12-01","pct20":20},{"date":"2026-12-02","pct20":30}],"pct20"))
    def test_escaping(self):
        self.assertEqual(render.esc("<script>"),"&lt;script&gt;")
    def test_invalid_number(self):
        with self.assertRaises(ValueError):render.num(float("nan"))
    def test_pinned_template(self):
        import hashlib
        p=Path(__file__).resolve().parents[1]/"templates"/"2026-12-01.html"
        self.assertEqual(hashlib.sha1(p.read_bytes()).hexdigest(),"2106c371626072de5e50c9f4d0655b3ca5cc346f")

    def test_december_2_broker_coverage(self):
        import json
        data = json.loads((render.ROOT / "research/2026-12-02.json").read_text())
        index = data["broker_index"]
        self.assertEqual(len({row["url"] for row in index}), 21)
        self.assertEqual(sum("復盛應用" in row["name"] for row in index), 3)
        self.assertEqual(len(data["brokers"]), 3)
        self.assertTrue(all(row["url"] in {x["url"] for x in index} for row in data["brokers"]))
