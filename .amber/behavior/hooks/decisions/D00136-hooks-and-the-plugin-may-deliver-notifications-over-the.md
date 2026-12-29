# D00136 – Hooks and the plugin may deliver notifications over the network

- Status: accepted
- Date: 2026-12-29
- Version: unreleased
- Origin: user
- Supersedes: —
- Rules: hooks-4, hooks-71, integrations-27, integrations-29

## Context
D00132 introduced the delivery of changed documents. Two more rules still forbade every network use: one for hooks, one for the plugin as a whole.

## Decision
Both rules are replaced. Hooks and commands may use the network for this one purpose. The guard hook, which runs before every tool call, never delivers anything.

## Consequences
Without active targets nothing changes: no hook opens a connection. With an active target a hook can take up to three seconds longer.

## Alternatives considered
- Deliver only from commands, not from hooks - rejected: a change written by a hook would arrive late or never.
