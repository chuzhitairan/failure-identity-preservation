# SANER 2027 Camera-Ready Revision Summary

This log maps every reviewer comment on Submission #90 (*When Failures Are Treated as Successes: A Contract-Guided Study of Agent Integrations*) to the concrete revisions made in the camera-ready manuscript and reproducible artifact.

---

## Reviewer 1 (Weak Accept)

1. **Dense writing, self-coined jargon, impenetrable abstract, excessive hedging.**
   - Rewrote the **Abstract** in direct, plain prose stating the problem, three-condition method, concrete Python and Go findings, contract breakdown, and takeaways without undefined terms.
   - Eliminated opaque self-coined phrases (*conservative lineage*, *closed-loop conforming path*, *residual correspondence assumption*, *consumer-interpretation boundary*) in favor of plain phrasing, and added **Table I** defining all essential terms upfront.
   - Removed repetitive `"X, not Y"` hedging across Sections I–VII while keeping all scope boundaries explicit in Study Design and Threats to Validity.
2. **Perceived small empirical payoff and generic-sounding maintenance implications.**
   - Front-loaded the concrete technical mechanisms (MAF Python dual-serializer masking + empty-string truthiness gap; MAF Go convention-preserving projection + 270 native counter traces showing 39/39 hidden state divergence).
   - Rewrote **Section V (Implications for Maintenance)** into four numbered guidelines tightly anchored to the specific non-obvious blind spots uncovered in Section IV (composed conversion masking & three-state value testing, interface-contract preservation alongside control checks, step-level policy trace assertions catching both nonzero final counters and reset peaks, and contract-derived oracles with permitted-loss negative controls).

---

## Reviewer 2 (Weak Reject)

1. **Missing explicit, measurable contributions in Introduction.**
   - Added a numbered **Contributions** list at the end of Section I with four specific, measurable items (diagnostic model, 60→39→9+31 cross-framework audit & 1/5/2/1 adjudication, Python 2×2/empty-string + Go 90-cell/270-trace mechanistic studies, and mechanism-anchored maintenance guidelines + artifact).
2. **Hard to understand overall study design and relationships among subsets.**
   - Created and integrated **Figure 3** ([`paper/figures/study-design.pdf`](paper/figures/study-design.pdf)), visually separating the frozen main audit (`60 → 39 = 8 routing paths + 31 comparison records`) from the three non-pooled studies (pre-scoped MCP extension contributing BeeAI TS, focused follow-ups & 270 Go traces reusing 2 comparison scopes, and historical/policy contrasts).
3. **Qualitative analysis, coding procedure, and Table V assignment rules underspecified.**
   - Added **Section III-B** explicitly detailing: (a) how fixed contract artifacts (API docs, schemas, tests, issues/PRs) were collected and adjudicated via the four-step procedure, (b) the frozen mutually exclusive precedence order used to classify the 31 comparison records in **Table V**, and (c) the exact scope and limitations of the single independent static contract reviewer (clearly noting no inter-rater kappa is claimed for Table V or contract adjudication).
4. **Selection/exclusion criteria ("executable consumer" and "nearby" tests) underspecified.**
   - Explicitly defined **executable consumer** in Section III-A (first-party framework or open-protocol branch reading the host error channel locally without private remote services or credentials, explaining all 16 exclusions).
   - Explicitly defined the repository test-search scope and all four disjoint first-party test coverage tiers (**nearby consumer**, **target/carrier-only**, **alternate path**, **none**) in Section III-B.
   - Kept prior knowledge per cluster transparently disclosed in **Table II**.
5. **Hard to read; suggested glossary and running example.**
   - Threaded **MAF Python** explicitly as the **running example** starting in Section I and anchored every core term to it in **Table I (Core Terminology and Running-Example Mapping)**.
6. **Generalizability / scope limits.**
   - Framed the paper transparently throughout as a mechanism-oriented case study rather than a prevalence survey (and retained explicit non-prevalence limits in Section III, Figure 3, and Section VII).

---

## Reviewer 3 (Weak Accept)

1. **Directly instrument MAF Go's native consecutive-error counter for representative identical-decision sequences (including `F-S-F-F` at limit 3).**
   - Implemented a strictly read-only package-internal trace hook (`artifact/go-counter-trace/autocall-counter-trace.patch`, default `nil`, verified not to alter any native `./tool/mcptool` or `./agent/harness/toolautocall` package test or any 90-cell stopping decision).
   - Executed **270 native traced runs** across all 90 frozen sequence–limit combinations × 3 variants (`original`, `wrapper_edit`, `target_edit`) at pinned revision `86079f91803314c1f3a6bbc249b6f3ed0c933854` using Go 1.26.5 (`scripts/run_go_counter_trace.py`, validated by `scripts/validate_go_counter_trace.py`).
   - Directly confirmed `F-S-F-F` at limit 3 natively traces `[1, 0, 1, 2]` under both edits vs. `[0, 0, 0, 0]` under the original mapper while all three continue.
   - Extended **Table X** and created **Figure 4** ([`paper/figures/maf-go-error-budget-trace.pdf`](paper/figures/maf-go-error-budget-trace.pdf)) directly from native traces, revealing two new observations: (1) all **39/39** identical-decision failure runs diverge natively mid-trace (**21** end with `errCount > 0`; **18** peak above 0 before a trailing `S` resets `errCount` to 0, e.g., `F-F-S` at limit 3), and (2) on stopping calls (`F-S-F-F` at limit 1), the wrapper edit halts via `short_circuit_exception` (`[1,0,1,1]`) whereas target projection halts via `threshold_exceeded` (`[1,0,1,2]`).

---

## Camera-Ready Housekeeping & Deep Quality Polish

- Restored author identity (`Tairan Dan`, School of Computer Science and Technology, Tongji University, Shanghai, China, `chuzhitairan@tongji.edu.cn`) and IEEE `Index Terms`.
- Replaced the anonymous `4open.science` link in **Data Availability** with the permanent public repository URL (`https://github.com/chuzhitairan/failure-identity-preservation`).
- Redesigned **Figure 1** (`operational-model.pdf`) inside `scripts/make_paper_figures.py` to eliminate green/blue arrow crossings and unify visual styling across all three vector figures (`operational-model.pdf`, `study-design.pdf`, `maf-go-error-budget-trace.pdf`).
- Clarified **Table I** header (`Worked example`), **Figure 2** display-shorthand note, **Table VII** footnote (replacing a stale leftover reference to "ten original comparison rows"), **Section III-A** repository-to-project breakdown (`12 repositories across 10 project records; LangChain accounts for three`), and ordered **Tables IV–X** and **Figure 4** in strict reading sequence.
- Verified all academic citations, removed 6 unused BibTeX entries for exact 33-to-33 closure, and added `scripts/validate_bibliography.py`.
- Pruned obsolete `sampling-flow.pdf` and 26 unused legacy `.tex` fragments (including abandoned `rq4-*.tex` files) from `paper/latex/`, and updated `REVIEWER-START-HERE.md` / `EDITORIAL-NOTE.md` for the camera-ready release.
- Tightened final manuscript alignment against raw evidence and publication guidelines: distinguished wrapper return (`nil` vs.\ non-`nil` Go error; short-circuit `errCount=0` at limit 0) vs.\ target-construction projection (`FRC.Error` nil vs.\ set; increment `0 -> 1`, $c>L$) in **Table IX** and the **Section IV-C** recurrence; clarified **Section V item 3** counting units (`39 of 78 failure-containing sequence--limit combinations`, `18 combinations`); pinned tag `saner2027-camera-ready` in **Data Availability**; reconciled Section III-B/IV-B test-coverage tier definitions with `NATIVE-TEST-SCOPE.md` (`P3-01 = NONE` vs.\ `P3-03`); restored self-report phrasing and unlogged supplement timestamps for the independent static reviewer; explicitly noted no measured advantage over ordinary code review in **Threats to Validity**; tightened phrasing (`five implementations`, LlamaIndex `terminates via StopEvent`, `empty-string consumer behavior`); enlarged minimum font sizes across **Figures 1, 3, and 4** for print legibility (`>= 7.1 pt` printed in Figs. 3–4); and added an IEEE-compliant **Acknowledgments** generative-AI disclosure.
- Separated the public GitHub reproducible artifact from the accepted IEEE manuscript PDF/LaTeX in accordance with IEEE conference article-sharing policies, added top-level `LICENSE` (MIT + third-party snapshot notice), added `--go-mod-cache` and explicit first-time `go mod download` instructions for `GOPROXY=off` Go native reruns, and enabled GitHub Immutable Releases for `saner2027-camera-ready`.
- Verified IEEE two-column formatting: **10 pages main text + 1 page references (11 pages total)**, zero overfull hboxes, zero badness-10000 underfull hboxes, zero missing glyphs.
