# BeeAI TypeScript obligation audit

Date: 2026-09-13

Frozen revision: `6a8b28f54073790f9a8135320a0e9ed1d4cef602`

## Decision

`AFFECTED (IMPLEMENTATION_DERIVED)` is retained. The positive obligation does
not depend on the Python sibling. It is inferred from a protocol-defined source
category and three first-party TypeScript facts. The Python repair is reported
only as corroboration.

## Positive evidence chain

1. **Source category.** MCP `CallToolResult.isError=true` denotes a tool-execution
   error, not a successful result and not a JSON-RPC protocol failure.
2. **Owned conversion.** `typescript/src/tools/mcp.ts:47-55` shows
   `MCPTool._run` receiving the complete result and always resolving
   `new MCPToolOutput(result)`.
3. **Base-class result contract.** `typescript/src/tools/base.ts:207-259` invokes
   the subclass `_run`; a normal resolution emits `success` and returns the
   output, whereas a rejection is normalized to `ToolError`, emitted as
   `error`, and rethrown. This is the direct class contract applied to
   `MCPTool._run`, not merely evidence that some downstream consumer happens to
   understand `ToolError`.
4. **Consumer.** `typescript/src/agents/requirement/utils/tool.ts:56-73` records
   `step.error` only when `tool.run()` throws `ToolError`.
5. **Same-language examples.** The fixed
   [HTTP non-OK branch](https://github.com/i-am-bee/beeai-framework/blob/6a8b28f54073790f9a8135320a0e9ed1d4cef602/typescript/src/tools/weather/openMeteo.ts#L207-L210)
   throws `ToolError` for an unsuccessful external execution. The
   [domain not-found branch](https://github.com/i-am-bee/beeai-framework/blob/6a8b28f54073790f9a8135320a0e9ed1d4cef602/typescript/src/tools/weather/openMeteo.ts#L247-L250)
   does the same after a successful response yields no matching location, and
   the [first-party test](https://github.com/i-am-bee/beeai-framework/blob/6a8b28f54073790f9a8135320a0e9ed1d4cef602/typescript/tests/e2e/tools/openMeteo.test.ts#L118-L124)
   requires rejection with `ToolError`. These are an external execution failure
   and a domain-level not-found result, not a wrapper exception or a rule that
   generic empty tool output must fail. Other built-in TypeScript tools follow
   the same convention.

Together, these facts positively connect the protocol's tool-execution-failure
category to BeeAI TypeScript's host error channel at the mapper that owns the
conversion. `MCPTool._run` unconditionally resolves the failed result and thus
selects the base runner's success branch; RequirementAgent demonstrates the
consequence but does not create the obligation. This remains
implementation-derived evidence, not an MCP requirement to use exceptions and
not a claim that every failed business value in every tool must throw.

The category match is deliberately narrow: MCP `isError=true` and the non-OK
OpenMeteo branch both mean that an external execution reported failure. The
not-found branch and its test additionally show that BeeAI uses `ToolError` for
a domain failure returned after transport success. We do not generalize from
empty output, arbitrary wrapper exceptions, or every business-level sentinel.

## Alternative interpretation considered

The complete MCP envelope could intentionally remain an ordinary value for the
model. We reject that interpretation for this registered path because the
first-party TypeScript tool abstraction assigns the same external-execution
failure category to `ToolError`, and the MCP adapter owns interpretation before
the generic runner assigns success. The absence of a later transfer is only a
consistency check, not the positive basis. If either positive premise changes,
or if a first-party rule explicitly overrides it, the rule requires
`Responsibility-unresolved` or `Transfer-stop` rather than `Affected`.

## Corroboration, not definition

BeeAI Python PR #1065 maps the same MCP failure class to `ToolError` and adds a
negative test. It supports cross-language consistency but is not used as the
TypeScript obligation's defining evidence.

## Executed consequence

The public-entry receipt shows `isError=true` surviving inside the output while
RequirementAgent records `step.error=null`. The real mapper edit routes the same
source class through `ToolError`, changing `step.error` while explicit-false and
omitted-status successes remain ordinary outputs. See:

- `raw/beeai-mcp-baseline.json`
- `raw/beeai-mcp-source-patched.json`
- `patches/beeai-typescript-mcp-error-projection.patch`
