# Why ordinary protections did or did not preserve failure identity

## Result

The extension isolates three distinct protection patterns rather than merely
adding paths.

| Project | Protection observed | Outcome | What the case teaches |
|---|---|---|---|
| Strands | Explicitly reads MCP `isError`, projects it to `ToolResult.status`, and retains the source flag | `LEGAL` | A small explicit discriminator projection protects both provider messages and framework metrics. |
| BeeAI TypeScript | Type-checks the complete MCP result but wraps it as `JSONToolOutput<any>`; tool success is defined by promise resolution | `STRICT_LAUNDERING` | Structural typing preserves the nested data but not its control meaning. An in-band protocol failure resolves normally, so exception-based Agent policies never see it unless the boundary projects it. |
| smolagents | Delegates result semantics to the separately maintained `mcpadapt` adapter | `INELIGIBLE` for this first-party scope | Repository-local inspection cannot assign the semantic obligation to smolagents; dependency ownership must be modeled explicitly rather than treated as a missing field. |

## Why types and schemas did not stop the BeeAI path

The MCP SDK returns a valid, typed `CallToolResult`; `isError=true` is not a
type error. `MCPToolOutput extends JSONToolOutput<any>` accepts the complete
object, so TypeScript correctly verifies structure while erasing the distinction
between an ordinary tool value and a failed tool execution at the framework
boundary. The failure flag remains visible inside serialized JSON, but the
canonical RequirementAgent state records `step.error=null` and does not charge
its error counters. Thus the problem is not byte loss; it is a failure to
project a source discriminator into the target-owned control channel.

## Direct first-party basis for the TypeScript error channel

At the evaluated commit, BeeAI's own `Tool.run` defines the success/failure
boundary around `_run`: a resolved `_run` emits `success` and returns a
`ToolOutput`, whereas a thrown failure is normalized to `ToolError`, emits the
tool `error` event, and is rethrown. RequirementAgent assigns `step.error` only
when `tool.run()` throws that `ToolError`. The MCP-specific `_run` owns the valid
`CallToolResult` but unconditionally resolves `new MCPToolOutput(result)`, even
for `isError=true`. Consequently, the protocol failure cannot reach the exact
first-party channel that the generic tool runner and RequirementAgent define as
failure. This is direct implementation-contract evidence for TypeScript. The
merged Python sibling repair is corroborating project evidence, not a substitute
for that TypeScript contract.

The category assignment is also visible within the same TypeScript runtime.
`OpenMeteoTool._run` throws `ToolError` for a non-OK remote execution and for a
domain-level not-found result, and its first-party end-to-end test expects the
not-found call to reject with `ToolError`. Other built-in tools use the same
channel for failed external execution. This does not make exceptions a universal
repair rule; it is positive evidence that BeeAI's TypeScript tool abstraction
classifies execution failure through `ToolError` rather than ordinary resolved
`ToolOutput`.

## Why native tests did not stop it

The frozen TypeScript `mcp.test.ts` registers only successful handlers and
asserts that a tool can be listed and called. It has no `isError=true` server
result and no assertion over `ToolError`, `step.error`, or `ToolMessage` error
type. By contrast, BeeAI's merged Python repair PR #1065 added exactly such a
negative test while adding `isError -> ToolError` projection. This is direct
evidence for a cross-language partial-fix gap: a semantically equivalent sibling
implementation and its negative test were repaired, but the already-existing
TypeScript path was outside the change.

## Healthy design alternatives

Two tested alternatives preserve the same ownership obligation:

1. **Status projection (Strands):** map the protocol discriminator directly to
   a typed target status that all consumers already read.
2. **Exception projection (BeeAI Python and the TypeScript intervention):**
   convert the in-band protocol failure into the framework's `ToolError`
   channel before the generic tool runner declares success.

The paper should not claim that native exceptions are universally preferable.
The invariant is that the boundary must project the source failure into the
target channel its first-party consumers treat as failure, or explicitly
transfer responsibility elsewhere.
