# Clean reproduction 02 — mechanism/control replication

Date: 2026-09-08  
Status: **PASS**

This pass uses newly created Python virtual environments for Microsoft Agent
Framework, Google ADK, and LlamaIndex, plus a new empty Go build cache. It repeats
one representative of each of the four strict mechanism clusters, both
LlamaIndex consumer-transition variants, and matched legal controls. Dependency
archives may come from the shared offline cache, but installed environments and
Go compilation outputs are newly created and are not included in the artifact.

No model or provider API is invoked. Run
`scripts/validate_clean_reproduction_02.py` to execute the Go representative,
validate all semantic outcomes, and regenerate `summary.json`.
