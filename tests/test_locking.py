"""The blueprint write lock: parallel processes never lose an update or reuse an ID (D00119)."""
import os
import re
import subprocess
import sys
import threading
import unittest
from pathlib import Path

from helpers import ProjectTestCase

from sdd_amber.platform import locking

SCRIPTS = str(Path(__file__).resolve().parent.parent / "scripts")


def cli_process(args, cwd):
    env = dict(os.environ, PYTHONPATH=SCRIPTS)
    return subprocess.Popen([sys.executable, "-m", "sdd_amber"] + list(args), cwd=str(cwd), env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)


class ParallelWriteTests(ProjectTestCase):
    def setUp(self):
        super().setUp()
        self.make_blueprint(areas=("fees",))

    def test_parallel_decisions_get_distinct_ids(self):
        """[data-94] Eight processes creating decisions at the same time get eight different IDs."""
        procs = [cli_process(["decision", "new", "--area", "fees", "--title", "Choice %d" % n], self.root)
                 for n in range(8)]
        for proc in procs:
            proc.communicate(timeout=120)
            self.assertEqual(proc.returncode, 0)
        names = [p.name for p in (self.root / ".amber" / "behavior" / "fees" / "decisions").glob("D*.md")]
        ids = [re.match(r"(D\d{5})-", name).group(1) for name in names]
        self.assertEqual(len(ids), 8)
        self.assertEqual(len(set(ids)), 8)
        index = (self.root / ".amber" / "behavior" / "fees" / "decisions" / "index.md").read_text(encoding="utf-8")
        for decision_id in ids:
            self.assertIn(decision_id, index)

    def test_parallel_inbox_notes_are_all_kept(self):
        """[data-94] Eight processes adding inbox notes at the same time keep eight notes."""
        procs = [cli_process(["inbox", "add", "--text", "Note number %d." % n], self.root) for n in range(8)]
        for proc in procs:
            proc.communicate(timeout=120)
            self.assertEqual(proc.returncode, 0)
        notes = [p for p in (self.root / ".amber" / "inbox").glob("*.md") if p.name not in ("requests.md",)]
        texts = "".join(p.read_text(encoding="utf-8") for p in notes)
        for n in range(8):
            self.assertIn("Note number %d." % n, texts)


class LockTests(ProjectTestCase):
    def setUp(self):
        super().setUp()
        self.make_blueprint(areas=())

    def test_reentrant_in_one_process_and_exclusive_between_processes(self):
        """[data-94] The lock can be taken again by its holder; another process waits and times out."""
        with locking.hold(self.root):
            with locking.hold(self.root):
                code = ("import sys; sys.path.insert(0, %r); from sdd_amber.platform import locking\n"
                        "try:\n    locking.acquire(sys.argv[1], timeout=0.3)\n    print('got')\n"
                        "except locking.LockTimeout:\n    print('busy')\n" % SCRIPTS)
                out = subprocess.run([sys.executable, "-c", code, str(self.root)], capture_output=True, text=True,
                                     timeout=60).stdout.strip()
                self.assertEqual(out, "busy")
        out = subprocess.run([sys.executable, "-c", code, str(self.root)], capture_output=True, text=True,
                             timeout=60).stdout.strip()
        self.assertEqual(out, "got")

    def test_threads_of_one_process_share_the_hold(self):
        """[data-94] Without a blueprint folder the lock is a no-op."""
        with locking.hold(self.tmp / "nowhere"):
            pass
        done = []
        thread = threading.Thread(target=lambda: done.append(locking.acquire(self.root)))
        thread.start()
        thread.join(30)
        self.assertEqual(done, [True])
        locking.release(self.root)


if __name__ == "__main__":
    unittest.main()
