"""Test runner: ``python tests/run.py [name-pattern] [--tests-dir DIR] [--report FILE]``.

Test classes run in parallel worker processes (``--jobs N``, default: CPU count, at most 8; ``--jobs 1`` runs
everything in this process). Most of the time of the suite is spent starting child processes, so this scales well.

Discovers ``test_*.py`` with unittest and writes a JUnit XML report (default ``tests/reports/junit.xml``).
The JUnit ``name`` of each test case is ``<method name> <first docstring line>``, so a rule tag at the start of
the docstring (``[api-12] ...``) is part of the name that ``testRuleTagPattern`` reads. Exit code 0 when all
tests pass, 1 otherwise.
"""
import argparse
import multiprocessing
import os
import sys
import time
import traceback
import unittest
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, HERE)


class CaseRecord:
    def __init__(self, test):
        self.test = test
        self.classname = type(test).__module__ + "." + type(test).__name__
        self.name = case_name(test)
        self.started = time.time()
        self.elapsed = 0.0
        self.problems = []   # (tag, message, text)
        self.skipped = None


class JUnitResult(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.records = []
        self._current = None

    def startTest(self, test):
        super().startTest(test)
        self._current = CaseRecord(test)
        self.records.append(self._current)

    def stopTest(self, test):
        super().stopTest(test)
        if self._current is not None:
            self._current.elapsed = time.time() - self._current.started
        self._current = None

    def _record(self, test):
        if self._current is not None and self._current.test is test:
            return self._current
        record = CaseRecord(test)
        self.records.append(record)
        return record

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self._record(test).problems.append(("failure", str(err[1]), "".join(traceback.format_exception(*err))))

    def addError(self, test, err):
        super().addError(test, err)
        self._record(test).problems.append(("error", str(err[1]), "".join(traceback.format_exception(*err))))

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self._record(test).skipped = reason

    def addUnexpectedSuccess(self, test):
        super().addUnexpectedSuccess(test)
        self._record(test).problems.append(("failure", "unexpected success", ""))

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None:
            kind = "failure" if issubclass(err[0], test.failureException) else "error"
            self._record(test).problems.append((kind, str(err[1]), "".join(traceback.format_exception(*err))))


def case_name(test):
    method = getattr(test, "_testMethodName", str(test))
    doc = (getattr(test, "_testMethodDoc", None) or "").strip().split("\n")[0].strip()
    return (method + " " + doc).strip()


def flatten(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flatten(item)
        else:
            yield item


HEAVY = ("test_implement", "test_rebuild", "test_integration_examples", "test_hooks", "test_arch", "test_agentcore",
         "test_guard", "test_validate")


def run_unit(job):
    """Worker: run one test class and return its (picklable) records."""
    directory, key, dirs = job
    for entry in reversed(dirs):
        if entry not in sys.path:
            sys.path.insert(0, entry)
    if ROOT not in sys.path:
        sys.path.insert(0, os.path.join(ROOT, "scripts"))
    suite = unittest.defaultTestLoader.loadTestsFromName(key)
    result = JUnitResult()
    suite.run(result)
    for record in result.records:
        record.test = None
    return result.records


def write_report(result, path, elapsed):
    failures = sum(1 for r in result.records if any(p[0] == "failure" for p in r.problems))
    errors = sum(1 for r in result.records if any(p[0] == "error" for p in r.problems) and
                 not any(p[0] == "failure" for p in r.problems))
    skipped = sum(1 for r in result.records if r.skipped is not None and not r.problems)
    suite = ET.Element("testsuite", name="sdd-amber", tests=str(len(result.records)), failures=str(failures),
                       errors=str(errors), skipped=str(skipped), time="%.3f" % elapsed)
    for record in result.records:
        case = ET.SubElement(suite, "testcase", classname=record.classname, name=record.name,
                             time="%.3f" % record.elapsed)
        for kind, message, text in record.problems:
            node = ET.SubElement(case, kind, message=message[:500])
            node.text = text
        if record.skipped is not None and not record.problems:
            ET.SubElement(case, "skipped", message=str(record.skipped))
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    root = ET.Element("testsuites")
    root.append(suite)
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("pattern", nargs="?", default="test_*.py", help="file pattern (default test_*.py)")
    parser.add_argument("--tests-dir", default=HERE)
    parser.add_argument("--report", default=os.path.join(HERE, "reports", "junit.xml"))
    parser.add_argument("-q", "--quiet", action="store_true")
    parser.add_argument("--jobs", type=int, default=0, help="worker processes (default: CPU count, at most 8; 1 = serial)")
    args = parser.parse_args(argv)
    pattern = args.pattern if "*" in args.pattern or args.pattern.endswith(".py") else "*%s*.py" % args.pattern
    tests_dir = os.path.abspath(args.tests_dir)
    if tests_dir not in sys.path:
        sys.path.insert(0, tests_dir)
    extra = os.path.join(ROOT, "docs", "integration", "agentcore", "tests")   # the AgentCore example's offline tests
    dirs = [tests_dir]
    if tests_dir == HERE and os.path.isdir(extra):
        sys.path.insert(0, extra)
        dirs.append(extra)
    units = []   # (tests dir, class or test id): a class with setUpClass runs as a whole
    for directory in dirs:
        suite = unittest.defaultTestLoader.discover(directory, pattern=pattern, top_level_dir=directory)
        seen = []
        for test in flatten(suite):
            key = type(test).__module__ + "." + type(test).__name__
            if type(test).setUpClass is unittest.TestCase.setUpClass:
                key += "." + test._testMethodName      # no class-level setup: every test is its own unit
            if key not in seen:
                seen.append(key)
        units += [(directory, key) for key in seen]
    jobs = args.jobs if args.jobs else max(1, min(8, os.cpu_count() or 1))
    jobs = max(1, min(jobs, len(units) or 1))
    started = time.time()
    if jobs == 1:
        done = [run_unit((d, k, dirs)) for d, k in units]
    else:
        # the biggest known classes first, so that the pool is not waiting for one slow class at the end
        order = sorted(range(len(units)), key=lambda i: (0 if any(b in units[i][1] for b in HEAVY) else 1, i))
        with multiprocessing.get_context("spawn").Pool(jobs) as pool:
            finished = dict(zip(order, pool.imap(run_unit, [(units[i][0], units[i][1], dirs) for i in order])))
        done = [finished[i] for i in range(len(units))]
    result = JUnitResult()
    for records in done:
        result.records.extend(records)
    elapsed = time.time() - started
    write_report(result, args.report, elapsed)
    bad = [r for r in result.records if r.problems]
    for record in bad:
        print("=" * 70)
        print("%s: %s" % (record.problems[0][0].upper(), record.name))
        print(record.problems[0][2])
    skipped = sum(1 for r in result.records if r.skipped is not None and not r.problems)
    print("%d tests, %d failed, %d skipped, %.1fs; report: %s" % (len(result.records), len(bad), skipped, elapsed,
                                                                 os.path.relpath(args.report, ROOT)
                                                                 if args.report.startswith(ROOT) else args.report))
    return 1 if bad or not result.records else 0


if __name__ == "__main__":
    sys.exit(main())
