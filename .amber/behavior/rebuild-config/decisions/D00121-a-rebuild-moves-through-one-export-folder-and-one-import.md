# D00121 – A rebuild moves through one export folder and one import folder

- Status: accepted
- Date: 2026-12-22
- Version: unreleased
- Origin: user
- Supersedes: D00026
- Rules: rebuild-config-1, rebuild-config-2, rebuild-config-3, rebuild-config-4, rebuild-config-5, rebuild-config-6, rebuild-config-7, rebuild-config-8, rebuild-config-9, rebuild-config-10, rebuild-config-11, rebuild-config-13, rebuild-config-14, rebuild-config-15, rebuild-config-16, rebuild-config-17, rebuild-config-18, rebuild-config-19, rebuild-config-20, rebuild-config-21, rebuild-config-22, rebuild-config-23, rebuild-config-24, rebuild-config-25, rebuild-config-26, rebuild-config-27, rebuild-config-28, rebuild-config-32, rebuild-config-33, rebuild-config-34, rebuild-config-35, rebuild-config-39, rebuild-config-40, rebuild-config-41, rebuild-config-F1, rebuild-config-F3, rebuild-config-F4, rebuild-49, rebuild-51, init-5, init-26, init-27, api-43, api-68, api-69, api-F4, api-F9, status-19, status-32

## Context
A real rebuild failed on its workflow: the user started in the new project, was sent back to the old one, had to answer eight questions there, met a stop because of one stray character, and was told to copy single files by hand. `rebuild-config` and the scaffolded target directory were the cause.

## Decision
The user prescribed the solution. `/sdd-amber:rebuild-export` writes one folder in the old project. `init` prepares an import folder in the new project. `/sdd-amber:rebuild-import` reads it, asks what should change, and prepares the rebuild. The skill `rebuild-config` and the command `rebuild scaffold` are removed; `rebuild config` only prints. The folder form was chosen over a single file, because the user can look into it and add material to the import folder. A rebuild still runs in its own session in the new project, never in the source project, and the old code is never overwritten.

## Consequences
The new project does not need access to the old one, so the export can go to another machine. The kept rules, the reset of statuses and the rebuild state machine do not change. Integrations that used `rebuild config --from` and `rebuild scaffold` must switch to export and import; nothing was released yet.

## Alternatives considered
- A single archive file: rejected, the user cannot read it or add to it without a tool.
- Keeping `rebuild-config` next to the new skills: rejected, two ways to the same goal confuse.
- Import that reads the old project by path: rejected, it fails across machines and permissions.
