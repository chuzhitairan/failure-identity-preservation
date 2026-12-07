# Control matrix: units, coverage, and unexecuted checks

The manuscript reports ten registered control types across six case declarations,
giving 60 case-level control checks. The historical protocol groups the ten
types into five families; these are not five additional checks:

| Confound family | Registered control types |
|---|---|
| Status encoding | `explicit-false-and-omitted`; `empty-failure` |
| Diagnostic ambiguity | `success-error-words`; `diagnostic-text-preserved` |
| Execution mode | `stream-and-nonstream`; `sync-and-async` |
| History and state | `failure-success-failure`; `thresholds-0-1-3` |
| Invocation fidelity | `call-id-preserved`; `public-entry` |

The six declarations are MAF Python, MAF Go, Google ADK, LlamaIndex, BeeAI
TypeScript, and Strands. One check is one registered control type applied to
one declaration, hence `10 x 6 = 60` checks. The finalized matrix contains:

- 32 executed checks;
- 25 not-applicable checks; and
- 3 registered but not-run checks.

The three not-run checks are BeeAI `sync-and-async`, Strands
`call-id-preserved`, and Strands `public-entry`. No manuscript claim silently
promotes these checks to executed controls. Row-level status and receipts are
preserved in `data/protocol/cases.jsonl`, the current reproduction registry, and
the case-specific result directories. `scripts/build_protocol_suite.py` also
generates the manuscript matrix rows from the same declarations; the paper does
not maintain a second hand-entered copy.

The explicit-false-versus-omitted row compares distinguishable source
representations, not ordinary success against failure. A native Boolean field
that defaults to false does not expose that absence distinction to its mapper;
its ordinary-success control is a different check. The registered row is
applicable to the raw MCP result forms used in BeeAI and Strands.
