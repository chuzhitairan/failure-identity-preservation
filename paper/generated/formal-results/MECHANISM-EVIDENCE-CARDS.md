# Strict mechanism evidence cards

Generated from `data/current/boundaries.csv` and the clean-reproduction registry joined into `consumer-outcomes.jsonl`. Path variants remain grouped under their shared mechanism.

## ADK_INTERACTIONS_IS_ERROR_DROP

- Conservative lineage: `Google`
- Paths: `P7-04, P7-05`
- Source carrier(s): FunctionResultDelta.is_error; FunctionResultStep.is_error
- Mapper(s): Interactions response mapper; Interactions stream mapper
- Target carrier(s): FunctionResponse response.error
- First-party consumer(s): ADK model-history consumer; ADK streaming history consumer
- Transition class(es): `provider_wire_failure_status`
- Clean pass 01: `2/2`
- Represented in clean pass 02: `YES`
- Clean receipt(s):

  - `P7-04` — `D40061DA504F482E24E565D7AE8C44932F2A136650E5C43DDB540B72599BBC41` — `artifact/runs/clean-reproduction-01/raw/P7-04-CONSUMER.json`
  - `P7-05` — `93105DA42F77D2258DACBEACF0630E689574D78C9C42568457F82891E0386150` — `artifact/runs/clean-reproduction-01/raw/P7-05-CONSUMER.json`

## LLAMAINDEX_TOOLOUTPUT_REWRAP

- Conservative lineage: `LlamaIndex`
- Paths: `P9-01, P9-02, P9-03, P9-04`
- Source carrier(s): CallToolResult.isError; returned ToolOutput.is_error
- Mapper(s): FunctionTool output wrapper; MCPToolSpec FunctionTool adapter
- Target carrier(s): ToolOutput.is_error
- First-party consumer(s): FunctionCallingLLM error_on_tool_error; base-agent return-direct guard
- Transition class(es): `error_on_tool_error_policy, return_direct_finalization`
- Clean pass 01: `4/4`
- Represented in clean pass 02: `YES`
- Clean receipt(s):

  - `P9-01` — `07F166A7B05BE62A79075ED80E322105326FF25A55FBB3378E05324B49A52B95` — `artifact/runs/clean-reproduction-01/raw/P9-01-CONSUMER.json`
  - `P9-02` — `7EBD1732871EF5A31F64B5EF5111439D06C80EDA11CF453111553AC1F35C43C6` — `artifact/runs/clean-reproduction-01/raw/P9-02-CONSUMER.json`
  - `P9-03` — `CE912032AFD197935C5FD2E14C9EA2B5E94008A7909664383727180F0B5E8699` — `artifact/runs/clean-reproduction-01/raw/P9-03-CONSUMER.json`
  - `P9-04` — `C477DDD376FEED490089FF419C8AF6A1133711CB970D42B03A304B4F166FF88C` — `artifact/runs/clean-reproduction-01/raw/P9-04-CONSUMER.json`

## MAF_AGUI_EXCEPTION_DROP

- Conservative lineage: `Microsoft`
- Paths: `P2-10`
- Source carrier(s): FunctionResultContent.exception before AG-UI round trip
- Mapper(s): paired AG-UI outbound/inbound adapter route
- Target carrier(s): round-trip FunctionResultContent.exception
- First-party consumer(s): Bedrock request mapper
- Transition class(es): `provider_wire_failure_status`
- Clean pass 01: `1/1`
- Represented in clean pass 02: `YES`
- Clean receipt(s):

  - `P2-10` — `294BB14ED7429A5616359DD346AAAB0D1C545CE3374AF33182DBEFE9AA702446` — `artifact/runs/clean-reproduction-01/raw/P2-10-CONSUMER.json`

## MAF_GO_MCP_INBAND_DROP

- Conservative lineage: `Microsoft`
- Paths: `P3-01`
- Source carrier(s): CallToolResult.IsError
- Mapper(s): MCP-to-agent content mapper
- Target carrier(s): FunctionResultContent.Error
- First-party consumer(s): toolautocall consecutive-error policy
- Transition class(es): `error_budget_policy_route`
- Clean pass 01: `1/1`
- Represented in clean pass 02: `YES`
- Clean receipt(s):

  - `P3-01` — `81AD94A641D0CB9CA4D860258062EF2C8EE803C49CD580D068C4809342D3F3F9` — `artifact/runs/clean-reproduction-01/raw/P3-01-CONSUMER.json`
