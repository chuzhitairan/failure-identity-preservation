# Historical labels: descriptive comparison, not independent reliability

> Superseded checkpoint: the v2 human return has now been incorporated into
> Draft 35. See artifact/contract-audit-20260916/CURRENT-ADJUDICATION.md
> (relative to the archive root). The older five-path type-contract core below
> is withdrawn. Historical labels and earlier planning are preserved, not
> current independent validation.

The retained records do not identify the producer of the second label set,
whether a human or model-assisted process generated it, or whether the process
was independent. The packet template omitted original labels and aggregate
counts, but this does not establish that the labeler had no access to them.
No missing identity or blinding information has been reconstructed by assumption.

The two stored sets agree on eligibility for 51/60 records (kappa 0.685) and
outcome for 51/60 (kappa 0.743). These statistics describe the recorded labels
only; they do not estimate human inter-rater reliability, method usability,
candidate-discovery reproducibility, or accuracy. They precede the consumer
execution-scope audit and cannot validate that audit or later design labels.

| Author / second set | Legal | N/A | Affected |
|---|---:|---:|---:|
| Legal | 29 | 3 | 0 |
| N/A | 2 | 16 | 2 |
| Affected | 2 | 0 | 6 |

These are historical, pre-transfer-clarification categories. Author Legal is
the 31 comparison records plus P7-01, subsequently excluded for explicit
transfer. Author N/A includes three endpoint/ownership exclusions, sixteen
consumer exclusions, and one documented-loss exclusion. Legal is not a claim
of closed-loop conformance. See `EXECUTION-SCOPE-AMENDMENT.md` for final scope.

At least one label differs on eleven records: two target, three mapper/branch,
three consumer, and three contract/transfer judgments. P9-01/02 involve the
callback-preserving versus direct-return reconstruction branch. P3-06/07 are
affected only in the second set, disputing consumer and documented-loss gates.
The six intersecting affected labels span all four main implementations and
three lineages. Acceptance of an obligation in all eight records does not imply
agreement on the branch or consumer gate. These intersections are sensitivity
descriptions, not independent confirmation.

Source records are retained under `review/current-census-independent-review/`;
the historical directory name does not establish independence. The final
transfer correction is in `data/current/transfer-stop-reclassification.csv`.

## Contract-evidence sensitivity (current manuscript)

| Evidence retained | Main paths | Implementations | Conservative lineages |
|---|---:|---:|---:|
| All main-audit classifications | 8 | 4 | 3 |
| Exclude ADK correspondence (BeeAI extension also excluded) | 6 | 3 | 2 |
| Also exclude Go budget-policy interpretation | 5 | 2 | 2 |

The strict core is P2-10 and P9-01--04: MAF Python and LlamaIndex. It supports
composition and host-policy routing; it does not independently establish the
complete-payload or budget-history findings, which remain executed Go/BeeAI
observations with explicitly conditional defect interpretations. None of these
tiers is a count of maintainer-confirmed defects.
