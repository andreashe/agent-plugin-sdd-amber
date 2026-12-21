# D00004 – Billing address as one line of text

- Status: shortcut
- Date: 2026-01-15
- Version: 1.0.0
- Origin: ai
- Supersedes: —
- Rules: members-6

## Context
The address was only needed as printed text on letters.

## Decision
The billing address is stored as one line of text and compared case-insensitively.

## Consequences
Family detection by address (D00006) cannot tell apart two flats with the same street line written differently. This is a known workaround; a rebuild may introduce structured addresses.

## Alternatives considered
- Street, number, postal code and city as separate fields - postponed, see question Q3.
