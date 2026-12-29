# Notify

<!-- amber:area id=notify -->

## Purpose
Other systems, for example a dashboard behind a hosted agent, need to know at once what happens in a project without reading its files. This area delivers the generated documents to queues, streams, brokers and web services whenever they change. The files themselves stay the source; a delivery is a copy.

## Rules
| ID | Rule | Status | Since | Verify | Decision |
|---|---|---|---|---|---|
| notify-1 | A project lists any number of notification targets in its settings; each target has a unique name, a kind, a switch that is off when it is missing, and a list of the document kinds it receives. | implemented | unreleased | test | D00132 |
| notify-2 | After every command and every hook that can change a generated document, each active target receives the documents of its list whose content differs from the last delivery to that target; a new generation time alone is no difference, and states that existed only within one command are not delivered. | implemented | unreleased | test | D00132 |
| notify-3 | A target can name environment conditions: it is active only when every listed variable has the given value, one of the given values or, for `*`, any value; exclusion conditions switch it off in the same way. | implemented | unreleased | test | D00132 |
| notify-4 | ~~Nothing is delivered until the user has confirmed the switched-on targets with the trust command, and a later change to a switched-on target needs a new confirmation.~~ | removed | unreleased | test | D00138 |
| notify-5 | A failed delivery never changes the output or the exit code of the command, is recorded locally without secrets, and is repeated by later commands after a waiting time that grows up to five minutes. | implemented | unreleased | test | D00132 |
| notify-6 | The document kinds are `status`, `progress`, `audit`, `request`, `inbox`, `last-run`, `run-state` and `log`; of the change log only the lines not yet delivered are sent. | implemented | unreleased | test | D00132 |
| notify-7 | Every delivery names the runtime session, or `null` when none is recorded, and a new session or a changed connection makes a target receive every document again. | implemented | unreleased | test | D00132 |
| notify-8 | Connection values can refer to environment variables as `${NAME}`; a password written directly into the settings is a validation error, and a missing variable is a failed delivery. | implemented | unreleased | test | D00133 |
| notify-9 | Queues, streams and brokers receive all changed documents of one moment in one message, a web service receives one request per document. | implemented | unreleased | test | D00132 |
| notify-10 | A message above the size limit of its target is split into one message per document, and a document that is too large on its own is announced without its content, with its size and its file. | implemented | unreleased | test | D00133 |
| notify-11 | One command delivers all documents again at once or only shows what would be delivered, one shows for every target whether it is active and how the last delivery went, and one records the runtime session. | implemented | unreleased | test | D00132 |
| notify-12 | Access to AWS comes from the environment, the container's or machine's role or a locally configured AWS profile, and is never written to a file. | implemented | unreleased | test | D00133 |
| notify-13 | A delivery has a time limit per target, and hooks spend at most three seconds on deliveries. | implemented | unreleased | test | D00133 |
| notify-14 | Switched-on targets receive deliveries without any further confirmation; switching a target on in the settings is the consent. | implemented | unreleased | test | D00138 |

## Fixed requirements
Explicitly demanded by the user. A rebuild must keep these EXACTLY.

| ID | Requirement | Status | Since | Verify | Source |
|---|---|---|---|---|---|
| notify-F1 | The kinds of target are an AWS SQS queue, an AWS Kinesis stream, an Amazon MQ broker and a REST endpoint over HTTP or HTTPS. | implemented | unreleased | test | user request 2026-12-29 |
| notify-F2 | The message wrapper is `{"type": "amber", "version": 1, "runtimeSessionId", "time", "messages": [{"type", "time", "content"}]}`, and more message types can be added to `messages` later. | implemented | unreleased | test | user request 2026-12-29 |
| notify-F3 | The runtime session is stored in `.amber/runtime-session-id`, which git ignores. | implemented | unreleased | test | user request 2026-12-29 |
| notify-F4 | The address of a REST request contains the runtime session and the kind of document. | implemented | unreleased | test | user request 2026-12-29 |

## Rationale
Why the rules exist: the business reason behind them. One entry per reason; an entry may cover several rules.

| Rules | Reason | Basis | Origin |
|---|---|---|---|
| notify-1, notify-2, notify-3, notify-6, notify-7, notify-9, notify-11, notify-F1, notify-F2, notify-F3, notify-F4 | Other systems must learn about a change without polling, and a developer must be able to use different targets locally and in a hosted agent. | stated | D00132 |
| notify-4, notify-8, notify-12 | The settings are shared through git; a foreign project must not be able to send data or credentials away unnoticed. | derived | D00134 |
| notify-5, notify-10, notify-13 | An unreachable receiver must not stop the work on the project. | derived | D00133 |
| notify-14 | Only trusted code owners change the settings, so a second confirmation of a reviewed change adds work without protection. | stated | D00138 |

## Out of scope
None.

## Open points
None.
