"""Checks shared by ``rebuild``, ``review`` and ``implement`` (D00064): fingerprint, progress, api-diff, golden,
lock-tests. Every check returns a :class:`~sdd_amber.checks.result.CheckResult` (pass, fail, unverified).

Library entry points for the gates: ``fingerprint.store`` / ``store_protected`` / ``verify``,
``progress.generate`` / ``tick`` / ``verify``, ``apidiff.run``, ``golden.run``, ``locktests.lock_on`` / ``lock_off``.
"""
