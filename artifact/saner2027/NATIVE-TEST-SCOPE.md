# Native-test scope for the eight affected paths

This ledger expands the manuscript's 4/2/2 statement. It is derived from the
frozen `native_test_scope_seed` field in
`data/current/boundaries-final.csv`; it does not infer coverage from later
study-authored probes.

| Path | Implementation | Frozen native-test scope | Manuscript group | What the inspected native tests establish |
|---|---|---|---|---|
| P2-10 | MAF Python AG-UI composition | `NONE` | no nearby native test | No retained first-party test drove the registered failed `Content.exception` through both serializers to the Bedrock request status. |
| P3-01 | MAF Go MCP auto-call | `NONE` | no nearby native test | Adjacent transport/policy tests did not drive the registered MCP `isError=true` result through the mapper into the consecutive-error decision. |
| P7-04 | Google ADK Interactions | `CARRIER_ONLY` | carrier-only coverage | Tests cover the typed result/response carrier relation, not the exact failed source through the registered request consumer. |
| P7-05 | Google ADK Interactions stream | `CARRIER_ONLY` | carrier-only coverage | Tests cover carrier conversion around the streamed result, not the exact failed source-to-request path. |
| P9-01 | LlamaIndex FunctionTool return-direct | `CONSUMER` | nearby-consumer test | First-party tests cover the nearby return-direct policy, but not a directly returned failed `ToolOutput` through the reconstructing wrapper. |
| P9-02 | LlamaIndex FunctionTool error policy | `CONSUMER` | nearby-consumer test | First-party tests cover `error_on_tool_error`, but not the registered directly returned failed object through the reconstructing wrapper. |
| P9-03 | LlamaIndex MCP return-direct | `CONSUMER` | nearby-consumer test | First-party tests cover the consumer or adjacent MCP conversion, but not the registered MCP failure through both reconstruction and finalization. |
| P9-04 | LlamaIndex MCP error policy | `CONSUMER` | nearby-consumer test | First-party tests cover the consumer or adjacent MCP conversion, but not the registered MCP failure through reconstruction and `error_on_tool_error`. |

The resulting groups are four nearby-consumer paths, two carrier-only paths,
and two paths with no nearby native test. “Nearby” does not mean that a test
crosses the exact registered negative source-to-consumer chain. The source CSV,
fixed code references, and study-authored native execution receipts remain
separate so that this observation is not circularly justified by our own tests.
