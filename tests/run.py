"""Test runner: ``python tests/run.py [name-pattern] [--tests-dir DIR] [--report FILE]``.

Discovers ``test_*.py`` with unittest and writes a JUnit XML report (default ``tests/reports/junit.xml``).
The JUnit ``name`` of each test case is ``<method name> <first docstring line>``, so a rule tag at the start of
the docstring (``[api-12] ...``) is part of the name that ``testRuleTagPattern`` reads. Exit code 0 when all
tests pass, 1 otherwise.
"""
import argparse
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


def write_report(result, path, elapsed):
    failures = sum(1 for r in result.records if any(p[0] == "failure" for p in r.problems))
    errors = sum(1 for r in result.records if any(p[0] == "error" for p in r.problems) and
                 not any(p[0] == "failure" for p in r.problems))
    skipped = sum(1 for r in result.records if r.skipped is not None and not r.problems)
    suite = ET.Element("testsuite", name="sdd-amber", tests=str(len(result.records)), failures=str(failures),
                       errors=str(errors), skipped=str(skipped), time="%.3f" % elapsed)
    for record in result.records:
        test = record.test
        classname = type(test).__module__ + "." + type(test).__name__
        case = ET.SubElement(suite, "testcase", classname=classname, name=case_name(test), time="%.3f" % record.elapsed)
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
    args = parser.parse_args(argv)
    pattern = args.pattern if "*" in args.pattern or args.pattern.endswith(".py") else "*%s*.py" % args.pattern
    tests_dir = os.path.abspath(args.tests_dir)
    if tests_dir not in sys.path:
        sys.path.insert(0, tests_dir)
    suite = unittest.defaultTestLoader.discover(tests_dir, pattern=pattern, top_level_dir=tests_dir)
    extra = os.path.join(ROOT, "docs", "integration", "agentcore", "tests")   # the AgentCore example's offline tests
    if tests_dir == HERE and os.path.isdir(extra):
        sys.path.insert(0, extra)
        suite.addTests(unittest.defaultTestLoader.discover(extra, pattern=pattern, top_level_dir=extra))
    result = JUnitResult()
    started = time.time()
    suite.run(result)
    elapsed = time.time() - started
    write_report(result, args.report, elapsed)
    bad = [r for r in result.records if r.problems]
    for record in bad:
        print("=" * 70)
        print("%s: %s" % (record.problems[0][0].upper(), case_name(record.test)))
        print(record.problems[0][2])
    skipped = sum(1 for r in result.records if r.skipped is not None and not r.problems)
    print("%d tests, %d failed, %d skipped, %.1fs; report: %s" % (len(result.records), len(bad), skipped, elapsed,
                                                                 os.path.relpath(args.report, ROOT)
                                                                 if args.report.startswith(ROOT) else args.report))
    return 1 if bad or not result.records else 0


if __name__ == "__main__":
    sys.exit(main())
