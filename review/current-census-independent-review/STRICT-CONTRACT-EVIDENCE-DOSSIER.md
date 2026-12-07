# Strict-cluster contract evidence dossier

Date: 2026-09-10

This dossier makes the contract conjunct independently inspectable. Each cluster is assessed through the same five questions: source meaning, mapper ownership, target meaning, dependent consumer, and a plausible ownership-transfer alternative. Consumer sensitivity and a successful repair are supporting causal evidence, not the source of the obligation.

## MAF Python AG-UI exception drop (`P2-10`)

1. **Source meaning.** `FunctionResultContent.exception` is the framework's machine-readable failed tool-result carrier (`python/packages/core/agent_framework/_tools.py`, pinned revision `2c49f50cf08ebb6c1687146336f039051f159333`).
2. **Mapper ownership.** The first-party AG-UI adapter accepts that framework result and constructs an AG-UI `ToolMessage` (`python/packages/ag-ui/agent_framework_ag_ui/_message_adapters.py:1016-1034`).
3. **Target meaning.** AG-UI `ToolMessage.error` is the target error carrier; the pinned AG-UI schema exposes it explicitly.
4. **Consumer.** The first-party Bedrock content mapper converts `ToolMessage.error` into `toolResult.status=error`; absence produces `status=success`.
5. **Alternative considered.** The host might consume `exception` before AG-UI conversion. It does not on this path: the owned mapper receives the failed result, emits the target object, and no documented transfer supersedes the target carrier. The matched consumer therefore distinguishes preserved failure from the observed mapping.

## MAF Go MCP in-band drop (`P3-01`)

1. **Source meaning.** MCP defines `CallToolResult.IsError=true` as a tool-execution error distinct from a successful tool result and from a protocol error.
2. **Mapper ownership.** The first-party MCP wrapper receives `CallToolResult` and reconstructs agent content (`tool/mcptool/mcp.go:79-102`, pinned revision `86079f91803314c1f3a6bbc249b6f3ed0c933854`).
3. **Target meaning.** `FunctionResultContent.Error` is the host's machine-readable failed invocation carrier; the wrapper leaves it nil.
4. **Consumer.** The first-party auto-call policy counts failed function-invocation iterations through this carrier and enforces `MaximumConsecutiveErrorsPerRequest`.
5. **Alternative considered.** MCP in-band error text might intentionally remain a provider-visible result. The framework has an explicit policy switch for an actual exception to failure handling (`TerminateOnUnknownCalls`), and its test exercises that transfer. No equivalent transfer is declared for ordinary MCP tool-execution failures. The paper does not claim MCP mandates Go's native `error` channel; that channel is only the minimal causal intervention.

## Google ADK Interactions flag drop (`P7-04`, `P7-05`)

1. **Source meaning.** `FunctionResultStep.is_error` and streamed `FunctionResultDelta.is_error` are typed failed-result flags.
2. **Mapper ownership.** The first-party Interactions converters consume those result objects and construct provider `FunctionResponse` objects (`src/google/adk/models/interactions_utils.py`, pinned revision `a119dd7751082dbbd9a65f71e359abdc2be659cc`).
3. **Target meaning.** `FunctionResponse.response.error` is the target error representation used by the same adapter.
4. **Consumer.** The first-party request/history conversion maps the target `error` member to an outgoing machine-readable `is_error` distinction.
5. **Alternative considered.** The forward path might intentionally encode error only as result text. The pinned inverse round-trip test maps `FunctionResponse.response.error` back to `FunctionResultStep.is_error=true`, while the affected forward converters consume the same typed source flag and construct the inverse object without another host-owned error channel. This same-adapter round-trip contract excludes a documented ownership transfer. Its evidentiary class is an **implementation-derived round-trip obligation**, not an explicit normative protocol requirement.

## LlamaIndex `ToolOutput` rewrap (`P9-01`--`P9-04`)

1. **Source meaning.** Both a returned library-native `ToolOutput.is_error=true` and MCP `isError=true` carry machine-readable failure.
2. **Mapper ownership.** `FunctionTool` and the MCP adapter own construction of the returned library-native `ToolOutput` at pinned revision `d2ac544a27c73d2a68e9c57efec4b2ac0ef99892`.
3. **Target meaning.** The target is the same `ToolOutput` type; `is_error` defaults to false when omitted.
4. **Consumer.** The base-agent return-direct finalizer and `FunctionCallingLLM.error_on_tool_error` policy both branch on target `is_error`.
5. **Alternative considered.** A callback may intentionally replace the result and transfer ownership. The frozen typed-return paths do not use that branch: a directly returned `ToolOutput` becomes `raw_output` and is reconstructed with the default flag. Public-entry matched executions confirm both consumers receive the reset carrier. The consensus-only sensitivity excludes disputed direct-return paths `P9-01/02` but retains MCP paths `P9-03/04`, so the cluster and its two consumer transitions remain.

## Conservative sensitivity

All eight frozen strict paths were judged to have sufficient contract evidence in the independent review. Requiring frozen strict, review strict, and review contract sufficiency leaves six paths across all four clusters and all three conservative lineages. The exact membership and derivation are in `current-census-review-adjudication-summary.json`.
