# Independent replication extension report

Date: 2026-09-10  
Baseline preserved: Draft 2.0 (`40` paths, `4` implementation clusters, `3`
conservative lineages)

## Decision

`EXTENSION PASS — WRITE AS A SEPARATE POST-BASELINE REPLICATION`

The three-project frozen extension produced one scoped ineligible boundary, one
healthy explicit projection, and one new strict implementation cluster. The new
cluster is in BeeAI Framework TypeScript, a project lineage absent from the
original census. It is exercised through the current recommended
`RequirementAgent`; a deprecated `ToolCallingAgent` path is retained only as a
second consumer observation.

The baseline denominator is unchanged. When the extension is discussed only as
replication evidence, the observed support becomes five implementation clusters
across four conservative lineages; no pooled path-level rate is reported.

## Frozen project outcomes

| Project | Registered canonical chain | Classification |
|---|---|---|
| Hugging Face smolagents | MCPClient -> externally maintained `mcpadapt` mapper -> smolagents Tool | `INELIGIBLE`: first-party ownership conjunct absent |
| Strands Agents Python | `CallToolResult.isError` -> `_handle_tool_result` -> `MCPToolResult.status` -> ToolExecutor | `LEGAL`: explicit failure projection |
| BeeAI Framework TypeScript | `CallToolResult.isError` -> `MCPTool._run` -> RequirementAgent `step.error` and counters | `STRICT_LAUNDERING` |

## BeeAI matched execution

With the real public `MCPTool` and `RequirementAgent` path:

- observed `isError=true`: `step.error=null`; the complete result is an ordinary
  JSON tool output;
- carrier-preserving intervention: `step.error=ToolError`;
- two success controls (`isError=false` and omitted): `step.error=null`;
- a temporary minimal edit to the real `MCPTool._run` reproduced the preserved
  branch without changing either tested success input.

The older `ToolCallingAgent` independently changes its machine-readable
`ToolMessage.output.type` from `text` to `error-text` under the same
intervention. This is supporting consumer breadth, not another defect.

## Independent historical support

After the frozen current experiment, a repository-history check found BeeAI PR
#1065 (`fecb127`, 2025-09-03), titled “propagate MCP errors.” It added
`result.isError -> ToolError` and a negative test to the Python implementation.
The TypeScript MCPTool had already existed since 2025-01-09 and remained
unchanged. Therefore the extension supplies a concrete cross-language
partial-fix episode, not merely a researcher-invented interpretation of the
target channel.

## Knowledge increment

The extension refines the paper's mechanism from “a field was dropped” to a more
general and reusable statement:

> A boundary can retain a failure discriminator as ordinary payload while still
> laundering its control identity when the target framework defines failure in
> a different channel.

It also identifies a protection gap: structural typing and schema validity do
not preserve control semantics when an in-band failure resolves normally but
the Agent runner recognizes only exception/status channels. Healthy siblings
use explicit discriminator projection.

## Limits

- Three purposefully selected projects are not an ecosystem sample.
- smolagents was not followed into the separately maintained `mcpadapt`
  dependency because doing so would violate the frozen first-party ownership
  scope.
- BeeAI's deprecated ToolCallingAgent is not used to establish practical
  relevance; the recommended RequirementAgent is the canonical consumer.
- The TypeScript edit is a minimal causal intervention, not a production-ready
  patch or proof of broad regression safety.
- No paid provider or real model was called.

## Paper action

Add a concise, explicitly post-baseline extension subsection and a protection
analysis table. Keep the original census counts intact; report the new BeeAI
cluster, the Strands healthy contrast, and the cross-language partial-fix as the
independent enhancement.
