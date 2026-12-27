#!/usr/bin/env python3
"""restore_run.py: a resumed pipeline run must not undo what merged meanwhile.

    python3 metadata/tests/test_restore_run.py -v
"""
import contextlib
import importlib.util
import io
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / ".claude/skills/irw-site-update/scripts/restore_run.py"
spec = importlib.util.spec_from_file_location("restore_run", SCRIPT)
rr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rr)


class RestoreTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo, self.art = Path(tmp.name) / "repo", Path(tmp.name) / "artifact"
        self.git("init", "-q", str(self.repo), cwd=None)
        # The run starts from a commit where every file says "old".
        self.base = self.commit({"metadata.csv": "old\r\n", "manifest.tsv": "old\n", "05_x.R": "old\n"})
        self.put(self.art, {"metadata.csv": "old\r\n", "manifest.tsv": "old\n", "05_x.R": "old\n",
                            "pipeline_base.txt": self.base + "\n"})

    def git(self, *args, cwd="repo"):
        at = ["-C", str(self.repo)] if cwd else []
        return subprocess.run(["git", *at, "-c", "user.name=t", "-c", "user.email=t@example.org", *args],
                              check=True, capture_output=True, text=True).stdout.strip()

    def put(self, root, files):
        for name, text in files.items():
            p = root / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(text.encode())

    def commit(self, files):
        self.put(self.repo / "metadata", files)
        self.git("add", "-A")
        self.git("commit", "-qm", "x")
        return self.git("rev-parse", "HEAD")

    def restore(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = rr.main([str(self.art), "--repo", str(self.repo), *args])
        return rc, out.getvalue()

    def here(self, name):
        return (self.repo / "metadata" / name).read_bytes().decode()

    def test_run_output_is_restored_and_newer_main_is_kept(self):
        self.put(self.art, {"metadata.csv": "run\r\n", "sub/cache.csv": "run\n", "pipeline_progress.txt": "01\n"})
        self.commit({"manifest.tsv": "newer\n", "05_x.R": "fixed\n"})
        rc, out = self.restore()
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.here("metadata.csv"), "run\r\n")
        self.assertEqual(self.here("sub/cache.csv"), "run\n")
        self.assertEqual(self.here("pipeline_progress.txt"), "01\n")
        self.assertEqual(self.here("manifest.tsv"), "newer\n")
        self.assertEqual(self.here("05_x.R"), "fixed\n")
        self.assertIn("05_x.R, manifest.tsv", out)

    def test_a_file_both_changed_stops_the_resume_and_writes_nothing(self):
        self.put(self.art, {"metadata.csv": "run\r\n", "manifest.tsv": "run\n"})
        self.commit({"manifest.tsv": "newer\n"})
        rc, out = self.restore()
        self.assertEqual(rc, 1)
        self.assertIn("manifest.tsv", out)
        self.assertEqual(self.here("metadata.csv"), "old\r\n")

    def test_the_same_change_on_both_sides_is_not_a_conflict(self):
        self.put(self.art, {"manifest.tsv": "newer\n"})
        self.commit({"manifest.tsv": "newer\n"})
        self.assertEqual(self.restore()[0], 0)

    def test_a_file_main_deleted_is_not_brought_back(self):
        self.git("rm", "-q", "metadata/05_x.R")
        self.git("commit", "-qm", "x")
        self.assertEqual(self.restore()[0], 0)
        self.assertFalse((self.repo / "metadata" / "05_x.R").exists())

    def test_the_base_file_itself_is_not_restored(self):
        self.put(self.repo / "metadata", {"pipeline_base.txt": "this run\n"})
        self.assertEqual(self.restore()[0], 0)
        self.assertEqual(self.here("pipeline_base.txt"), "this run\n")

    def test_an_artifact_without_the_file_needs_a_base(self):
        (self.art / "pipeline_base.txt").unlink()
        self.assertEqual(self.restore()[0], 1)
        self.assertEqual(self.restore("--base", self.base)[0], 0)
        self.assertEqual(self.restore("--base", "0" * 40)[0], 1)


class WorkflowTest(unittest.TestCase):
    def test_the_workflow_records_the_base_and_uses_the_script(self):
        text = (REPO / ".github/workflows/metadata-pipeline.yml").read_text()
        self.assertIn("git rev-parse HEAD > metadata/pipeline_base.txt", text)
        self.assertIn("scripts/restore_run.py /tmp/metadata-outputs", text)
        self.assertNotIn("cp -a /tmp/metadata-outputs", text)


if __name__ == "__main__":
    unittest.main()
