# Release History: Submission to SANER 2027 Camera-Ready

## SANER 2027 Camera-Ready Revision

Following acceptance to the SANER 2027 Research Track (Submission #90), the
camera-ready revision addresses reviewer feedback from R1, R2, and R3 (detailed in
`CAMERA-READY-CHANGELOG.md`):

- De-anonymized author metadata and replaced the anonymous hosting URL with the
  public repository URL.
- Rewrote the abstract, streamlined terminology, added Table I (glossary anchored
  to worked examples), added an explicit Contributions list, and anchored Section V
  maintenance guidelines directly to observed failure mechanisms (R1, R2).
- Added Figure 3 (`study-design.pdf`) and explicit definitions for executable
  consumers, first-party test coverage tiers, contract coding, and Table V
  precedence rules (R2).
- Added read-only native `errCount` instrumentation in MAF Go (`autocall.go`)
  across all 90 sequence-limit combinations x 3 variants (270 native traced runs,
  archived under `artifact/go-counter-trace/`), updated Table X, and replaced
  the model-derived Figure 4 with directly observed native counter traces (R3).
- Unified and regenerated all three vector figures via `scripts/make_paper_figures.py`
  and pruned unused bibliography entries and stale legacy `.tex`/figure drafts.

All frozen baseline execution receipts, contract-review packets, and raw
adjudication files remain unchanged byte-for-byte.

## Historical Submission Note (Accepted Manuscript Baseline)

This revision changes the title, abstract, contribution presentation and selected
explanatory paragraphs. It retains the same data, experiments, case judgments,
review provenance, controls and evidence scope as Draft 38. The abstract still
distinguishes one directly supported path, five conditional judgments, two
unresolved cases and one policy contrast.

Repeated capability limitations are consolidated in Threats to Validity; the
case-level assumptions remain in the method, obligation table and results.
The paper makes no new detection, discovery, effectiveness or production-safety
claim. The revised title is:

> When Failures Are Treated as Successes: A Contract-Guided Study of Agent Integrations

All baseline evidence files are retained byte-for-byte. Only the manuscript
source, compiled PDF, reviewer entry and archive manifest are replaced, and this
note is added. The earlier archive remains a separate immutable version.
