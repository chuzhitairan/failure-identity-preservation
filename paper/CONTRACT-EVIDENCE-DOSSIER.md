# Contract evidence dossier for the five affected implementation clusters

> **2026-09-16 status:** the historical title and case judgments below are not
> the current adjudication. New Go maintainer counterevidence withdraws its
> affirmative obligation claim. See
> [current overlay](../artifact/contract-audit-20260916/CURRENT-ADJUDICATION.md).
> The older residual-inference rule below also requires the tiered clarification
> in that overlay. Original evidence is retained, not silently relabeled.

Cutoff: original census 2026-09-07 23:59:59 UTC; pre-scoped extension 2026-09-11
Purpose: separate the preservation obligation from the observed consumer branch and from the experimental repair.

## Decision rule

A strict label requires all of the following:

1. the source value already classifies the operation as failed;
2. the mapper owns the conversion into a target that can express the same control distinction;
3. public documentation, first-party types, comments, tests, or a same-type round trip establish that the target carrier is the appropriate representation;
4. no documented responsibility transfer or legal-loss exception applies; and
5. the observed target drives the same consumer state as ordinary success and a different state from a carrier-preserved failure.

Consumer sensitivity and repair success are corroborating evidence. Neither is used alone to infer the preservation obligation.

Absence of an alternative receiver is not affirmative evidence. If the target
channel exists but protocol or first-party evidence does not connect the source
failure class to it, the case is retained as `RESPONSIBILITY_UNRESOLVED` and is
not counted as affected.

For an implementation-derived obligation, item 3 is accepted only when all
three of the following are present:

1. **Owned translation:** the registered first-party mapper owns translation of
   typed values carrying the exact source failure category. The faulty mapper
   need not access that member; failure to inspect or project it can be the
   omission under study.
2. **Positive class-to-channel correspondence:** first-party implementation or
   tests connect that category to the registered target channel. In this study
   the admissible forms are a paired member mapping in the same bidirectional
   adapter, or a shared tool-run contract plus same-language negative tests for
   the same external-execution failure category.
3. **Applicable path:** the correspondence applies before the registered first
   consumer. A positive first-party transfer can stop the obligation. Merely
   failing to find another receiver cannot create it.

If deliberate asymmetry or a different host channel remains compatible with the
positive evidence, the obligation is unresolved rather than inferred from
consumer sensitivity or repair success.

## Obligation evidence at a glance

| Cluster | Direct basis | Covered failure category | Why it applies to this mapper | Author inference |
|---|---|---|---|---|
| C1 MAF Python | First-party source and target types plus the Bedrock status consumer | A populated `FunctionResultContent.exception` from tool execution | The registered outbound and inbound serializers exclusively own the two conversions between those carriers | The typed chain establishes a preservation obligation although no single document states the entire round trip |
| C2 MAF Go | MCP tool-execution-error semantics plus the first-party consecutive-failure policy | `CallToolResult.isError=true`, excluding JSON-RPC errors and configured unknown-call continuation | The registered mapping composes `mcpWrapper.Call` with auto-call's return classification and `FunctionResultContent` construction before the budget | The wrapper's native test requires nil Go error and raw payload preservation; a native error is the causal intervention, and a separately tested target projection preserves that local convention while restoring the budget |
| C3 Google ADK | Paired first-party Interactions conversion functions and their inverse test | `FunctionResultStep/Delta.is_error=true` for the same function-result category | Both directions translate the same first-party result abstraction in one adapter module | The forward preservation obligation is implementation-derived rather than stated by an external protocol |
| C4 LlamaIndex | Same-type `ToolOutput` reconstruction plus first-party policies reading `is_error` | Native `ToolOutput.is_error=true` and the registered MCP error variant | The mapper rebuilds the very type whose status its consumers inspect | The MCP variant extends the direct same-type obligation through the documented MCP-to-`FunctionTool` conversion |
| C5 BeeAI TypeScript | MCP source semantics, `Tool.run`'s success/error interface, RequirementAgent consumption, and same-language failure tests | MCP tool-execution failure comparable to failed external execution, not empty successful output | `MCPTool._run` interprets the complete MCP result immediately before the generic runner assigns success or `ToolError` | Mapping this source category to `ToolError` is implementation-derived; MCP does not mandate exceptions |

The detailed sections below retain the fixed source locations, rejected
alternatives, matched executions, and intervention scope behind each row.

## Implementation-derived obligations under the strongest alternative

| Case | Direct evidence and covered class | Strongest legal alternative | Why the study rejects or retains it | Residual uncertainty |
|---|---|---|---|---|
| Google ADK | The forward converters accept typed `FunctionResultStep/Delta` values carrying `is_error` but construct `FunctionResponse` from `result` without inspecting that member. The same Interactions module states that target errors belong under its `error` member, and its inverse test fixes `response.error -> is_error=true` for the same function-result abstraction. | Deliberate asymmetry: forward failures remain ordinary `result` data although reverse `error` becomes `is_error=true`. | The positive basis is mapper ownership of the paired abstraction plus the first-party error-member convention, not receiver absence. The missing read/projection is the observed omission rather than a qualification premise. | The obligation is inferred from one adapter's paired members and test, not stated normatively. |
| BeeAI TypeScript | `MCPTool._run` owns an MCP tool-execution result immediately before generic `Tool.run`. The base runner emits success when `_run` resolves, but normalizes a rejection to `ToolError`, emits error, and rethrows; same-language negative tests use that channel for comparable external failures. | Preserve the complete MCP JSON and let a later component inspect `isError`. | MCP `isError=true` is the same external-execution failure class, not empty successful output. By unconditionally resolving, the MCP-specific interpretation point selects the base class's success branch. Later JSON inspection is only an alternative considered, not the positive basis. | The class-to-channel correspondence is implementation-derived; MCP does not mandate exceptions. |
| Agno contrast | First-party code comment and regression test route failed MCP output as ordinary `ToolResult` text to the model loop. | Project the source status to a host failure channel. | Positive ownership evidence chooses the textual route, so the rule stops at transfer even though a different error channel could be engineered. | The full model loop was not executed; the disposition rests on fixed source/test evidence. |

The comparison uses positive evidence asymmetrically: the absence of another
receiver never establishes an obligation, while an explicit transfer can stop
the analysis. This is why BeeAI is not classified merely because it has a host
exception type, and why Agno is not classified merely because an alternative
exception-based design is possible.

## Cluster C1: MAF Python to AG-UI

- Paths: P2-10.
- Frozen repository: `microsoft/agent-framework` at `2c49f50cf08ebb6c1687146336f039051f159333`.
- Source meaning: `FunctionResultContent.exception` is populated by the framework's tool-execution failure path and is the machine-readable framework failure carrier.
- Mapper ownership: the registered path is the paired first-party AG-UI route in `python/packages/ag-ui/agent_framework_ag_ui/_message_adapters.py`. The outbound serializer owns conversion from `FunctionResultContent.exception` into a `ToolMessage`, whose public wire failure member is `error`; the inbound serializer owns conversion back into the round-trip `FunctionResultContent` read by the fixed Bedrock consumer. The released serializers omit those two status projections.
- Intermediate and target meanings: AG-UI's pinned `ToolMessageSchema` contains `error` as the wire error carrier (`ag-ui` commit `54c155826620892610d6f9cc0d697d0c6f70ae7c`, `sdks/typescript/packages/core/src/types.ts:149-158`). In this registered compositional route, that field is intermediate; the declared target is the round-trip `Content.exception` consumed by Bedrock.
- First-party consumer meaning: MAF's Bedrock mapper encodes a function-result exception as `toolResult.status="error"` and its absence as `"success"` (`python/packages/bedrock/agent_framework_bedrock/_chat_client.py:575-583`). AWS documents those two values for `ToolResultBlock.status`.
- Obligation connection: the source type supplies the tool-failure exception, the public AG-UI type supplies the wire error member, and the Bedrock mapper supplies the first consumer's error interpretation. Because the registered first-party serializers own the two conversions between those carriers, the outbound obligation is to encode the source exception on the wire and the inbound obligation is to reconstruct it for Bedrock. This is first-party typed-chain evidence, not a claim that the faulty code already performs the mapping.
- Alternative considered: a text-only AG-UI tool result could be legal if the host retained error-handling responsibility. Here the mapper creates the protocol message used by persistence/client consumers and carries no separate host failure state; no such transfer is documented.
- Matched result: the evaluated round trip leaves the consumer-input exception null and Bedrock emits success; restoring that final exception emits error; ordinary success emits success.
- Factorial source intervention: the outbound edit alone exposes the public AG-UI error field, but the released inbound serializer still drops it. Only the outbound-plus-inbound edit reconstructs the exception seen by Bedrock. The two obligations are therefore experimentally separable and both edits are required for the compositional consumer reversal; tested success remains unchanged.

## Cluster C2: MAF Go MCP wrapper

- Paths: P3-01.
- Frozen repository: `microsoft/agent-framework-go` at `86079f91803314c1f3a6bbc249b6f3ed0c933854`.
- Source meaning: MCP revision 2025-06-18 defines `CallToolResult.isError=true` as a tool-execution error, distinct from a JSON-RPC protocol error.
- Mapper ownership: the registered path composes two adjacent first-party conversions. `tool/mcptool/mcp.go:484-497` calls the MCP tool, converts the returned content, and returns `(contents, nil)` without consulting `IsError`. `agent/harness/toolautocall/autocall.go:1070-1119` classifies the return pair as completion or exception, and `:1156-1188` constructs `FunctionResultContent` accordingly.
- Target meaning: the host's `FunctionResultContent.Error` is the native carrier consumed by tool auto-call policy.
- First-party consumer meaning: `agent/harness/toolautocall/autocall.go:88-93` defines the budget as the number of consecutive failing function-invocation iterations and says limit zero fails on the first tool error; `:1043-1064` increments only when `FunctionResultContent.Error != nil`. Read with MCP's “tool-execution error” category, this is the positive, representation-neutral basis for including the in-band failure in the budget.
- Local return convention and alternative: `tool/mcptool/mcp_test.go:40-111` explicitly fails if the in-band error returns a non-nil Go error and separately asserts that raw `IsError=true`, structured content, and metadata survive. MCP also does not mandate a Go native `error`. The required property is preservation in a host representation visible to the budget. The native-error patch deliberately changes the local wrapper convention and is one causal intervention, not the production claim. A second experiment leaves the wrapper unchanged and projects the preserved raw `IsError` during `FunctionResultContent` construction. The pinned wrapper test, limits 0/1/3, success/reset sequence, and both native packages pass; see `artifact/target-construction-validation/REPORT.md`.
- Explicit legal counterexample: `TerminateOnUnknownCalls=false` documents that an unknown call is returned to the provider and processing continues. That state is therefore responsibility transfer, not a strict positive.
- Matched result: repeated `IsError=true` results do not increment the budget; a matched native error does; ordinary success does not.
- Minimum intervention: return a non-nil host error for `IsError=true`; limits 0, 1, and 3 then stop after 1, 2, and 4 failures, while success is unchanged.
- Contract-preserving placement: keep the nil-error wrapper convention and set `FunctionResultContent.Error` from the retained raw MCP result during target construction. This validates compatibility of the local and downstream obligations without claiming the experimental dependency placement is merge-ready.

## Cluster C3: Google ADK Interactions

- Paths: P7-04 and P7-05.
- Frozen repository: `google/adk-python` at `a119dd7751082dbbd9a65f71e359abdc2be659cc`.
- Source meaning: non-streamed `FunctionResultStep.is_error` and streamed `FunctionResultDelta.is_error` classify a failed function result.
- Mapper ownership: `src/google/adk/models/interactions_utils.py:589-675` owns the forward conversion of typed `FunctionResultStep/Delta` values into `types.FunctionResponse`. Both paths construct the target from `result` and omit access to `is_error`; that omission is the candidate defect, not evidence assumed by the qualification rule.
- Target meaning: the module's own inverse conversion treats `FunctionResponse.response={"error": ...}` as `FunctionResultStepParam(is_error=True)`.
- First-party test: `tests/unittests/models/test_interactions_utils.py:358-373` pins that inverse mapping. The same module maps failed code-execution results to `Outcome.OUTCOME_FAILED`, showing that source failure flags are intended to survive conversion when a target carrier exists.
- Positive correspondence: the forward and inverse functions are in the same
  result-translation module and operate on the paired `FunctionResult` /
  `FunctionResponse` abstraction. The inverse unit test fixes
  `response.error -> is_error=true`; the forward functions own conversion of
  the corresponding typed source abstraction while constructing the inverse
  object, but omit its failure member. The module's
  own conversion comment states that a `FunctionResponse` error belongs inside
  the `error` key. This owned member pair is the affirmative basis for the
  obligation.
- Alternative considered: the forward direction could be intentionally
  asymmetric, leaving failures as ordinary `result` data. That interpretation
  conflicts with the mapper's positive error-member convention and inverse
  mapping for the same abstraction unless a first-party rule assigns the
  forward failure category elsewhere. No such rule applies to this registered
  path; that absence is an exclusion check, not the obligation's basis.
- Matched result: the observed function response is read as `is_error=false`; writing the error key yields true; success yields false.
- Minimum intervention: place the failed step/delta payload under the target `error` key; success remains unchanged.

## Cluster C4: LlamaIndex ToolOutput reconstruction

- Paths: P9-01 to P9-04.
- Frozen repository: `run-llama/llama_index` at `d2ac544a27c73d2a68e9c57efec4b2ac0ef99892`.
- Source meaning: `ToolOutput.is_error` is LlamaIndex's native machine-readable failure field and defaults to false (`llama-index-core/llama_index/core/tools/types.py:106-142`). MCP `isError` is the corresponding source carrier for the MCP variant.
- Mapper ownership: `FunctionTool.call/acall` receives a returned `ToolOutput` or MCP result, parses it, and constructs a new `ToolOutput` without preserving the failure field (`function_tool.py:335-411`).
- Target meaning: this is a same-type reconstruction for the native variant, so no cross-abstraction reinterpretation is required. For the MCP variant, `McpToolSpec` explicitly converts MCP tools into `FunctionTool` objects.
- First-party consumer meaning: `FunctionCallingLLM` raises under `error_on_tool_error=True` only for outputs with `is_error`; agent aggregation permits `return_direct` only for outputs where `is_error` is false.
- Alternative considered: the callback path already returns a callback-supplied `ToolOutput` unchanged. There is no documented rule that a function-supplied native `ToolOutput` loses its own failure classification, and no separate host state retains responsibility.
- Matched result: the reconstructed output follows success-default error policy and direct finalization; preserving `is_error` restores the two failure branches; success remains unchanged.
- Minimum intervention: preserve an already typed `ToolOutput` and project MCP `isError` into the newly constructed `ToolOutput`.

## Cluster C5: BeeAI TypeScript MCP result resolution

- Extension flow: frozen pre-scoped BeeAI TypeScript MCP boundary.
- Frozen repository: `i-am-bee/beeai-framework` at
  `6a8b28f54073790f9a8135320a0e9ed1d4cef602`.
- Source meaning: MCP defines `CallToolResult.isError=true` as a tool-execution
  failure rather than a protocol failure.
- Mapper ownership: `MCPTool._run` receives the complete typed MCP result and
  unconditionally resolves `new MCPToolOutput(result)`.
- Positive host-side correspondence: BeeAI's generic `Tool.run` directly
  defines the subclass contract: a resolved `_run` emits `success` and returns
  output, whereas a rejection is normalized to `ToolError`, emitted as `error`,
  and rethrown. `MCPTool._run` is the class-specific interpretation point and
  unconditionally resolves even for `isError=true`, thereby selecting the base
  class's success branch. RequirementAgent then records `step.error` only from
  the thrown `ToolError` channel; it is consequence evidence rather than the
  source of the mapper obligation.
- Same-language positive examples: TypeScript `OpenMeteoTool._run` throws
  `ToolError` for a non-OK external response and for a domain-level not-found
  result; its first-party end-to-end test expects `ToolError` for the latter.
  Other built-in TypeScript tools use the same channel for failed external
  execution. MCP `isError=true` denotes that same high-level category---an
  external tool reports unsuccessful execution---rather than a successful empty
  result or a wrapper-internal exception. This establishes the host-side class
  correspondence without relying on the Python package.
- Sibling corroboration: BeeAI Python PR #1065 maps the same MCP `isError` class
  to `ToolError` and adds the missing negative test. This supports the project
  interpretation but does not substitute for the TypeScript evidence above.
- Alternative considered: the complete flag remains available as JSON data,
  so a later component could inspect `isError`. That is not the obligation's
  positive basis: the registered base-class contract has already classified a
  resolved `_run` as success before RequirementAgent, and `MCPTool._run` is the
  class-specific point that owns interpretation of this external-execution
  result. Unlike Agno, no positive rule overrides that class contract by
  assigning the same failure class to ordinary model-loop handling.
- Matched result: the complete failed object resolves with `step.error=null`;
  projecting it into the existing `ToolError` channel records failure; two
  tested success forms remain ordinary outputs.
- Minimum intervention: throw the existing host error type when the owned mapper
  receives `isError=true`. This is an implementation-derived obligation, not an
  MCP requirement to use exceptions.

## Interpretation limits

- These records establish obligations for the five studied clusters, not every error representation in the same framework.
- A consumer branch proves that a field matters; the source/target semantic correspondence and absence of a legal transfer establish why this source must reach that field.
- The interventions validate causal attribution and repairability. They are not claims that the submitted patch is the only acceptable upstream implementation.
- Maintainer responses and upstream patches are provenance, not the sole basis for a defect label.
