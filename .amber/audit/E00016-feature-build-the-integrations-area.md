# E00016 – Build the integrations area

- Kind: feature
- Date: 2026-12-21
- Source: prompt
- Areas: integrations
- Rules: integrations-1, integrations-2, integrations-3, integrations-4, integrations-5, integrations-6, integrations-7, integrations-8, integrations-9, integrations-10, integrations-11, integrations-12, integrations-13, integrations-14, integrations-15, integrations-16, integrations-17, integrations-18, integrations-19, integrations-20, integrations-21, integrations-22, integrations-23, integrations-24, integrations-25, integrations-26, integrations-27, integrations-28
- Decisions: —
- Comparison: —
- Relates to: —

## Summary
Initial specification of the integrations area of the plugin: everything external the plugin uses and depends on: the Claude Code mechanics (plugin layout, skills, agents, hooks, headless runs), read-only git, Python, the project's own commands and the platform pieces of the reference integration.

## Business reason
The user reviews and commits everything; the plugin must not take that control away. (derived)

## Requirements
| ID | Requirement | Reason | From source | Rules |
|---|---|---|---|---|
| E00016.R1 | The plugin never runs a git command that changes the repository, the index, the working tree, the configuration or a remote, nor any command that contacts a remote (`clone`, `fetch`, `pull`). | see business reason | prompt | integrations-1 |
| E00016.R2 | The plugin uses only the read-only git commands `status`, `diff`, `log` and `ls-files`. | see business reason | prompt | integrations-2 |
| E00016.R3 | Without a git repository, every feature that reads git still works by other means or reports that the source is missing. | see business reason | prompt | integrations-3 |
| E00016.R4 | Creating `.amber/.gitignore` is not a git operation and is allowed. | see business reason | prompt | integrations-4 |
| E00016.R5 | The plugin's manifest declares the name `sdd-amber`, a version, a description, an author, a license and keywords, and the minimum Claude Code version `>=2.1.353` under `engines`. | see business reason | prompt | integrations-5 |
| E00016.R6 | The manifest's version is increased with every release of the plugin. | see business reason | prompt | integrations-6 |
| E00016.R7 | Components are found by the standard layout (skills, agents, hooks, `bin/`) and are not listed in the manifest. | see business reason | prompt | integrations-7 |
| E00016.R8 | A marketplace file in the same repository lists the plugin `sdd-amber` with the source `./`, and `claude plugin validate . --strict` passes on the repository. | see business reason | prompt | integrations-8 |
| E00016.R9 | Nothing is ever written into the plugin's installation directory. | see business reason | prompt | integrations-9 |
| E00016.R10 | The plugin refers to its own files only through the plugin-root variable, which is substituted in hook commands and in skill and agent bodies. | see business reason | prompt | integrations-10 |
| E00016.R11 | The plugin works with Claude Code's plugin cache copy and references no file outside its own directory. | see business reason | prompt | integrations-11 |
| E00016.R12 | Skills are invoked as `/sdd-amber:<skill-name>` and agents are addressed as `sdd-amber:<agent-name>`. | see business reason | prompt | integrations-12 |
| E00016.R13 | The plugin uses only the plugin-agent frontmatter fields `name`, `description`, `tools`, `model` and `maxTurns`. | see business reason | prompt | integrations-13 |
| E00016.R14 | The plugin uses only the hook events `SessionStart`, `PreToolUse`, `PostToolUse` and `Stop` and the documented hook input and output formats. | see business reason | prompt | integrations-14 |
| E00016.R15 | The documented headless invocation is `claude -p "/sdd-amber:<skill> <args>" --output-format json` with an explicit tool allowance and permission mode, run in the project directory with the plugin enabled. | see business reason | prompt | integrations-15 |
| E00016.R16 | A headless run never uses the option that skips plugin hooks. | see business reason | prompt | integrations-16 |
| E00016.R17 | A headless run's outcome is read from the skill's last-run file and not from the final message text. | see business reason | prompt | integrations-17 |
| E00016.R18 | For long headless runs the wait ceiling for background agents is removed with the documented environment variable. | see business reason | prompt | integrations-18 |
| E00016.R19 | The reference integration passes `setting_sources` with only `project`, a deny list for network tools and git writes, and checks that `sdd-amber` appears in the SDK's initialization message, failing the request otherwise. | see business reason | prompt | integrations-19 |
| E00016.R20 | The reference integration's container image uses Python 3.10 or newer, targets ARM64, installs no separate Claude Code, runs as a non-root user and contains no credentials. | see business reason | prompt | integrations-20 |
| E00016.R21 | The reference integration reports long-running skill work as busy through the platform's mechanism and never blocks its entrypoint. | see business reason | prompt | integrations-21 |
| E00016.R22 | The reference integration's client uses session IDs of at least 33 characters. | see business reason | prompt | integrations-22 |
| E00016.R23 | The reference integration pins the Bedrock models through environment variables and accepts only the aliases `sonnet`, `opus` and `haiku` in a request. | see business reason | prompt | integrations-23 |
| E00016.R24 | Skill actions of the reference integration are resumable, because a platform session ends after 8 hours. | see business reason | prompt | integrations-24 |
| E00016.R25 | The program needs only a Python interpreter of version 3.9 or newer and the standard library. | see business reason | prompt | integrations-25 |
| E00016.R26 | YAML contract files are read only when the optional `yaml` module is importable; otherwise the check is reported as unverified with the advice to store the contract as JSON. | see business reason | prompt | integrations-26 |
| E00016.R27 | The plugin never installs anything and never makes a network request. | see business reason | prompt | integrations-27 |
| E00016.R28 | Project commands are started without a shell, with the first element resolved by the system's executable search, including `.cmd` and `.bat` files on Windows. | see business reason | prompt | integrations-28 |

## Readiness
Path A, checked by Claude.

## Derived rules
| Rule | Text when recorded |
|---|---|
| integrations-1 | The plugin never runs a git command that changes the repository, the index, the working tree, the configuration or a remote, nor any command that contacts a remote (`clone`, `fetch`, `pull`). |
| integrations-2 | The plugin uses only the read-only git commands `status`, `diff`, `log` and `ls-files`. |
| integrations-3 | Without a git repository, every feature that reads git still works by other means or reports that the source is missing. |
| integrations-4 | Creating `.amber/.gitignore` is not a git operation and is allowed. |
| integrations-5 | The plugin's manifest declares the name `sdd-amber`, a version, a description, an author, a license and keywords, and the minimum Claude Code version `>=2.1.353` under `engines`. |
| integrations-6 | The manifest's version is increased with every release of the plugin. |
| integrations-7 | Components are found by the standard layout (skills, agents, hooks, `bin/`) and are not listed in the manifest. |
| integrations-8 | A marketplace file in the same repository lists the plugin `sdd-amber` with the source `./`, and `claude plugin validate . --strict` passes on the repository. |
| integrations-9 | Nothing is ever written into the plugin's installation directory. |
| integrations-10 | The plugin refers to its own files only through the plugin-root variable, which is substituted in hook commands and in skill and agent bodies. |
| integrations-11 | The plugin works with Claude Code's plugin cache copy and references no file outside its own directory. |
| integrations-12 | Skills are invoked as `/sdd-amber:<skill-name>` and agents are addressed as `sdd-amber:<agent-name>`. |
| integrations-13 | The plugin uses only the plugin-agent frontmatter fields `name`, `description`, `tools`, `model` and `maxTurns`. |
| integrations-14 | The plugin uses only the hook events `SessionStart`, `PreToolUse`, `PostToolUse` and `Stop` and the documented hook input and output formats. |
| integrations-15 | The documented headless invocation is `claude -p "/sdd-amber:<skill> <args>" --output-format json` with an explicit tool allowance and permission mode, run in the project directory with the plugin enabled. |
| integrations-16 | A headless run never uses the option that skips plugin hooks. |
| integrations-17 | A headless run's outcome is read from the skill's last-run file and not from the final message text. |
| integrations-18 | For long headless runs the wait ceiling for background agents is removed with the documented environment variable. |
| integrations-19 | The reference integration passes `setting_sources` with only `project`, a deny list for network tools and git writes, and checks that `sdd-amber` appears in the SDK's initialization message, failing the request otherwise. |
| integrations-20 | The reference integration's container image uses Python 3.10 or newer, targets ARM64, installs no separate Claude Code, runs as a non-root user and contains no credentials. |
| integrations-21 | The reference integration reports long-running skill work as busy through the platform's mechanism and never blocks its entrypoint. |
| integrations-22 | The reference integration's client uses session IDs of at least 33 characters. |
| integrations-23 | The reference integration pins the Bedrock models through environment variables and accepts only the aliases `sonnet`, `opus` and `haiku` in a request. |
| integrations-24 | Skill actions of the reference integration are resumable, because a platform session ends after 8 hours. |
| integrations-25 | The program needs only a Python interpreter of version 3.9 or newer and the standard library. |
| integrations-26 | YAML contract files are read only when the optional `yaml` module is importable; otherwise the check is reported as unverified with the advice to store the contract as JSON. |
| integrations-27 | The plugin never installs anything and never makes a network request. |
| integrations-28 | Project commands are started without a shell, with the first element resolved by the system's executable search, including `.cmd` and `.bat` files on Windows. |

## Assumptions
None.
