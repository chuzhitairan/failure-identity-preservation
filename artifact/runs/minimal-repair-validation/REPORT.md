# Minimal mapper-repair validation

Status: **PASS**  
External model/provider API calls: **0**

## Purpose

This validation checks whether the observed consumer-state divergences are
removed by a minimal edit to the actual pinned mapper source, rather than only
by constructing a preserved target object in a counterfactual control. One
representative is used for each of the four implementation clusters. Ordinary
success is retained as a non-regression control.

The Python probe reads the installed module source from the locked environment,
requires every declared textual replacement to occur exactly once, compiles the
patched source as a sibling module, and executes the same first-party consumer
used in the current census. The receipt records original and patched source
hashes. The Go probe runs the same package-local test against the pinned current
revision and a detached worktree containing the checked-in three-line patch.
The three framework families with public Python entry points are also exercised
through those entries with local transports or scripted provider responses. The
Go probe additionally runs the exported `Agent.RunText` path through the public
MCP wrapper and tool-auto-call middleware.

## Results

| Implementation cluster | Representative | Minimal mapper edit | Failure after repair | Success after repair | Result |
|---|---|---|---|---|---|
| MAF Python AG-UI round-trip drop | P2-10 | write intermediate `ToolMessage.error` and reconstruct target `Content.exception` | public AG-UI request carries the error; round-trip target exception is present; Bedrock status is `error` | public AG-UI request has no error; target exception is absent; Bedrock status is `success` | PASS |
| MAF Go MCP in-band drop | P3-01 | convert `CallToolResult.IsError` into the native error channel | public `Agent.RunText` stops; budgets stop after 1, 2, and 4 failed calls at limits 0, 1, and default 3 | success reaches next provider turn | PASS |
| Google ADK Interactions flag drop | P7-04/P7-05 | encode failed step/delta as `FunctionResponse.response.error` | the second public `generate_content_via_interactions` request has `is_error=true` | `is_error=false` | PASS |
| LlamaIndex result rewrap | P9-01--P9-04 | retain typed `ToolOutput` and project MCP `CallToolResult.is_error` while rebuilding | both public error-policy flows raise; return-direct yields `AgentInput`, not `StopEvent` | ordinary results remain non-error; return-direct yields `StopEvent` | PASS |

The MAF Go sensitivity uses the documented default
`MaximumConsecutiveErrorsPerRequest=3`, plus explicit values 0 and 1. At the
current revision, the in-band MCP failure bypasses all three budgets and executes
all 2, 3, and 5 supplied failures before reaching the scripted final provider
turn. The policy comparison is `error_count > threshold`; with the mapper
repair, thresholds 0, 1, and 3 therefore stop after 1, 2, and 4 failed calls.
This shows that the consumer consequence is not limited to the zero-threshold
configuration.

The exported MAF Go entry-point control uses a scripted provider with the real
public agent, MCP wrapper, and tool-auto-call middleware. A failed MCP result
with an empty diagnostic continues before the mapper edit and stops after it;
an ordinary success whose text contains `error failed permission denied`
continues in both versions. The observed tool-call identifier is unchanged.

For MAF Python, P2-10 is the registered composition of the paired AG-UI
serializers followed by the fixed Bedrock mapper. Its matched comparison holds
the Bedrock consumer, result text, and call ID constant while changing only the
round-trip `Content.exception`: the released composition yields null and
Bedrock `success`, whereas the preserved target yields `permission denied` and
Bedrock `error`. Separately, `AGUIChatClient.get_response` is executed with an
`httpx.MockTransport`; the released outbound mapper sends no intermediate
AG-UI error while the in-memory outbound edit sends `permission denied`. For
Google ADK, a local
Interactions client drives two public `generate_content_via_interactions`
turns. The second request carries `is_error=false` before repair and true after
repair, with the same call identifier. These controls establish normal-entry
reachability without replacing the mapper or consumer under study.

The MAF Python source intervention was also separated into a 2x2 factorial.
The outbound edit alone changes the public AG-UI `ToolMessage.error` from null
to `permission denied`, but it cannot change the later Bedrock status because
the released inbound mapper does not reconstruct `Content.exception`. The
inbound edit alone receives no error to reconstruct. Only the combined edits
produce `wire_error=permission denied`, restore the exception, and change the
Bedrock request status from `success` to `error`; all four cells preserve
`call-1`. This assigns the public-wire effect to the outbound boundary and the
round-trip effect to the composition, rather than attributing both observations
to one undifferentiated patch.

For LlamaIndex, the repair probe compiles the actual pinned
`function_tool.py` source in memory. The patched class is also bound into the
public `McpToolSpec.to_tool_list_async` factory, after which
`FunctionCallingLLM.apredict_and_call` raises for an MCP failure and remains
non-raising for MCP success. This extends source-level repair validation from
P9-01/P9-02 to the MCP variants P9-03/P9-04; it is a causal research patch, not
a proposed production implementation.

Across the original four clusters, successful results containing diagnostic
words remain successful. Failed empty payloads remain failures in each
applicable representation. Diagnostic content is preserved by all repaired
paths, and call identity is preserved wherever the target abstraction owns a
call identifier.

## Evidence

- `raw/maf-python.json`
- `raw/google-adk.json`
- `raw/llamaindex.json`
- `raw/maf-go-current.log`
- `raw/maf-go-patched.log`
- `../../probes/minimal-repair-validation/python_repair_validation.py`
- `../../probes/minimal-repair-validation/maf_go_repair_validation_test.go`
- `../../repairs/maf-go-mcp-inband-error.patch`

## Interpretation

These are repair-validity checks, not proposed production patches. They hold
the source failure, payload meaning, and consumer configuration fixed while
changing only the missing projection at the owned reconstruction boundary.
Production fixes may require additional error typing, compatibility handling,
or maintainer-specific API choices.
