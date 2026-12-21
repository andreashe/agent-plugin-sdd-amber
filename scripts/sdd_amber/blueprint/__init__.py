"""The blueprint (``.amber/``): discovery, parsers, validation, index generation, decisions.

Parsers only read; writers live in ``index``, ``decision_ops`` and ``promote``.
Audit and inbox *logic* (event creation, answering questions, status documents) is built on these
parsers in later blocks; the extension points are marked ``EXTENSION (B05..B07)``.
"""
