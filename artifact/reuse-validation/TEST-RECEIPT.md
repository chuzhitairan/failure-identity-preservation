# Reuse-validation test receipt

Date: 2026-09-12

## Native framework checks

- Semantic Kernel frozen Python MCP unit suite: 23 passed.
- Agno focused MCP failure/success tests: 2 passed.
- Reuse probe conditions: 18 completed with zero external API calls, including
  the historical Mastra mapper intervention.
- Shared reuse validator: PASS.

## Mastra version contrast

| Package | Failed MCP result | Empty failed result | Ordinary success | Explicit transfer |
|---|---|---|---|---|
| @mastra/mcp 1.12.0 | resolved with isError=true | resolved with isError=true | resolved | resolved |
| @mastra/mcp 1.17.3 | rejected with source text | rejected with generic failure text | resolved | resolved with isError=true |

Applying the recorded status-only patch to the actual 1.12.0 package changes
both failed-result variants to rejection while ordinary success remains
resolved. This establishes mapper-level causal attribution for the historical
public-entry contrast.

The probe uses MCPClient.listTools() followed by the returned tool's execute()
method and a loopback MCP server. The loaded package-entry hashes are in
RESULTS.json. The 1.12.0 package's peer range accepts the common
@mastra/core 1.64.0 dependency used by both cells.

## Integrity

The validator rechecked the pre-extension schema, original declarations, and
six-case relation validator against the commitments in project-freeze.json.
Frozen v1 schema or relation changes: 0. The post-freeze eligibility-rule
amendment is recorded separately and validated by the v2 decision schema; its
effect on the original census is captured by the row-level transfer-stop audit.
