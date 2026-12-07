# Execution notes, retained failures

2026-09-17. `results/run-1` is the incomplete first attempt, retained unchanged.
It stopped at the assertion that an empty-string exception would produce a
Bedrock error. The native encoder instead uses `if content.exception`, so it
encodes success for both None and empty string (pinned _chat_client.py:579).

The runner was corrected to record this consumer behavior separately from
serializer preservation, not to change the fixture, consumer or repair until
the test passed. `candidate_bedrock_matches_error_presence` records the unmet
initial expectation. A valid wire error string being empty does not by itself
prove a new Bedrock defect; the consumer's intended empty-value policy needs
separate evidence. No new normative label or defect count follows from this.

The serializer candidate still preserves an empty error exactly. It must not be
described as universally restoring final failure status for every string.
All new successful evidence is in run-2. The prospective PLAN.md is unchanged.
