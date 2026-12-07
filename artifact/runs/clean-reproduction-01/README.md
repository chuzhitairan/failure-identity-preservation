# Clean reproduction 01 — main census plus supplemental carrier observation

Date: 2026-09-08  
Status: **PASS**

This pass re-executed all 40 main current-census paths plus supplemental P3-06 using isolated,
version-pinned framework environments and clean Go processes. It covers all four
strict mechanism clusters, three conservative positive lineages, and all four
consumer-transition classes:

- MAF Python AG-UI → Bedrock provider-wire status;
- MAF Go MCP → consecutive-error policy route;
- Google ADK Interactions non-stream/stream → provider-wire `is_error`;
- LlamaIndex returned ToolOutput/MCP → return-direct finalization and
  `error_on_tool_error` policy.

The strict mechanism representatives compare the currently laundered
representation, a matched preserved failure, and ordinary success. The remaining
main-denominator paths reproduce legal preservation; P3-06 reproduces the
supplemental carrier-only result.
No model or provider API was called.

Locations:

- `raw/`: eight strict-path receipts plus the LlamaIndex success control;
- `reuse-cells/`: rerun framework cells supporting 15 frozen paths;
- `paths/`: 21 path-specific receipts, including three Go test receipts;
- `summary.json`: strict-mechanism validation;
- `../../current-reproduction-registry.csv`: the 40-path main evidence-to-rerun map;
- `../../supplemental-carrier-observation-registry.csv`: the P3-06 supplemental map.

Two failed setup attempts are excluded from the evidence count:

- the legacy batch resolved its cache relative to the old working directory and
  therefore found no offline packages;
- P2-11 initially failed before the probe because a dependency printed a Unicode
  check mark to a GBK console. Setting `PYTHONUTF8=1` allowed the unchanged probe
  to run and pass.

This completes clean pass 01. The later second clean-environment replication of
all mechanism representatives and representation-level legal controls also passed.
