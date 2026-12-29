# Integrations

<!-- amber:area id=integrations -->

## Purpose
Everything external the plugin uses and depends on: the Claude Code mechanics (plugin layout, skills, agents, hooks, headless runs), read-only git, Python, the project's own commands and the platform pieces of the reference integration. These are contracts the plugin must keep.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| integrations-1 | The plugin never runs a git command that changes the repository, the index, the working tree, the configuration or a remote, nor any command that contacts a remote (`clone`, `fetch`, `pull`). | implemented | unreleased | test | D00001 |
| integrations-2 | The plugin uses only the read-only git commands `status`, `diff`, `log` and `ls-files`. | implemented | unreleased | test | — |
| integrations-3 | Without a git repository, every feature that reads git still works by other means or reports that the source is missing. | implemented | unreleased | test | — |
| integrations-4 | Creating `.amber/.gitignore` is not a git operation and is allowed. | implemented | unreleased | test | — |
| integrations-5 | The plugin's manifest declares the name `sdd-amber`, a version, a description, an author, a license and keywords, and the minimum Claude Code version `>=2.1.353` under `engines`. | implemented | unreleased | test | D00045 |
| integrations-6 | The manifest's version is increased with every release of the plugin. | implemented | unreleased | test | D00045 |
| integrations-7 | Components are found by the standard layout (skills, agents, hooks, `bin/`) and are not listed in the manifest. | implemented | unreleased | test | — |
| integrations-8 | ~~A marketplace file in the same repository lists the plugin `sdd-amber` with the source `./`, and `claude plugin validate . --strict` passes on the repository.~~ | removed | — | test | D00046, D00145 |
| integrations-9 | Nothing is ever written into the plugin's installation directory. | implemented | unreleased | test | — |
| integrations-10 | The plugin refers to its own files only through the plugin-root variable, which is substituted in hook commands and in skill and agent bodies. | implemented | unreleased | test | — |
| integrations-11 | The plugin works with Claude Code's plugin cache copy and references no file outside its own directory. | implemented | unreleased | test | — |
| integrations-12 | Skills are invoked as `/sdd-amber:<skill-name>` and agents are addressed as `sdd-amber:<agent-name>`. | implemented | 0.1.0 | test | — |
| integrations-13 | The plugin uses only the plugin-agent frontmatter fields `name`, `description`, `tools`, `model` and `maxTurns`. | implemented | 0.1.0 | test | — |
| integrations-14 | The plugin uses only the hook events `SessionStart`, `PreToolUse`, `PostToolUse` and `Stop` and the documented hook input and output formats. | implemented | unreleased | test | — |
| integrations-15 | The documented headless invocation is `claude -p "/sdd-amber:<skill> <args>" --output-format json` with an explicit tool allowance and permission mode, run in the project directory with the plugin enabled. | implemented | 0.1.0 | review | D00049 |
| integrations-16 | A headless run never uses the option that skips plugin hooks. | implemented | 0.1.0 | review | D00049 |
| integrations-17 | A headless run's outcome is read from the skill's last-run file and not from the final message text. | implemented | unreleased | test | — |
| integrations-18 | For long headless runs the wait ceiling for background agents is removed with the documented environment variable. | implemented | unreleased | review | — |
| integrations-19 | The reference integration passes `setting_sources` with only `project`, a deny list for network tools and git writes, and checks that `sdd-amber` appears in the SDK's initialization message, failing the request otherwise. | implemented | 0.1.0 | test | D00051 |
| integrations-20 | The reference integration's container image uses Python 3.10 or newer, targets ARM64, installs no separate Claude Code, runs as a non-root user and contains no credentials. | implemented | 0.1.0 | review | D00052 |
| integrations-21 | The reference integration reports long-running skill work as busy through the platform's mechanism and never blocks its entrypoint. | implemented | 0.1.0 | test | — |
| integrations-22 | The reference integration's client uses session IDs of at least 33 characters. | implemented | 0.1.0 | test | — |
| integrations-23 | The reference integration pins the Bedrock models through environment variables and accepts only the aliases `sonnet`, `opus` and `haiku` in a request. | implemented | 0.1.0 | test | D00053 |
| integrations-24 | Skill actions of the reference integration are resumable, because a platform session ends after 8 hours. | implemented | 0.1.0 | test | — |
| integrations-25 | The program needs only a Python interpreter of version 3.9 or newer and the standard library. | implemented | 0.1.0 | test | — |
| integrations-26 | YAML contract files are read only when the optional `yaml` module is importable; otherwise the check is reported as unverified with the advice to store the contract as JSON. | implemented | unreleased | test | — |
| integrations-27 | ~~The plugin never installs anything and never makes a network request.~~ | removed | 0.1.0 | test | D00136 |
| integrations-28 | Project commands are started without a shell, with the first element resolved by the system's executable search, including `.cmd` and `.bat` files on Windows. | implemented | 0.1.0 | test | — |
| integrations-29 | The plugin never installs anything and makes no network request except the delivery of notifications. | implemented | 0.2.0 | test | D00136 |
| integrations-30 | A marketplace file in the same repository lists the plugin `sdd-amber` with the source `./`, and `claude plugin validate .` passes on the repository; the only accepted warning is the one about the root `CLAUDE.md`. | implemented | unreleased | review | D00145 |

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|
| integrations-F1 | The plugin is called `sdd-amber`, and its manifest is `.claude-plugin/plugin.json`. | implemented | unreleased | test | build-instructions-v2.md section 4.2 |
| integrations-F2 | The plugin never performs git write operations, in skills, hooks and the command line alike. | implemented | unreleased | test | build-instructions-v2.md section 1.3, principle 9 |
| integrations-F3 | The runtime requirement is Python 3.9 or newer with the standard library only. | implemented | unreleased | test | build-instructions-v2.md section 0.3 and 4.3 |

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| integrations-1, integrations-2, integrations-3, integrations-4 | The user reviews and commits everything; the plugin must not take that control away. | stated | D00001 |
| integrations-5, integrations-6, integrations-7, integrations-8, integrations-9, integrations-10, integrations-11, integrations-12, integrations-13, integrations-14 | The plugin must follow what Claude Code documents, and the verified facts are the technical basis of the design. | stated | D00045 |
| integrations-15, integrations-16, integrations-17, integrations-18 | Other systems must be able to start skills headless and read results reliably. | stated | D00049 |
| integrations-19, integrations-20, integrations-21, integrations-22, integrations-23, integrations-24 | The reference integration must run with the real platform conventions and protect the host. | stated | D00041 |
| integrations-25, integrations-26, integrations-27, integrations-28 | Scripts and project commands must run the same way on every supported platform. | stated | D00013 |
| integrations-F1, integrations-F2, integrations-F3 | Names and platform requirements are user mandates. | stated | D00001 |
| integrations-29 | Changes must reach other systems also when a hook wrote them; everything else keeps working offline. | derived | D00136 |
| integrations-30 | Users install from this repository, and the plugin is developed with its own rules. | derived | D00145 |

## Out of scope
Installing software, network access other than notifications, and the project's own build or deployment tooling.

## Open points
None.
