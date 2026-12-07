# Post-freeze eligibility rule amendment

Date: 2026-09-12

Draft 3.1 exposed an ambiguity between the conjunctive target/consumer gate and
the `LEGAL_TRANSFER` disposition. The original freeze and raw outputs remain
unchanged. This amendment changes the eligibility rule, not the native
observations. Its effect on the original 40-path audit is evaluated separately
in `data/current/transfer-stop-reclassification.csv`.

The clarified procedure is:

1. A path enters the preservation/loss relation only when the source, owned
   mapper, canonical machine-readable target failure channel, executable
   dependent consumer, and preservation obligation all exist.
2. An explicit, evidenced responsibility transfer before the target/consumer
   gate is a `TRANSFER_STOP`. It is a useful legal outcome, but it is not an
   eligible preservation path and receives no pass/fail relation result.
3. Absence of a target failure channel without an evidenced transfer is a
   `NO_TARGET_STOP`.
4. Promise rejection, typed exception, and equivalent control-bearing channels
   count as target carriers; carriers are not limited to object fields.

Consequences for the frozen reuse extension:

- Semantic Kernel: `NO_TARGET_STOP` (unchanged stop rationale).
- Agno: `TRANSFER_STOP` (previously reported as `LEGAL_TRANSFER`).
- Mastra default throw mode: eligible and conforming via Promise rejection.
- Mastra explicit return mode: a separate, configured `TRANSFER_STOP`; it is
  not pooled with the default-mode relation.

Reapplying the amended rule to all 40 original audit paths changes one case:
P7-01 delegates the exception-to-result decision to an optional callback and
therefore exits as a transfer-stop. The final main census is 39 paths: eight
affected and 31 conforming. The affected implementation clusters are unchanged.
