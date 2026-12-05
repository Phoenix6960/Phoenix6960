"""v2 meaning-search tests. Skipped automatically when chromadb is not installed."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from memory_center import MemoryLayer, Store  # noqa: E402
from memory_center import vectors as vec  # noqa: E402


@unittest.skipUnless(vec.available(), "chromadb not installed (pip install -r requirements-v2.txt)")
class TestMeaning(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        self.store = Store(d / "m.db")
        self.vectors = vec.VectorIndex(d / "chroma")
        self.mem = MemoryLayer(self.store, "billing", self.vectors)
        self.mem.session_start()
        self.mem.user_prompt("Set restaurant GST to 5%. Priya Iyer confirmed the composition scheme.")
        self.change = self.mem.post_tool_use(
            "edit_file", {"path": "rates.json", "old": '"restaurant": 18,', "new": '"restaurant": 5,'}, "ok")
        self.boat = self.mem.remember("Boat insurance renews in May", "Hull and liability policy.", "decision")

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()

    def test_finds_meaning_with_no_shared_words(self):
        q = "who approved the tax cut for eateries"
        self.assertEqual(self.store.search(q), [])                   # keyword alone: nothing
        hits = self.mem.mem_search(q)
        self.assertEqual(hits[0]["id"], self.change)
        self.assertEqual(hits[0]["via"], "meaning")
        self.assertLessEqual(hits[0]["distance"], vec.MAX_DISTANCE)

    def test_unrelated_question_returns_nothing(self):
        self.assertEqual(self.mem.mem_search("how do I tie a bowline knot"), [])

    def test_keyword_and_meaning_agree_and_fuse(self):
        hits = self.mem.mem_search("restaurant GST rate")
        self.assertEqual(hits[0]["id"], self.change)
        self.assertIn("keyword", hits[0]["via"])
        self.assertIn("meaning", hits[0]["via"])

    def test_projects_are_separate(self):
        other = MemoryLayer(self.store, "yacht", self.vectors)
        self.assertEqual(other.mem_search("who approved the tax cut for eateries"), [])

    def test_forget_removes_from_both_stores(self):
        self.mem.forget(self.change)
        self.assertEqual(self.vectors.count(), 1)
        self.assertEqual(self.mem.mem_search("tax cut for eateries"), [])

    def test_sync_repairs_a_lost_index(self):
        self.vectors.client.delete_collection(vec.COLLECTION)
        fresh = vec.VectorIndex(Path(self.tmp.name) / "chroma")
        self.assertEqual(fresh.count(), 0)
        self.assertEqual(fresh.sync(self.store), {"added": 2, "removed": 0, "total": 2})

    def test_survives_new_process(self):
        import subprocess
        self.store.close()
        code = ("import sys; sys.path.insert(0, sys.argv[1]);"
                "from memory_center import Store, MemoryLayer; from memory_center import vectors as v;"
                "m = MemoryLayer(Store(sys.argv[2]), 'billing', v.VectorIndex(sys.argv[3]));"
                "print(m.mem_search('who approved the tax cut for eateries')[0]['via'])")
        out = subprocess.run([sys.executable, "-c", code, str(ROOT), str(Path(self.tmp.name) / "m.db"),
                              str(Path(self.tmp.name) / "chroma")], capture_output=True, text=True, check=True)
        self.assertEqual(out.stdout.strip(), "meaning")
        self.store = Store(Path(self.tmp.name) / "m.db")


if __name__ == "__main__":
    unittest.main()
