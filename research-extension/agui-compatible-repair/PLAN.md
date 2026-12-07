# AG-UI contract-compatible regression study

2026-09-17. Author-run follow-up, not independent confirmation or a production
safety evaluation. The independently reviewed P2-10 obligation remains the
starting point; these runs do not add paths, defects or implementation clusters.

## Newly identified engineering issue

The earlier two-edit experimental patch unconditionally adds `error` to outbound
tool messages. When `Content.exception is None`, it therefore emits JSON null.
Pinned AG-UI TypeScript `ToolMessageSchema` allows an absent error or a string,
not null. This issue is in the research intervention, not in the original mapper.
The old experiments are not retrospectively described as protocol-valid repairs.

## Prospective checks

Use the same pinned MAF and AG-UI revisions as the review packets. Keep the
original mapper and the historical intervention as separate conditions. A new
candidate includes `error` only when exception is not None and reconstructs
exception from the standard inbound tool-message error member. Empty string is
a failed state, not an absent value. No patch to approval or legacy non-tool
messages; no arbitrary conversion from invalid JSON values.

- Eight source cells: exception in {None, empty, permission denied, Unicode}
  crossed with empty/text payload. Execute original, outbound-only,
  inbound-only, both and historical-both conditions. These are bounded
  compatibility cases, not statistical impact samples.
- Check actual JSON messages against the pinned full TypeScript ToolMessageSchema
  using its Zod dependency; do not equate Python acceptance with wire validity.
- Observe wire error, reconstructed exception, call ID, content and real Bedrock
  request status. Assert successful single-message output unchanged by candidate.
- Exercise one mixed four-result message for separate call IDs and per-result
  statuses; preserve inputs. Check already-converted dict passthrough.
- Run the pinned native message-adapter test file for original and candidate,
  recording both outcomes. If dependencies block it, report that explicitly.
- Record patch, source/tool hashes, versions and raw outputs. Do not submit an
  issue or PR, contact maintainers, or claim upstream acceptance.

The candidate's bounded success cannot demonstrate complete production safety.
Any manuscript addition must say that this validates the research intervention's
compatibility, not a new discovery or stronger independent contract evidence.
