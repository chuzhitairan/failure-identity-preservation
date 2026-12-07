# Current-census independent review adjudication

Date: 2026-09-10

## Result

The completed review contains all 60 frozen candidates and no blank required fields. Raw eligibility agreement is 51/60 (Cohen's kappa 0.685). Raw outcome agreement is also 51/60 (kappa 0.743). The two disagreement sets cover 11 unique paths. The reviewer judged the supplied contract evidence sufficient for 45 paths and requested follow-up for 15; fourteen of those 15 are excluded or carrier-only paths, while P3-02 is the one main-census legal control requiring a consumer-definition clarification.

The raw strict count is eight, but the set is not identical to the frozen set. After source adjudication, the final census remains 40 closed-loop paths: 32 legal and eight strict. No frozen label changes. P2-11's target-carrier wording is corrected to remove an unsupported reference to an ERROR port.

All eight frozen strict paths and 31/32 frozen legal paths were judged to have sufficient contract evidence. Under a conservative consensus-only rule--frozen strict, review strict, and review contract evidence sufficient--six paths remain (`P2-10`, `P3-01`, `P7-04`, `P7-05`, `P9-03`, and `P9-04`). They preserve all four implementation clusters and all three conservative lineages. This sensitivity is a robustness subset, not a replacement denominator.

## Disagreement resolutions

| Path | Review difference | Resolution |
| --- | --- | --- |
| P1-01 | Ineligible → documented lossy | Retain ineligible. `ToolOutput` has no canonical failure slot, so the target-capability conjunct fails first. |
| P1-02 | Ineligible → documented lossy | Retain ineligible. The handled-exception path intentionally constructs a text-only target without a failure carrier. |
| P1-03 | Ineligible → closed-loop legal | Retain ineligible. Hosted execution is provider-owned; local persistence sanitizes an already formed item and no matched local consumer is executable. |
| P2-11 | Closed-loop legal → documented lossy | Retain legal, but correct the target description. `_process_result` consumes `is_error`, writes an error-prefixed result state, and suppresses success messages, `autoSend`, and conversation effects. Normal `ActionComplete` is workflow completion, not success classification of the tool result. |
| P3-02 | Closed-loop legal → carrier-only | Retain legal under the frozen open-protocol rule. The mapper and pinned regression execute `FunctionResultContent.Error → CallToolResult.IsError`; MCP defines the target semantics. Report only request-semantic evidence. |
| P3-06 | Carrier-only → strict | Retain carrier-only. The AG-UI carrier is omitted, but the dependent external client/replay consumer is not executed. Target equality alone is not a matched consumer consequence. |
| P3-07 | Documented lossy → strict | Retain documented lossy. The pinned `TestFunctionResultContent_ErrorNotSerialized` test explicitly requires `Error` to disappear during serialization. |
| P7-01 | Closed-loop legal → ineligible | Retain legal. Without a callback the exception is rethrown; when a callback returns a response, the framework explicitly transfers handling responsibility before building its response and telemetry state. |
| P9-01 | Strict → legal | Retain strict. The cited callback-result branch preserves callback-supplied `ToolOutput`, but the frozen source is a `ToolOutput` returned directly by the wrapped function and reconstructed with default `is_error=false`. |
| P9-02 | Strict → legal | Retain strict for the same direct-return/callback distinction; matched public-entry execution confirms that `error_on_tool_error` receives the reset flag. |
| P10-01 | Carrier-only → closed-loop legal | Retain carrier-only. The local mapper emits Bedrock `status=error`, but no downstream Bedrock consumer branch is executed. |

## Interpretation

The review strengthens the paper in two ways. First, it confirms that most candidate dispositions can be reconstructed from source evidence without seeing the result totals. Second, the disagreements expose where the operational rule needs care: conjunct ordering, ownership transfer, open-protocol consumers, and the distinction between a direct function return and a callback override.

It does not support claiming perfect independent reproducibility. The paper therefore reports the raw 51/60 agreement and the strict-set swaps, not only the adjudicated totals.
