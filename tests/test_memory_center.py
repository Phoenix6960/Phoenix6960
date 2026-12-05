"""Tests for Memory Center v1. Run: python -m unittest -v"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from memory_center import MemoryLayer, Store, compress_tool_event  # noqa: E402
from memory_center.memory import rrf  # noqa: E402
from memory_center.store import fts_query  # noqa: E402


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "m.db"
        self.store = Store(self.db)
        self.mem = MemoryLayer(self.store, "billing")

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()


class TestStore(Base):
    def test_post_checkpoint_three_searches(self):
        """The post's 'Predict, then run' checkpoint (slide 19)."""
        oid = self.store.add_observation(
            type="change", title="Restaurant GST set to 5%", project="billing",
            narrative="The accountant confirmed the composition scheme, so restaurant GST went from 18% to 5%.",
            facts=["restaurant rate is 5%"], files=["rates.json"], raw_tokens=500)
        self.assertEqual([o["id"] for o in self.store.search("composition-scheme 5%")], [oid])
        self.assertEqual([o["id"] for o in self.store.search("rates.json")], [oid])
        self.assertEqual(self.store.search("lower levy for food outlets"), [])   # keyword limit

    def test_hostile_queries_do_not_crash(self):
        for q in ['"', "AND OR NOT", "a:b", "*", "NEAR(x y)", "-", "the of to", "", "'; DROP TABLE observations;--"]:
            self.store.search(q)            # must not raise
        self.assertEqual(self.store.stats()["integrity"], "ok")

    def test_fts_query_quotes_every_word(self):
        self.assertEqual(fts_query("Why is rates.json 5%?", "OR"), '"rates.json" OR "5%"')

    def test_triggers_keep_index_in_sync(self):
        oid = self.store.add_observation(type="note", title="zebra crossing")
        self.assertTrue(self.store.search("zebra"))
        self.store.db.execute("UPDATE observations SET title='giraffe' WHERE id=?", (oid,))
        self.store.db.commit()
        self.assertFalse(self.store.search("zebra"))
        self.assertTrue(self.store.search("giraffe"))
        self.store.delete_observation(oid)
        self.assertFalse(self.store.search("giraffe"))

    def test_get_keeps_order_and_skips_missing(self):
        a = self.store.add_observation(type="note", title="a")
        b = self.store.add_observation(type="note", title="b")
        self.assertEqual([o["id"] for o in self.store.get_observations([b, 999, a])], [b, a])

    def test_validation(self):
        with self.assertRaises(ValueError):
            self.store.add_observation(type="bogus", title="x")
        with self.assertRaises(ValueError):
            self.store.add_observation(type="note", title="  ")

    def test_projects_are_separate(self):
        self.store.add_observation(type="note", title="alpha secret", project="p1")
        self.assertTrue(self.store.search("alpha", project="p1"))
        self.assertFalse(self.store.search("alpha", project="p2"))


class TestCompressor(unittest.TestCase):
    def test_edit_keeps_the_why_and_the_diff(self):
        obs = compress_tool_event("edit_file",
                                  {"path": "rates.json", "old": '"restaurant": 18,', "new": '"restaurant": 5,'},
                                  "ok", prompt="Priya Iyer confirmed the composition scheme")
        self.assertEqual(obs["type"], "change")
        self.assertIn("Priya Iyer", obs["narrative"])
        self.assertIn("18", obs["facts"][0]); self.assertIn("5", obs["facts"][0])

    def test_big_csv_compresses(self):
        csv_text = (ROOT / "sample" / "customers.csv").read_text()
        obs = compress_tool_event("read_file", {"path": "customers.csv"}, csv_text)
        self.assertIn("150 rows", obs["facts"][0])
        self.assertLess(obs["tokens"] * 10, obs["raw_tokens"])     # at least 10x smaller


class TestMemoryLayer(Base):
    def run_session1(self):
        self.mem.session_start()
        self.mem.user_prompt("Set restaurant GST to 5%. Priya Iyer confirmed the composition scheme.")
        self.mem.post_tool_use("read_file", {"path": "customers.csv"},
                               (ROOT / "sample" / "customers.csv").read_text())
        self.mem.post_tool_use("edit_file", {"path": "rates.json", "old": '"restaurant": 18', "new": '"restaurant": 5'}, "ok")
        self.assertIsNone(self.mem.post_tool_use("mem_search", {}, ""))   # skipped
        self.mem.session_end("re-issue invoices")

    def test_three_layers_get_more_detailed(self):
        self.run_session1()
        index = self.mem.session_start()
        self.assertIn("Last session asked", index)
        hits = self.mem.mem_search("restaurant rate")
        self.assertTrue(hits)
        full = self.mem.mem_get([h["id"] for h in hits if h["type"] == "change"])
        self.assertIn("Priya Iyer", full[0]["narrative"])
        self.assertNotIn("narrative", hits[0])                 # layer 2 stays thin

    def test_concept_search_bridges_vocabulary(self):
        self.run_session1()
        self.assertEqual(self.mem.mem_search("lower levy for eateries"), [])  # note: "food" would stem-match "Foods"
        self.mem.add_alias("levy", "gst")
        self.mem.add_alias("eateries", "restaurant")
        hits = self.mem.mem_search("lower levy for eateries")
        self.assertTrue(hits)
        self.assertEqual(hits[0]["via"], "concept")

    def test_hooks_need_a_session(self):
        with self.assertRaises(RuntimeError):
            self.mem.post_tool_use("read_file", {}, "")

    def test_rrf(self):
        self.assertEqual(rrf([1, 2, 3], [3, 1]), [1, 3, 2])

    def test_memory_survives_a_new_process(self):
        """The whole point: a brand-new Python process remembers."""
        self.run_session1()
        self.store.close()
        code = ("import sys; sys.path.insert(0, sys.argv[1]);"
                "from memory_center import Store, MemoryLayer;"
                "m = MemoryLayer(Store(sys.argv[2]), 'billing');"
                "h = m.mem_search('why restaurant gst 5');"
                "print(m.mem_get([x['id'] for x in h if x['type']=='change'])[0]['narrative'])")
        out = subprocess.run([sys.executable, "-c", code, str(ROOT), str(self.db)],
                             capture_output=True, text=True, check=True).stdout
        self.assertIn("Priya Iyer", out)
        self.store = Store(self.db)   # for tearDown


class TestCLI(Base):
    def cli(self, *args):
        return subprocess.run([sys.executable, "-m", "memory_center", "--db", str(self.db), *args],
                              cwd=ROOT, capture_output=True, text=True, check=True).stdout

    def test_remember_search_get_export(self):
        self.assertIn("saved #", self.cli("remember", "Boat insurance renews in May", "--type", "decision",
                                          "--tags", "yacht,insurance", "--facts", "renewal May|broker call"))
        self.assertIn("Boat insurance", self.cli("search", "insurance renewal"))
        self.assertIn("broker call", self.cli("get", "1"))
        out = Path(self.tmp.name) / "b.json"
        self.cli("export", str(out))
        self.assertEqual(len(json.loads(out.read_text())["observations"]), 1)
        self.assertIn('"integrity": "ok"', self.cli("stats"))


if __name__ == "__main__":
    unittest.main()
