# D00067 – Chunk IDs are area-based and the plan keeps the file list in sections

- Status: accepted
- Date: 2026-12-21
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: extract-18, extract-19, extract-26

## Context
The plan must keep finished chunks when the repository changes, and the extractor findings carry the chunk number (`F-fees-02-014`).

## Decision
A chunk ID is `<area>-<nn>` (`misc` for files without a likely area). A later run keeps the ID and status of a chunk whose content hash is unchanged; new chunks get a number above every number the area ever had in the plan. The plan table holds ID, files (a folder summary), tokens, area, status and hash; the exact files of every chunk are listed in sections below the table (`### <chunk-id>`) and in `inventory --json`. Files are packed by area, then folder; a file larger than the chunk size is split by line ranges (`path:first-last`).

## Consequences
The plan is an inbox report (header source extract, kind report). Chunk hashes cover the file contents, so renaming a folder does not keep the chunk.

## Alternatives considered
- Sequential numbers over the whole plan: rejected, an unrelated new chunk would renumber the findings of others.
