# Legal contrasts and preservation-analysis stops

These four cases prevent a target-state difference or behavior-changing edit
from becoming a defect label by itself. The first three have positive evidence
for allowed loss or responsibility transfer. Semantic Kernel instead stops at
the target gate; this does not prove that its behavior is contract-allowed. Each
row records the registered boundary, the evidence that stops the strict
classification, and the evidence grade used in the manuscript. The current-path audit snapshot closed at
`2026-09-07T23:59:59Z`.

| Contrast | Disposition | Positive stopping evidence | Fixed source/test entry | Execution scope |
|---|---|---|---|---|
| MAF Go persistence (`P3-07`) | documented loss | The serializer documents a reduced durable representation and its tests assert the retained subset; the live failure-control carrier is not the persistence contract. | [serializer](https://github.com/microsoft/agent-framework-go/blob/86079f91803314c1f3a6bbc249b6f3ed0c933854/message/content.go#L401-L438), [test](https://github.com/microsoft/agent-framework-go/blob/86079f91803314c1f3a6bbc249b6f3ed0c933854/message/content_test.go#L253-L278) | Source/test evidence only; no consumer execution is claimed. |
| Agno MCP (reuse case `R2`) | explicit responsibility transfer | The adapter renders MCP `isError=true` as ordinary `ToolResult` text for the model loop; the first-party comment and regression test specify this handling, not a typed exception. | [mapper](https://github.com/agno-agi/agno/blob/00190384293c4626a32cdec783ba9c99b0eac152/libs/agno/agno/utils/mcp.py), [test](https://github.com/agno-agi/agno/blob/00190384293c4626a32cdec783ba9c99b0eac152/libs/agno/tests/unit/tools/test_mcp.py#L2173-L2195) | Result-wrapper construction was executed; the model loop was not. |
| MAF Go unknown tool | configured responsibility transfer | The public option deliberately controls whether an unknown tool aborts or returns a tool result, and the first-party test covers the configured continuation. | [configuration](https://github.com/microsoft/agent-framework-go/blob/86079f91803314c1f3a6bbc249b6f3ed0c933854/agent/harness/toolautocall/autocall.go#L76-L93), [test](https://github.com/microsoft/agent-framework-go/blob/86079f91803314c1f3a6bbc249b6f3ed0c933854/agent/harness/toolautocall/autocall_test.go#L1396-L1445) | Configured continuation and a counterfactual stop were executed. |
| Semantic Kernel MCP (reuse case `R1`) | no applicable target channel established | At the registered conversion, the target is a generic content list; the reviewed evidence did not establish an applicable local failure carrier. Adding a new exception exit can change behavior but does not establish a pre-existing preservation obligation. | [registered mapper](https://github.com/microsoft/semantic-kernel/blob/ca40aa7226531d28a721d0ca0e451d0aaf86dafc/python/semantic_kernel/connectors/mcp.py) | Content-object construction was executed; no downstream consumer result is claimed. |

The Semantic Kernel row stops earlier because no applicable target channel was
established for the registered conversion. Absence of some later receiver is
not used as evidence for any of the four dispositions.

`R1` and `R2` belong to the reuse study, not the main census. Main-census
`P7-01` is the Google ADK callback handoff; it is not the Agno MCP case.
