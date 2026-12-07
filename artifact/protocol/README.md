# Unified failure-status protocol evidence

Run `python scripts/validate_failure_status_protocol.py` from the paper-stage root.

The validator checks the registered six-case matrix against the original source-repair receipts, the updated MAF Go stateful-control logs, and the separately frozen BeeAI/Strands extension outputs. It writes `VALIDATION-RECEIPT.json` with hashes of the decisive inputs.

The protocol and declaration schema live under `protocol/`; case declarations live under `data/protocol/`. The shared schema and decision relations are instantiated on the six registered cases. Construction of native source objects and observation of declared consumer fields remain framework-specific adapters; this package does not claim an unseen-transfer evaluation.

`scripts/build_protocol_suite.py` expands the six declarations into
`generated-test-matrix.jsonl`, records every control as PASS, NOT_APPLICABLE, or
NOT_TESTED, and produces `adapter-registry.json` plus `SUITE-METRICS.json`. The
current expansion contains 23 applicable core-condition executions and 60
case-control decisions (32 PASS, 25 NOT_APPLICABLE, 3 NOT_TESTED).

`mutation/strands-status-projection.json` is a bounded sensitivity check. It
replaces exactly one conditional failure-status projection in the frozen Strands
source with an unconditional success value in memory. The shared relation
detects the mutant while the ordinary-success control remains successful. The
test is not a natural defect, a mutation score, or evidence of automated boundary
discovery.
