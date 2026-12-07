# Independent reuse validation runbook

This extension was frozen before inspecting detailed mapper outcomes. It is
separate from the original 40-path audit and the first three-project extension.
The run makes no external model or provider call.

## Fixed inputs

- Project roster, revisions, scopes, decision rule, and stopping rule:
  `FREEZE.md` and `project-freeze.json`.
- Boundary declarations: `cases.jsonl`.
- Shared schema and relations: the three files whose hashes are recorded in
  `project-freeze.json` and checked by `scripts/validate_reuse_extension.py`.
- Native adapters: `adapters/python_reuse_probe.py` and
  `adapters/mastra_reuse_probe.mjs`.

## Environments

Use Python 3.12 for the two Python projects and Node.js 24 with pnpm 10 for
Mastra. Install the repositories at the revisions in `project-freeze.json`.
For the historical Mastra contrast, create two small projects containing the
following exact package sets:

| Environment | Packages |
|---|---|
| Historical | `@mastra/mcp@1.12.0`, `@mastra/core@1.64.0`, `@modelcontextprotocol/node@2.0.0`, `@modelcontextprotocol/server@2.0.0`, `zod@4.3.6` |
| Current | `@mastra/mcp@1.17.3`, `@mastra/core@1.64.0`, `@modelcontextprotocol/node@2.0.0`, `@modelcontextprotocol/server@2.0.0`, `zod@4.3.6` |

The exact loaded `@mastra/mcp` entry hashes are recorded in `RESULTS.json`.

## Commands

```powershell
<semantic-kernel-python> artifact/reuse-validation/adapters/python_reuse_probe.py semantic-kernel --output artifact/reuse-validation/raw/semantic-kernel.json
<agno-python> artifact/reuse-validation/adapters/python_reuse_probe.py agno --output artifact/reuse-validation/raw/agno.json
node artifact/reuse-validation/adapters/mastra_reuse_probe.mjs --package-json <historical-package.json> --output artifact/reuse-validation/raw/mastra-1.12.0.json
node artifact/reuse-validation/adapters/mastra_reuse_probe.mjs --package-json <current-package.json> --output artifact/reuse-validation/raw/mastra-1.17.3.json
# Apply artifact/reuse-validation/mastra-1.12.0-status-intervention.patch to a
# clean 1.12.0 package entry, then rerun the historical command to produce:
# artifact/reuse-validation/raw/mastra-1.12.0-intervened.json
.venv/Scripts/python.exe scripts/validate_reuse_extension.py
```

The Mastra probe starts only a loopback MCP server. `RESULTS.json` separates a
relation-test result from the final boundary disposition; `NOT_APPLICABLE` is
not reported as a failed relation.

## Expected result

- Semantic Kernel stops at the target-carrier gate (`STOP_NO_TARGET`).
- Agno documents model-loop ownership and exits as `TRANSFER_STOP`; no
  preservation/loss relation is applied.
- Mastra 1.17.3 default mode is eligible and preserving; its explicit `return`
  mode exits separately as `TRANSFER_STOP`.
- Mastra 1.12.0 resolves the same failed result exactly as ordinary success
  (`HISTORICAL_AFFECTED`), and the status-only mapper intervention reverses the
  failed result without changing ordinary success.

The project was selected before issue inspection, but the historical version
contrast is issue-guided. It is corroborating reproduction evidence, not a
blind historical discovery.
