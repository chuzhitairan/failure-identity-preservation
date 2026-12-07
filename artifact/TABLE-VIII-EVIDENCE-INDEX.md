# Table VIII evidence index

This index maps every row of the manuscript's per-case evidence ladder to the
saved material that justifies its `E` (executed) or `S` (source, test, or
contract) grade. Construction execution and consumer execution are distinct.

| Case | Construction/data | Target and consumer | Responsibility | Exact scope |
|---|---|---|---|---|
| MAF Python | `runs/minimal-repair-validation/raw/maf-python.json` | same receipt and `protocol/MAPPER-INTERVENTION-AUDIT.json` | `../paper/CONTRACT-EVIDENCE-DOSSIER.md`, C1 | Round trip and Bedrock request executed |
| MAF Go MCP | `runs/minimal-repair-validation/raw/maf-go-current.log` | `runs/minimal-repair-validation/raw/maf-go-patched.log` | dossier C2 | Wrapper and error-budget policy executed |
| Google ADK | `runs/minimal-repair-validation/raw/google-adk.json` | same receipt | dossier C3 | Request construction and `is_error` encoding executed |
| LlamaIndex | `runs/minimal-repair-validation/raw/llamaindex.json` | same receipt | dossier C4 | Reconstruction, finalizer, and error policy executed |
| BeeAI TypeScript | `extension/raw/beeai-mcp-baseline.json` | `extension/raw/beeai-mcp-source-patched.json` | `extension/BEEAI-TYPESCRIPT-OBLIGATION-AUDIT.md` and dossier C5 | Public agent flow executed |
| Strands | `extension/raw/strands-mcp-boundary.json` | same receipt | `protocol/mutation/strands-status-projection.json` | Result handler and success predicate executed; full executor not run |
| Semantic Kernel | `reuse-validation/raw/semantic-kernel.json` | no consumer execution | `../paper/generated/rule-reuse/RESULTS.md` | Content-object construction executed |
| Agno | `reuse-validation/raw/agno.json` | model-loop route from fixed source/test | `../paper/generated/rule-reuse/RESULTS.md` | Result-wrapper construction executed; model loop not run |
| MAF persistence | fixed source/test recorded in `../review/current-census-independent-review/current-census-review-adjudicated.csv` | live policy not used | `../data/current/selection-ledger-final.csv`, P3-07 | Source/test evidence only; no execution grade claimed |
| MAF unknown call | `runs/human-independent-review/hmr-058-maf-go.json` | same receipt | same receipt and `patches/hmr-058-maf-go-unknown-tool-counterfactual.patch` | Configured continuation and counterfactual stop executed |

The obligation basis, covered failure category, applicability argument, and
author inference for affected clusters are separated in
`../paper/CONTRACT-EVIDENCE-DOSSIER.md`.
