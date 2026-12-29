# D00133 – Targets are reached with the standard library and secrets come from the environment

- Status: accepted
- Date: 2026-12-29
- Version: unreleased
- Origin: ai
- Supersedes: —
- Rules: notify-8, notify-10, notify-12, notify-13

## Context
The plugin may only use the standard library, but AWS services are normally reached with an SDK, and connection data differs per environment.

## Decision
SQS and Kinesis are called over HTTPS with self-made request signatures. ActiveMQ on Amazon MQ is reached over STOMP, RabbitMQ over its management interface. Values in the settings can refer to environment variables; passwords must. Credentials come from the environment, the container or machine role, or an existing AWS command-line profile. Time and size are limited per target.

## Consequences
No installation is needed. Rarely used ways to sign in to AWS work only through the AWS command line. The RabbitMQ management interface is meant for moderate volume, which is enough for state changes.

## Alternatives considered
- Requiring boto3 and a message library - rejected: breaks the mandate tech-F1.
- Using them when they happen to be installed - rejected: two code paths with different behavior.
- AMQP for RabbitMQ - rejected: a large protocol for little gain.
