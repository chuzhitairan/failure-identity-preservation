# SANER artifact cross-check

> Superseded checkpoint: the v2 human return has now been incorporated into
> Draft 35. See artifact/contract-audit-20260916/CURRENT-ADJUDICATION.md
> (relative to the archive root). The older five-path type-contract core below
> is withdrawn. Historical labels and earlier planning are preserved, not
> current independent validation.

Updated: 2026-09-16

This audit checks the anonymous supplement against the frozen SANER manuscript.
It adds no cases. The execution-scope audit withdraws the blanket closed-loop
interpretation of the 31 historical LEGAL labels; see `EXECUTION-SCOPE-AMENDMENT.md`.

## Claim-to-evidence mapping

- `CLAIM-EVIDENCE.csv` contains exactly `C1` through `C15`.
- Every nonempty first-level claim-index reference resolves inside the package.
  In addition, all 39 final-census paths resolve to 48 distinct clean-run
  receipts; their hashes match the reproduction registry. All 31 comparison
  coverage links match that registry, and six second-environment receipts match
  their recorded hashes. Historical idea-stage locators are retained as provenance,
  not promised as archive-local execution entries.
- `REVIEWER-START-HERE.md` provides the shortest human-readable route to the same
  evidence and distinguishes executed observations from source/test evidence.

## Execution evidence

The package contains native outputs for all five implementations for which the
manuscript reports source intervention evidence: MAF Python, MAF Go, Google ADK,
LlamaIndex, and the separately scoped BeeAI extension. Missing consumer or
control executions remain marked as not run rather than inferred from source.
The separate MAF Go target-construction experiment preserves the pinned wrapper
convention, restores the downstream policy behavior, and includes both complete
native-package results.

## Statistical and scope reconstruction

The Draft 34 follow-up is separate: `artifact/focused-followup/RESULTS.json`
checks the target-construction patch against all 90 existing Go cells and
reports two connected control scopes (three PydanticAI conditions and four
native-Go conditions, plus regression reruns). The original 216-run receipt
below remains unchanged. `LABEL-SENSITIVITY.md` gives the provenance limitation
and stricter five-path/two-implementation core; neither label agreement nor the
new controls establish independent method-reuse accuracy.

The packaged validator independently checks:

- 39 retained records = 31 historical comparisons + 8 affected paths;
- four original affected implementation clusters;
- 216 generated native condition executions;
- 39 MAF Go units whose final stop/continue outcome changes;
- the target-construction alternative's nil wrapper error, retained raw MCP
  failure, 1/2/4 stopping thresholds, reset sequence, and native-package passes;
- the affected-path native-test split of 4 nearby-consumer, 2 carrier-only, and
  2 without a nearby native test; and
- the separation of the original census, BeeAI extension, and Mastra historical
  contrast.

## Reproduction entry

From the extracted archive root, run:

```powershell
.\artifact\saner2027\validate-core.ps1
```

The command first verifies every packaged SHA-256 entry, then checks the
claim-evidence links and reported quantities above. It requires no model or
provider API key.

`scripts/audit_packaged_evidence.py` also regenerates the bounded matrix and
recomputes the systematic, reuse, and six-case protocol validation receipts
from saved outputs. Their complete JSON content matches the packaged versions.
This is reanalysis of recorded executions, not independent native reproduction.

## Packaging correction

The previous packaging list included the reproduction registry and conforming
coverage summary but omitted their clean-run receipt directories, original
mapper-intervention probes, and several runbook scripts. Its validator checked
only first-level claim references and therefore did not detect those omissions.
The revised builder includes these files, environment declarations/locks, and
the generated LaTeX fragments. It runs the strengthened validator before
creating the archive. Original experiment records and historical label counts are
unchanged, but the former 31/31 consumer-execution claim is withdrawn. `RERUN-GUIDE.md` separates portable checks, native reruns, and historical
laboratory-specific drivers; no single-command reproduction of the whole study
is claimed.
