# Evidence ledger

## R1 — Semantic Kernel

- Frozen revision: `ca40aa7226531d28a721d0ca0e451d0aaf86dafc`.
- Mapper: `python/semantic_kernel/connectors/mcp.py`, function
  `_mcp_call_tool_result_to_kernel_contents`.
- Native result: `raw/semantic-kernel.json`.
- Decision: the mapper reconstructs a list of content objects but the target
  representation has no canonical machine-readable failure carrier. The
  procedure therefore stops at the target gate (`STOP_NO_TARGET`) rather than
  applying a preservation/loss relation to a success-only abstraction.

## R2 — Agno

- Frozen revision: `00190384293c4626a32cdec783ba9c99b0eac152`.
- Mapper: `libs/agno/agno/utils/mcp.py`, the callable returned by
  `get_entrypoint_for_tool`.
- First-party regression test: `libs/agno/tests/unit/tools/test_mcp.py`, the
  failed-result case around lines 2173–2195 at the frozen revision.
- Native result: `raw/agno.json`.
- Decision: code and test explicitly route MCP execution failures as textual
  `ToolResult` values for the ordinary model loop. This is an explicit
  responsibility transfer (`TRANSFER_STOP`), so the candidate exits before the
  target/consumer relation. It is not an eligible conforming path and no
  preservation/loss relation is reported.

## R3 — Mastra

- Frozen current revision: `e872dd6619f3a5a46f1158b190b02f607b74d191`.
- Public entry: `MCPClient.listTools()` followed by the returned tool's
  `execute()` function, backed by a local MCP server.
- Native version results: `raw/mastra-1.12.0.json` and
  `raw/mastra-1.17.3.json`.
- Historical package: 1.12.0 resolves `isError=true` and ordinary success.
- Current package: 1.17.3 rejects the failed result by default; its explicit
  `onToolError='return'` setting preserves the old behavior as a documented
  responsibility transfer.
- Historical intervention: `raw/mastra-1.12.0-intervened.json` was produced by
  applying `mastra-1.12.0-status-intervention.patch` to the actual installed
  mapper. The status-only edit makes failed results reject while ordinary
  success remains resolved.
- Project selection was architecture-based. The 1.12.0 historical version was
  then chosen after inspecting issue
  <https://github.com/mastra-ai/mastra/issues/18481> and proposed repair
  <https://github.com/mastra-ai/mastra/pull/18482>. This is therefore an
  issue-guided historical reproduction inside a preselected project, not a
  blind historical discovery. The issue and PR independently describe the same
  `isError` omission and downstream success recording. The
  PR's first repair commit is
  `57f689cbeb3d20276572cd0b460be7f78fd750ce`; the PR remained open when last
  checked, so the study does not describe it as a merged repair.

## Shared-code audit

`RESULTS.json` re-hashes the pre-existing declaration schema, six-case
validator, and original declarations. All three equal their frozen values.
The native observations, roster, and original relation are unchanged. During
application, however, Agno exposed an ambiguity: the v1 reporting vocabulary
could describe explicit transfer as conforming even though the conjunctive
target/consumer gate had already stopped. `POST-FREEZE-RULE-AMENDMENT.md` records
the resulting eligibility-rule amendment. Explicit transfer is now a stop
with no preservation/loss relation; a field, typed exception, or rejected
promise can be the target control carrier. The original 40-path execution audit is
unaffected.
