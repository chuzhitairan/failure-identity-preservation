# Implementation-derived threshold clarification

Date: 2026-09-14

## Status

`CLARIFICATION / ZERO DISPOSITION CHANGES`

The three-link formulation in Draft 5.0 operationalizes the affirmative-evidence
rule already used in the census and extension. It does not add a new eligibility
criterion after results were known. The earlier rule required protocol,
first-party type/test, or documented ownership evidence to connect the source
failure class to the registered target channel; consumer sensitivity and the
absence of another receiver were explicitly insufficient.

The explicit formulation separates that rule into three positive links:

1. the registered mapper owns translation of typed values carrying the exact
   source-failure category in the registered lifecycle;
2. a paired adapter/test for the same result category, or a base contract plus
   same-language tests for operationally comparable execution failures,
   supports the correspondence to the registered target channel; and
3. the connection applies before the first registered consumer, unless positive
   first-party evidence transfers responsibility.

The second link permits a bounded implementation inference; it does not require
an explicit normative sentence. It is admitted only when the evidence is tied
to the registered adapter or base contract and lifecycle. If the compared
failure class cannot be related, or positive first-party evidence supports
deliberate asymmetry, loss, or transfer, the result is
`RESPONSIBILITY_UNRESOLVED`. The absence of another receiver is not positive
evidence and cannot establish the correspondence.

Actual access to the source failure member is not a qualification premise.
Failing to inspect or project that member can be the candidate omission.

## Recheck

All 13 items in `RESPONSIBILITY-GATE-APPLICATION.json` were rechecked under this
wording:

- 8 original affected paths retained positive obligation evidence;
- 1 BeeAI extension case retained positive implementation-derived evidence;
- 1 documented legal loss remained `LEGAL_LOSS`;
- 1 absent-target case remained `NO_TARGET_STOP`;
- 2 positive responsibility transfers remained `TRANSFER_STOP`;
- 0 items moved to or from `RESPONSIBILITY_UNRESOLVED`;
- 0 denominator, cluster, lineage, or execution-result changes occurred.

The Java source-first corrections are separate evidence-level corrections. They
apply the existing closed-loop consumer requirement and do not result from a new
obligation threshold.

## ADK source-semantic correction

At pinned ADK revision `a119dd7751082dbbd9a65f71e359abdc2be659cc`, the
forward converters accept typed `FunctionResultStep` / `FunctionResultDelta`
values carrying `is_error`, but construct `FunctionResponse` from `result`
without accessing `is_error`. The implementation-derived obligation therefore
rests on mapper ownership of the paired result abstraction, the module's target
`error`-member convention, and the inverse test
`response.error -> is_error=true`. It does not rest on a false claim that the
faulty forward code already reads the member.

## BeeAI base-contract precision

At pinned BeeAI TypeScript revision
`6a8b28f54073790f9a8135320a0e9ed1d4cef602`, `Tool.run` invokes subclass
`_run`; resolution emits success and returns output, while rejection is
normalized to `ToolError`, emitted as error, and rethrown. `MCPTool._run`
unconditionally resolves an MCP result even when `isError=true`. This direct
base-class result contract, together with same-language negative tests for
comparable external failures, supplies the host-side correspondence.
RequirementAgent demonstrates the consequence; it does not create the mapper
obligation.
