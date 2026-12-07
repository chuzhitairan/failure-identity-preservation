# Empty-value interpretation: source check for Draft 38

2026-09-17. This note interprets existing pinned sources and run-2 receipts; it
does not add execution, human review, or a new defect classification.

## What the sources establish

- MAF `2c49f50cf08ebb6c1687146336f039051f159333`,
  `python/packages/core/agent_framework/_types.py:887–943`: `from_function_result`
  accepts `exception: str | None = None`, documents an exception message for a
  failed call, and forwards the value without a nonempty-string check.
- AG-UI `54c155826620892610d6f9cc0d697d0c6f70ae7c`,
  `docs/concepts/messages.mdx:149–168`: the error member indicates tool-execution
  failure. `sdks/typescript/packages/core/src/types.ts:149–158` declares
  `error: z.string().optional()` with no minimum length. Empty strings are valid
  values; omission is allowed; null is not a valid value for this field.
- The pinned MAF Bedrock mapper, `_chat_client.py:562–592`, sets status using
  `"error" if content.exception else "success"`. It also appends the exception
  text only when that value is truthy.

The source constructor and schema admit the empty representation. The inspected
documentation does not separately specify whether an empty message should count
as an authoritative failure indicator for Bedrock. Representation validity and
that normative interpretation are different questions. The original direct
P2-10 judgment is supported by the nonempty, same-call fixture; it is not a claim
to have classified the entire string domain or a second consumer defect.

## Existing execution observations

`results/run-2/native.json` tests each exception value with an empty payload and
with a payload containing error-related words. For the candidate, both instances
of each displayed input produce:

| Source exception | Wire error | Rebuilt exception | Bedrock status |
|---|---|---|---|
| None | member omitted | None | success |
| empty string | empty string | empty string | success |
| permission denied | permission denied | permission denied | error |

The Unicode nonempty input also yields error. The corresponding entries in
`schema.json` are valid. This is the basis of Table VIII panel B, not a new run.
Panel A retains the original factorial receipt and applies to its nonempty
`permission denied` input. Its null observations are not a claim that serialized
null satisfies the AG-UI schema.

The two serializer edits are necessary and sufficient among the four tested
edit combinations for that nonempty fixture. The candidate guarantees only the
preservation checks actually executed, not correct final failure treatment for
every schema-valid input. No consumer patch was executed. Empty-message policy
would require further contract adjudication before labeling it as a defect.

## Recheck

Run `python validate_input_domain.py` from this directory to check panel B
against saved native/schema observations and verify the cited pinned source
hashes and branches. Run `python validate.py` for the full follow-up receipts.
The source copies are already in the anonymous review packet; their original
licenses and hashes remain unchanged.
