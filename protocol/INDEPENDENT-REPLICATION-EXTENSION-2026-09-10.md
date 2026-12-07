# Independent replication extension protocol

Date frozen: 2026-09-10 (Asia/Shanghai)  
Status: `FROZEN BEFORE SOURCE-OUTCOME INSPECTION`

## Purpose

This extension tests whether the evidence rule frozen for Draft 2.0 can be
applied outside the original 40-path census. It does not modify, pool with, or
retroactively expand that census. The extension can contribute one of four
outcomes: an additional strict implementation cluster, a legal ownership
transfer, an evidence-limited boundary, or a scoped null result.

## Selection rule

Projects were selected before source-outcome inspection because they are
first-party Agent frameworks, expose an MCP or equivalent tool integration,
were absent from the original eleven repositories, and add implementation or
ownership diversity. Selection did not use a known failure-identity issue or
patch. Search-engine issue results encountered during availability checking are
not eligibility evidence and will not be used to register or score candidates.

| ID | Repository | Frozen revision | Diversity role | Frozen module scope |
|---|---|---|---|---|
| E1 | `huggingface/smolagents` | `30bb1161095dbae2271e6bc3cc4c219cc3897a57` | independent Python framework; MCP-to-tool wrapper | first-party MCP client/tool collection, tool execution result, and immediate Agent consumer |
| E2 | `strands-agents/sdk-python` | `66101c7d5f810dc744b5be18b933af3441e00210` | independent Python framework; explicit Agent tool result model | first-party MCP client/agent tool, tool result type, and immediate Agent loop consumer |
| E3 | `i-am-bee/beeai-framework` | `6a8b28f54073790f9a8135320a0e9ed1d4cef602` | independent TypeScript implementation and ownership model | TypeScript MCP tool integration, native tool result/error type, and immediate Agent consumer |

## Frozen discovery vocabulary

For each scoped module, enumerate definitions and reads/writes connected to:

- source carriers: `isError`, `is_error`, typed error result, tool-execution
  exception, or an equivalent explicitly documented failed-result state;
- target carriers: typed error/result status, native exception/error channel,
  provider tool-result status, or an explicit ownership-transfer decision;
- mapper operations: object construction, field projection, wrapper return,
  serialization, and error-to-result conversion;
- consumers: retry/error budget, abort/finalization, provider request mapper,
  persistence/replay, hook/metric classification, or Agent-loop branching.

Aliases are followed only when reached from these registered scoped modules.
Unrelated provider adapters, server-side MCP export, application plugins, and
community integrations are out of scope.

## Frozen decision rule

A path is eligible only if all five conditions are supported:

1. the source expresses machine-readable failure;
2. the first-party boundary owns the relevant transformation;
3. the target can express failure;
4. a first-party consumer depends on the target distinction; and
5. no documented or executable ownership transfer makes loss legal.

Eligible paths are classified as `LEGAL` or `STRICT_LAUNDERING`. A carrier
mapping without an executable consumer is `CARRIER_ONLY`; an unresolved
contract/ownership obligation is `UNCERTAIN`; a missing conjunct is
`INELIGIBLE`. Consumer sensitivity or a repair is causal support, not the source
of the obligation.

## Execution and controls

For every eligible strict candidate, run the same consumer with:

1. the observed failed input through the boundary;
2. the same failed input with the target failure carrier preserved through the
   real mapper or a source-equivalent minimal mapper edit; and
3. an ordinary successful input.

The extension uses deterministic providers/stubs and first-party public entry
points when feasible. At least two ordinary successful inputs are checked for a
strict implementation cluster. No LLM judge or paid provider call is permitted.

## Stop rule

The extension ends when every carrier occurrence reached within the three
frozen module scopes is either registered as a path or excluded with a reason.
It does not expand because positives are absent or stop because a target number
of positives is reached. A project with no eligible path remains a reported
scoped null.

## Interpretation

- A new strict cluster strengthens cross-implementation replication.
- A legal ownership transfer strengthens the rule's discriminating value.
- An uncertain case exposes a limit of contract reconstruction.
- No strict path constrains the phenomenon's observed scope; it is not evidence
  of global absence.

All extension IDs, data, probes, and review records remain separate from the
Draft 2.0 denominator and will be reported as a post-baseline extension.
