# Notifications: push every change to another system

By default another system **reads** the files in `.amber/` ([files.md](../files.md)). With notifications the plugin **sends** them: after every command and every hook that changed one of the files, each target you switched on gets the new content. The files are written as before; a notification is a copy.

The feature belongs to the plugin, not to AgentCore. It works on a laptop too. This page starts with AgentCore because a container that ends takes its files with it.

```mermaid
flowchart LR
  C["command or hook"] --> F["status.json, progress.json, audit/index.json, request.json"]
  F --> D{"changed since the last delivery?"}
  D -- "yes" --> T["each active target"]
  T --> Q["SQS"]
  T --> K["Kinesis"]
  T --> M["Amazon MQ"]
  T --> R["REST endpoint"]
```

## In five minutes

1. Add a target to `.amber/amber.json`:

   ```json
   {
     "notifications": [
       {
         "name": "dashboard",
         "type": "sqs",
         "enabled": true,
         "send": ["status", "progress"],
         "whenEnv": { "AGENT_ENV": "agentcore" },
         "queueUrl": "https://sqs.eu-central-1.amazonaws.com/123456789012/amber-events"
       }
     ]
   }
   ```

2. Look at what would be sent, without sending it. Set the variable of the condition for this call:

   ```sh
   AGENT_ENV=agentcore sdd-amber notify send --dry-run
   ```

3. Confirm the target. **Nothing is sent before this step**, see [Trust](#trust-nothing-leaves-without-your-consent):

   ```sh
   sdd-amber trust
   ```

4. Send once by hand and look at the result:

   ```sh
   AGENT_ENV=agentcore sdd-amber notify send
   sdd-amber notify status
   ```

From now on every change is sent by itself.

## The settings of a target

| Key | Meaning | Default |
|---|---|---|
| `name` | your name for the target; small letters, digits and `-`; unique | required |
| `type` | `sqs`, `kinesis`, `mq` or `rest` | required |
| `enabled` | the switch | `false` |
| `send` | which documents this target gets, see below | required |
| `whenEnv` | send only when **all** these environment variables match | always |
| `unlessEnv` | do not send when **one** of these variables matches | never |
| `timeoutSeconds` | how long one message may take (0.1 to 60) | `5` |
| `maxBytes` | size limit of one message | 1,000,000 for `sqs` and `kinesis`, 10,000,000 for `mq` and `rest` |

What you can put into `send`:

| Value | File | Send it when the receiver wants to |
|---|---|---|
| `status` | `.amber/status.json` | show whether somebody must act, and the numbers of the project |
| `progress` | `.amber/progress.json` | draw a progress bar of a run |
| `audit` | `.amber/audit/index.json` | show which wishes are built and covered; this is the largest file |
| `request` | `.amber/inbox/request.json` | let people answer questions, see [questions-and-answers.md](questions-and-answers.md) |
| `inbox` | `.amber/inbox/status.json` | show the inbox without answering |
| `last-run` | `.amber/.state/last-run/<skill>.json` | react when a skill ended |
| `run-state` | run state files | find out why a run stopped |
| `log` | new lines of `.amber/.state/log.jsonl` | keep a history of every change |

Each field of these files is explained in [files/index.md](../files/index.md).

## Send only in AgentCore, or only locally

The example's `Dockerfile` sets `ENV AGENT_ENV=agentcore`. A condition on this variable separates the places:

| Goal | Setting |
|---|---|
| only in AgentCore | `"whenEnv": { "AGENT_ENV": "agentcore" }` |
| everywhere except AgentCore | `"unlessEnv": { "AGENT_ENV": "agentcore" }` |
| in AgentCore and in the test container | `"whenEnv": { "AGENT_ENV": ["agentcore", "test"] }` |
| only where a variable exists, with any value | `"whenEnv": { "DASHBOARD_TOKEN": "*" }` |
| only for the production stage in AgentCore | `"whenEnv": { "AGENT_ENV": "agentcore", "STAGE": "prod" }` |

A complete example. The hosted agent feeds a queue and the dashboard; a developer gets the same data on a small local server:

```json
{
  "notifications": [
    {
      "name": "events", "type": "sqs", "enabled": true, "send": ["status", "progress", "request"],
      "whenEnv": { "AGENT_ENV": "agentcore" },
      "queueUrl": "https://sqs.eu-central-1.amazonaws.com/123456789012/amber-events.fifo"
    },
    {
      "name": "dashboard", "type": "rest", "enabled": true, "send": ["status", "progress", "audit"],
      "whenEnv": { "AGENT_ENV": "agentcore" },
      "url": "https://dashboard.example.com/api/sessions/{runtimeSessionId}/{type}",
      "headers": { "Authorization": "Bearer ${DASHBOARD_TOKEN}" }
    },
    {
      "name": "local", "type": "rest", "enabled": true, "send": ["status", "progress"],
      "unlessEnv": { "AGENT_ENV": "*" },
      "url": "http://localhost:3000/sessions/{runtimeSessionId}/{type}"
    }
  ]
}
```

## The message

Every target gets the same wrapper (schema `templates/schemas/notification.schema.json`):

```json
{
  "type": "amber",
  "version": 1,
  "runtimeSessionId": "3f0c9f6e-5a0e-4c53-9d5b-0c3a1f1f8e11",
  "time": "2026-12-29T10:15:00+01:00",
  "messages": [
    { "type": "status", "time": "2026-12-29T10:14:59+01:00", "content": { "schema": "sdd-amber/status" } },
    { "type": "progress", "time": "2026-12-29T10:14:58+01:00", "content": { "schema": "sdd-amber/progress" } }
  ]
}
```

| Field | Meaning | Use it to |
|---|---|---|
| `type`, `version` | always `amber` and `1` | recognise the message; refuse a version you do not know |
| `runtimeSessionId` | the AgentCore session, or `null` outside AgentCore ([session.md](session.md)) | find the right project in your system |
| `time` | when the message was sent | measure delays |
| `messages[].type` | one of the values of `send` | choose the handler; **skip types you do not know**, more will follow |
| `messages[].time` | when the file was written | keep the newest state when messages arrive in another order |
| `messages[].content` | the complete file (for `log`: `{"entries": [...]}` with the new lines) | replace what you stored |
| `messages[].omitted` | only when a file is too large: `reason`, `bytes`, `file`; `content` is then `null` | fetch the document with the `status`, `progress` or `audit` action |

`sqs`, `kinesis` and `mq` get all files that changed together in one message. `rest` gets one request per file.

### What a receiver must know

- **You get the latest state, not every step.** If one command writes a file three times, you get the last version.
- **A message can arrive twice**, for example when the answer of your server got lost. Replace the stored document; do not count messages.
- **Order.** Compare `messages[].time` before you replace something.

A receiver in Python:

```python
import json

def handle(body, store):
    event = json.loads(body)
    if event.get("type") != "amber" or event.get("version") != 1:
        return
    session = event["runtimeSessionId"] or "none"
    for message in event["messages"]:
        key = (session, message["type"])
        known = store.get(key)
        if message["content"] is not None and (known is None or known["time"] <= message["time"]):
            store[key] = message
```

Then `store[(session, "status")]["content"]["nextAction"]` says who must act, and `store[(session, "progress")]["content"]["percent"]["steps"]` fills the progress bar.

## The four kinds of target

Values can contain `${NAME}`. It is replaced by the environment variable. **Never write a password or a token into `amber.json`**, because the file is in git. `sdd-amber validate` reports a written-down `password` or `Authorization` header as an error.

### Amazon SQS

```json
{ "name": "events", "type": "sqs", "enabled": true, "send": ["status"],
  "queueUrl": "https://sqs.eu-central-1.amazonaws.com/123456789012/amber-events" }
```

- The region comes from the address. `region` overrides it.
- With a FIFO queue (`….fifo`) the session is the message group, so the messages of one session keep their order.
- Permission: `sqs:SendMessage` on the queue.

### Amazon Kinesis

```json
{ "name": "stream", "type": "kinesis", "enabled": true, "send": ["progress", "log"],
  "streamName": "amber-events", "region": "eu-central-1" }
```

- `streamArn` can replace `streamName` and `region`. `endpoint` sets another address, for example for a local test.
- The session is the partition key, so one shard gets all records of a session.
- Permission: `kinesis:PutRecord` on the stream.

### Amazon MQ

ActiveMQ, over the STOMP endpoint of the broker:

```json
{ "name": "broker", "type": "mq", "engine": "activemq", "enabled": true, "send": ["status"],
  "url": "stomp+ssl://b-1234.mq.eu-central-1.amazonaws.com:61614", "destination": "/queue/amber",
  "username": "${MQ_USER}", "password": "${MQ_PASSWORD}" }
```

RabbitMQ, over the management interface of the broker:

```json
{ "name": "broker", "type": "mq", "engine": "rabbitmq", "enabled": true, "send": ["status"],
  "url": "https://b-1234.mq.eu-central-1.amazonaws.com", "routingKey": "amber",
  "username": "${MQ_USER}", "password": "${MQ_PASSWORD}" }
```

- For RabbitMQ, `routingKey` is the name of the queue. With an `exchange` of your own (and a `vhost`) it is the routing key. When no queue matches, the delivery counts as failed.
- The RabbitMQ user needs access to the management interface. This way suits state changes, not thousands of messages per second.
- The container must reach the broker: check its network configuration and the broker's security group.

### REST endpoint

```json
{ "name": "dashboard", "type": "rest", "enabled": true, "send": ["status", "progress", "audit"],
  "url": "https://dashboard.example.com/api/sessions/{runtimeSessionId}/{type}",
  "headers": { "Authorization": "Bearer ${DASHBOARD_TOKEN}" } }
```

The session and the kind of document are part of the address, so each document is one resource that is replaced:

```text
PUT /api/sessions/3f0c9f6e-5a0e-4c53-9d5b-0c3a1f1f8e11/status
PUT /api/sessions/3f0c9f6e-5a0e-4c53-9d5b-0c3a1f1f8e11/progress
PUT /api/sessions/3f0c9f6e-5a0e-4c53-9d5b-0c3a1f1f8e11/audit
```

- Without a session the address contains `none`.
- `method` can be `PUT` (default), `POST` or `PATCH`.
- Every answer from 200 to 299 is a success. Redirects are not followed, so that a token never reaches another server.
- Use `https`. `http` is meant for your own machine.

## Access to AWS

`sqs` and `kinesis` need AWS credentials. They are used for the request and never stored. The first source that exists wins:

1. `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` and `AWS_SESSION_TOKEN`
2. the role of the container (`AWS_CONTAINER_CREDENTIALS_…`)
3. the profile in `AWS_PROFILE`, also with single sign-on; needs the AWS command line version 2
4. the role of the machine, which includes the **execution role of the AgentCore runtime**

In AgentCore you configure nothing: add the permission to the execution role. Limit it to the one queue or stream:

```json
{ "Effect": "Allow", "Action": "sqs:SendMessage",
  "Resource": "arn:aws:sqs:eu-central-1:123456789012:amber-events" }
```

## Trust: nothing leaves without your consent

`amber.json` comes with the repository. Without a safeguard a cloned project could send its content, or a value from your environment, to a stranger. Therefore switched-on targets need the same confirmation as the project's commands: `sdd-amber trust` shows them and stores your consent. Changing or adding a switched-on target needs a new confirmation.

**In the AgentCore example the container confirms by itself** (`SDD_AMBER_TRUST=1` is the default). Whoever can change `amber.json` in the repository then decides where data goes, with the container's environment and execution role. Point the runtime only at repositories you control, or set `SDD_AMBER_TRUST=0`.

## When something does not arrive

`sdd-amber notify status` shows every target:

| You see | Meaning | Do |
|---|---|---|
| `inactive (off)` | `enabled` is not `true` | switch it on |
| `inactive (environment)` | `whenEnv` or `unlessEnv` does not fit here | check the variable in the container |
| `inactive (not-trusted)` | not confirmed, or changed since | `sdd-amber trust` |
| `error: HTTP status 403` | the receiver refused | permission of the role, or the token |
| `error: environment variable … is not set` | a `${NAME}` has no value | set it in the runtime's environment |
| `error: no connection (…)` | address, network or TLS | network configuration, security group |

- A failed delivery never fails a command or a skill. It is tried again by a later command, after 5 seconds at first and then in growing steps up to 5 minutes.
- `sdd-amber notify send` sends everything now and does not wait. It exits with `1` when a target failed. `--target <name>` limits it.
- Deliveries happen when commands and hooks run. After the last command of a session nothing sends a failed message again. Call `notify send` at the end when the last state matters.
- A hook spends at most 3 seconds on deliveries.
