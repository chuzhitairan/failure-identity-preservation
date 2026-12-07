# When Failures Are Treated as Successes: A Contract-Guided Study of Agent Integrations

**SANER 2027 (Research Track) — Reproducible Artifact**

**Author:** Tairan Dan (School of Computer Science and Technology, Tongji University, Shanghai, China)

This repository contains the complete reproducible artifact for our SANER 2027 Research Track paper: frozen screening and boundary datasets, contract-review packets and verbatim returns, raw execution outputs, mapper patches, 270 directly instrumented native MAF Go consecutive-error counter traces, publication vector figures, and offline/native validation scripts. **No external LLM or provider API credentials are required to verify or reproduce the study.**

> **Paper Availability (IEEE Sharing Policy):** In accordance with [IEEE conference article-sharing policies](https://conferences.ieeeauthorcenter.ieee.org/get-published/post-your-paper/), the accepted IEEE manuscript PDF and full LaTeX text are intentionally not hosted in this public GitHub repository or its Releases. The official IEEE Xplore DOI (and any approved author-hosted accepted-manuscript link) will be added here upon proceedings publication.

---

## Key Entry Points

| Resource | Path |
| :--- | :--- |
| Artifact & reviewer start guide | [`artifact/saner2027/REVIEWER-START-HERE.md`](artifact/saner2027/REVIEWER-START-HERE.md) |
| Native rerun instructions | [`artifact/saner2027/RERUN-GUIDE.md`](artifact/saner2027/RERUN-GUIDE.md) |
| Camera-ready revision summary (R1–R3) | [`CAMERA-READY-CHANGELOG.md`](CAMERA-READY-CHANGELOG.md) |
| Current contract adjudication | [`artifact/contract-audit-20260916/CURRENT-ADJUDICATION.md`](artifact/contract-audit-20260916/CURRENT-ADJUDICATION.md) |
| MAF Go native counter traces (270 runs) | [`artifact/go-counter-trace/README.md`](artifact/go-counter-trace/README.md) |
| Publication vector figures & generator | [`paper/figures/`](paper/figures) · [`scripts/make_paper_figures.py`](scripts/make_paper_figures.py) |
| Full SHA-256 package manifest | [`SANER2027-MANIFEST.sha256`](SANER2027-MANIFEST.sha256) |
| Licensing & third-party notice | [`LICENSE`](LICENSE) |

---

## Repository Structure

```text
.
├── LICENSE                     # MIT license for author-created artifact code/docs + third-party snapshot notice
├── paper/                      # Contract evidence dossier, formal-results tables, and vector figures (operational-model, study-design, maf-go-error-budget-trace)
├── artifact/
│   ├── saner2027/              # Evidence index (CLAIM-EVIDENCE.csv), test-scope & provenance docs, validate-core.ps1
│   ├── contract-audit-20260916/# Current obligation dispositions (1 direct, 5 conditional, 2 unresolved, 1 policy contrast)
│   ├── go-counter-trace/       # Read-only autocall.go hook + 270 native counter traces across 3 Go variants (camera-ready addition)
│   ├── focused-followup/       # Connected controls (PydanticAI P4-09, MAF Go native error) + 90-cell Go target-projection matrix
│   ├── systematic-validation/  # Frozen 90-cell Go sequence-limit matrix and validation receipts
│   ├── target-construction-validation/ # Wrapper-convention-preserving MAF Go target projection checks
│   ├── extension/              # Pre-scoped MCP extension (smolagents, Strands, BeeAI TypeScript)
│   ├── reuse-validation/       # Mastra cross-version contrast and documented loss/transfer cases
│   ├── probes/ & portable-probes/ # Framework-native deterministic test probes
│   ├── repairs/ & patches/     # Minimal mapper intervention patches
│   ├── runs/                   # Saved raw receipts (including second clean-environment reruns)
│   └── environments/           # Pinned pyproject.toml & uv.lock files (no virtual environments)
├── data/                       # Frozen 60-candidate screening ledger, 39 retained paths, protocol case declarations
├── protocol/                   # JSON schemas and extension freeze definitions
├── research-extension/         # AG-UI schema/empty-value compatibility study + independent static review packets v1/v2
├── review/                     # Verbatim independent static contract review returns & historical census review
└── scripts/                    # Offline validators, native Go trace runner, and vector figure generator
```

---

## Quick Offline Verification (< 10 seconds, zero API keys)

Requires PowerShell (Windows) and Python 3.12 with `jsonschema==4.26.0` (plus `reportlab` if regenerating vector figures):

```powershell
# 1. Verify full SHA-256 manifest, claim links, execution scope, and Go trace integrity
.\artifact\saner2027\validate-core.ps1

# 2. Validate contract adjudication, focused follow-ups, Go native counter traces, AG-UI compatibility, and saved receipts
python scripts/validate_current_adjudication.py
python scripts/validate_focused_followup.py
python scripts/validate_go_counter_trace.py
python research-extension/agui-compatible-repair/validate.py
python research-extension/agui-compatible-repair/validate_input_domain.py
python scripts/audit_packaged_evidence.py
```

---

## Regenerating Figures and Native Reruns

```powershell
# Regenerate operational-model.pdf, study-design.pdf, and maf-go-error-budget-trace.pdf into paper/figures/
python scripts/make_paper_figures.py
```

For full native execution of all five implementations (MAF Python, MAF Go, Google ADK, LlamaIndex, BeeAI TypeScript) and the 270 native Go counter traces—including the one-time `go mod download` prerequisite before running the `GOPROXY=off` Go runner—see [`artifact/saner2027/RERUN-GUIDE.md`](artifact/saner2027/RERUN-GUIDE.md) and [`artifact/go-counter-trace/README.md`](artifact/go-counter-trace/README.md).

---

## License

Author-created scripts, probes, patches, datasets, figures, and documentation in this artifact are released under the **MIT License** (see [`LICENSE`](LICENSE)). Archived excerpts and pinned snapshots from third-party open-source projects remain subject to their respective upstream licenses.
