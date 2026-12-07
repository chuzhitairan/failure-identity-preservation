# P2-10 registered-composition audit

Status: **PASS — wording clarification, not a post-hoc path expansion**  
Audit date: 2026-09-13

## Question

Did Draft 3.6 create a new two-serializer analysis unit, or did it clarify the
layers of the P2-10 route that had already been registered and executed?

## Finding

The formal paper-stage record already contained the composition before the
longitudinal analysis was released:

1. `protocol/ANCHOR-REFINEMENT-LOG.md` records, on 2026-09-07, that P2-10's
   formal route adds the inbound AG-UI reconstruction and Bedrock
   `toolResult.status` consumer to the outbound serializer.
2. `protocol/manual-anchor-additions.csv` marks both the inbound serializer and
   Bedrock mapper as `PRIMARY_FROZEN` anchors for P2-10.
3. The Stage-B denominator freeze binds an anchor map whose P2-10 mapper refs
   include both AG-UI serializer directions and whose consumer ref is the
   Bedrock mapper.
4. The earliest committed paper-stage repair receipt, commit
   `cfd967bd054cbbe6fc38d162d8e519a1031b9f4e`, already modifies both serializers
   and reports `wire_error`, `restored_exception`, and `consumer_status`.

The old boundary row nevertheless named `ToolMessage.error` as the target while
also naming Bedrock as the consumer. That wording collapsed the intermediate
wire carrier and the consumer input. Draft 3.6 corrects the row to:

```text
FunctionResultContent.exception
  -> outbound AG-UI serializer
  -> ToolMessage.error                  [intermediate]
  -> inbound AG-UI serializer
  -> round-trip FunctionResultContent.exception [target]
  -> Bedrock request mapper             [consumer]
```

This correction changes no path membership, disposition, mechanism cluster,
lineage, execution count, or historical coding unit. The amendment is recorded
in `../protocol/p2-composition-clarification-amendment.json` and extends the
existing boundary-hash chain.

## Evidence map

| Evidence | Location | What it establishes |
|---|---|---|
| Formal refinement | `../protocol/ANCHOR-REFINEMENT-LOG.md` | Inbound serializer and Bedrock consumer were part of the formal route before Stage-B coding. |
| Frozen anchors | `../protocol/manual-anchor-additions.csv` | Both program points are assigned to P2-10 as `PRIMARY_FROZEN`. |
| Freeze receipt | `../protocol/rq4-denominator-freeze.json` | The corresponding anchor map was hash-bound at the Stage-B freeze. |
| Earliest paper-stage receipt | Git commit `cfd967bd054cbbe6fc38d162d8e519a1031b9f4e` | Both mapper edits and all three observed layers predate Draft 3.6. |
| Current matched execution | `runs/minimal-repair-validation/raw/maf-python.json` | The fixed Bedrock consumer receives evaluated, preserved, and successful conditions. |
| Clarification amendment | `../protocol/p2-composition-clarification-amendment.json` | The wording-only change is hash chained and declares zero analytical changes. |

## Current file hashes

- `ANCHOR-REFINEMENT-LOG.md`: `BC6114446FB6EFCA10FA4B5870468FCDAA3AC10DA3951AAD706ED76737490AE5`
- `manual-anchor-additions.csv`: `25E258D12E3B8F56B60013A048507EA3F5580E802362CBDF1D22FB7075983780`
- `rq4-denominator-freeze.json`: `08AFBFF89A9E3D5F0C9E5F85E501E316B65756D701649A48CC480B2A0EB8C656`
- `maf-python.json`: `F03E304C591A9F1D923ABD5447C68BF4FFC4256F03BF23143059825277A757CD`
- `p2-composition-clarification-amendment.json`: `B437A0FD92E6D93FF8DA3CF26A4F0CE0EF3465FBCB705CAB9432993132E3DABE`

