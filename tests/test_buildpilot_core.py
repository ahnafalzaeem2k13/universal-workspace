import json, tempfile, unittest
from pathlib import Path
from buildpilot.core import create_demo_project, read_checkpoint, write_checkpoint

class CoreTests(unittest.TestCase):
    def test_checkpoint_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"state.json"
            write_checkpoint(p, {"stage":"test","done":[1,2]})
            self.assertEqual(read_checkpoint(p), {"stage":"test","done":[1,2]})
    def test_bad_schema_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"bad.json"
            p.write_text(json.dumps({"schema_version":99,"state":{}}))
            with self.assertRaises(ValueError): read_checkpoint(p)
    def test_scaffold_is_rerunnable(self):
        with tempfile.TemporaryDirectory() as d:
            p=create_demo_project(Path(d)/"app")
            before=(p/"app.js").read_text()
            create_demo_project(p)
            self.assertEqual((p/"app.js").read_text(),before)
            self.assertTrue((p/"index.html").exists())
            self.assertTrue((p/"styles.css").exists())

if __name__ == "__main__": unittest.main()
