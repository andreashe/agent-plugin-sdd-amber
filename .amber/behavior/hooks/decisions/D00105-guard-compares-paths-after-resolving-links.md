# D00105 – Guard compares paths after resolving links

- Status: accepted
- Date: 2026-12-22
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: hooks-65

## Context

A run of the plugin in a real project failed: the guard denied writes to the project's own `.amber/` files as "outside the project". On Windows the folder was reachable under two names (a link from `C:/Users/<u>/development` to `D:/development`), and the tool path used one name while the project root used the other. The guard compared path strings only.

## Decision

The guard first compares the normalised path strings. When that finds the target outside the project, it compares again after resolving symbolic links and junctions for both the root and the target. Only if both comparisons say outside is the path outside. Relative paths stay supported; absolute paths from the tool are expected and handled.

## Consequences

A project reached through a link is judged correctly. One extra file-system lookup happens only for paths that look outside.

## Alternatives considered

Ask the user to start the session from the real path (rejected: the user cannot know). Use only the real path comparison (rejected: slower and fails for files that do not exist yet; the string comparison stays first).
