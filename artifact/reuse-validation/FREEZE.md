# Independent reuse validation freeze

Frozen on 2026-09-11 before inspecting the selected mapper implementations in
their pinned revisions. This extension is separate from the original census and
the first BeeAI/Strands/smolagents extension.

## Objective

Test whether the existing failure-status evidence procedure can be applied to
new integration families without changing its shared relation or its six-way
boundary disposition. The experiment does not target positive findings.

## Selection rule

Projects were selected by architecture before reading candidate outcomes:

1. not present in the original eleven-project census or the first extension;
2. a first-party MCP or tool-integration module is present;
3. the upstream protocol exposes a machine-readable failure carrier;
4. the projects add language/runtime diversity or a distinct integration style;
5. public issue labels, patches, and bug reports are not used to select paths.

## Frozen projects and scopes

| ID | Project | Revision | Frozen module scope | Selection reason |
|---|---|---|---|---|
| R1 | Semantic Kernel | `ca40aa7226531d28a721d0ca0e451d0aaf86dafc` | Python MCP connector and its first-party result consumer | Python kernel integration; typed MCP source |
| R2 | Agno | `00190384293c4626a32cdec783ba9c99b0eac152` | Python MCP wrapper/utilities and first-party tool-result consumer | Python agent runtime; independent tool wrapper |
| R3 | Mastra | `e872dd6619f3a5a46f1158b190b02f607b74d191` | TypeScript MCP client/tool adapter and first-party agent result consumer | TypeScript runtime; independent provider/tool abstraction |

The unit is one source-to-consumer boundary per project. Aliases or sync/async
variants remain one implementation unit unless they contain distinct mapper
logic.

## Frozen decision procedure

For each project:

1. identify the protocol failure carrier and the first-party mapper;
2. identify a target failure carrier and a first-party consumer that changes a
   deterministic state or branch;
3. establish a preservation obligation from normative text, first-party typed
   semantics, or an explicitly identified implementation-derived round trip;
4. exclude explicit responsibility transfer and documented lossy conversion;
5. if eligible, compare observed failure, preserved failure, and ordinary
   success under the same consumer; if a local mapper edit is meaningful, run
   the repaired-failure condition as well;
6. retain `LEGAL_PRESERVATION`, `LEGAL_TRANSFER`, `CARRIER_ONLY`, `INELIGIBLE`,
   and `INSUFFICIENT_EVIDENCE` results alongside any
   `STRICT_STATUS_LOSS` result.

The shared strict relation remains:

`observed_failure.consumer == ordinary_success.consumer`

and

`observed_failure.consumer != preserved_failure.consumer`.

An eligible boundary is not automatically affected. An affected classification
requires the relation above and a preservation obligation.

## Frozen controls

- empty failed result, when representable;
- successful result containing error-like words;
- call identifier and diagnostic preservation when applicable;
- public entry point when it can be exercised without an external provider;
- identical consumer/configuration across compared conditions.

## Frozen success and stop rules

The extension is useful if at least two new projects reach a final disposition
without changing the shared relation or schema vocabulary. A new defect is not
required. Report adapter nonblank LOC, manual contract evidence, generated
condition/control cells, and all disposition decisions.

Stop after the three scopes are completely disposed. Do not add projects because
the selected set lacks an affected case. A project that lacks a target carrier,
executable consumer, or adequate contract evidence is recorded and stopped at
that gate rather than being replaced.

## Frozen shared artifacts

| Artifact | SHA-256 |
|---|---|
| `protocol/failure-status-preservation-test-case.schema.json` | `B84DDE533FA619305021A689CB75C0314EA2D89840632C16959C560CBDF50820` |
| `scripts/validate_failure_status_protocol.py` | `A6739CAB90229B33B6B98C1F585E89C820F2113D56035A9D83058C48CE370AAB` |
| `data/protocol/cases.jsonl` | `FDCD336DF4532975F5FC3DE39361DA82AE7721555520385B588BFCC5F63627A4` |

The original validator is a six-case evidence validator and is not modified by
this extension. A separate reuse driver may load the same schema and evaluate
new declarations with the same relations; it may not add a new disposition or
change the meaning of a relation after results are known.

## Post-freeze rule amendment

Application to R1--R3 exposed an inconsistency between the conjunctive gate and
the old label `LEGAL_TRANSFER`: Agno had no target failure carrier, so calling
it an eligible conforming path would contradict the frozen target/consumer
requirements. The observations and frozen relation were not changed. The
eligibility rule was amended in `POST-FREEZE-RULE-AMENDMENT.md`:

- explicit, evidenced responsibility transfer exits as `TRANSFER_STOP` before
  the preservation/loss relation;
- absence of both a target control carrier and an explicit transfer exits as
  `NO_TARGET_STOP`;
- rejected promises and typed exceptions count as machine-readable target
  control carriers, not only object fields.

This amendment does not alter the reuse observations or the v1 relation
commitments. A separate row-level audit reapplies it to the original 40-path
table and moves P7-01 to transfer-stop, yielding a final 39-path denominator.
