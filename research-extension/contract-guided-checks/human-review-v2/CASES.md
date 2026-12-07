# 补充案例与固定来源

先独立分析源码／文档，再读完整公开讨论并记录变化。所有单元均属于已知研究范围。

## S1 — FunctionTool 普通返回与 callback

- [llama-index-core/llama_index/core/tools/types.py](sources/llama/llama-index-core/llama_index/core/tools/types.py) — ToolOutput / AsyncBaseTool；[永久链接](https://github.com/run-llama/llama_index/blob/d2ac544a27c73d2a68e9c57efec4b2ac0ef99892/llama-index-core/llama_index/core/tools/types.py)

- [llama-index-core/llama_index/core/tools/function_tool.py](sources/llama/llama-index-core/llama_index/core/tools/function_tool.py) — class FunctionTool; callback docs; call / acall；[永久链接](https://github.com/run-llama/llama_index/blob/d2ac544a27c73d2a68e9c57efec4b2ac0ef99892/llama-index-core/llama_index/core/tools/function_tool.py)

- [llama-index-core/llama_index/core/tools/calling.py](sources/llama/llama-index-core/llama_index/core/tools/calling.py) — call_tool / acall_tool；[永久链接](https://github.com/run-llama/llama_index/blob/d2ac544a27c73d2a68e9c57efec4b2ac0ef99892/llama-index-core/llama_index/core/tools/calling.py)

- [llama-index-core/llama_index/core/llms/function_calling.py](sources/llama/llama-index-core/llama_index/core/llms/function_calling.py) — predict_and_call / apredict_and_call；[永久链接](https://github.com/run-llama/llama_index/blob/d2ac544a27c73d2a68e9c57efec4b2ac0ef99892/llama-index-core/llama_index/core/llms/function_calling.py)

- [llama-index-core/llama_index/core/agent/workflow/base_agent.py](sources/llama/llama-index-core/llama_index/core/agent/workflow/base_agent.py) — aggregate_tool_results；[永久链接](https://github.com/run-llama/llama_index/blob/d2ac544a27c73d2a68e9c57efec4b2ac0ef99892/llama-index-core/llama_index/core/agent/workflow/base_agent.py)

- [docs/src/content/docs/framework/module_guides/deploying/agents/tools.md](sources/llama/docs/src/content/docs/framework/module_guides/deploying/agents/tools.md) — FunctionTool / Return Direct；[永久链接](https://github.com/run-llama/llama_index/blob/d2ac544a27c73d2a68e9c57efec4b2ac0ef99892/docs/src/content/docs/framework/module_guides/deploying/agents/tools.md)

- [llama-index-core/tests/tools/test_base.py](sources/llama/llama-index-core/tests/tools/test_base.py) — full file；[永久链接](https://github.com/run-llama/llama_index/blob/d2ac544a27c73d2a68e9c57efec4b2ac0ef99892/llama-index-core/tests/tools/test_base.py)

- [llama-index-core/tests/tools/test_calling.py](sources/llama/llama-index-core/tests/tools/test_calling.py) — full file；[永久链接](https://github.com/run-llama/llama_index/blob/d2ac544a27c73d2a68e9c57efec4b2ac0ef99892/llama-index-core/tests/tools/test_calling.py)

## S2 — MCP 工厂到 FunctionTool

同时使用 S1 的 FunctionTool、类型与消费者。协议背景参见 [MCP 2025-06-18 Error Handling](https://modelcontextprotocol.io/specification/2025-06-18/server/tools#error-handling)：它区分协议错误与工具结果中的执行错误，但此处仍需判断宿主映射契约。

- [llama-index-integrations/tools/llama-index-tools-mcp/llama_index/tools/mcp/base.py](sources/llama/llama-index-integrations/tools/llama-index-tools-mcp/llama_index/tools/mcp/base.py) — _create_tool_fn / to_tool_list_async；[永久链接](https://github.com/run-llama/llama_index/blob/d2ac544a27c73d2a68e9c57efec4b2ac0ef99892/llama-index-integrations/tools/llama-index-tools-mcp/llama_index/tools/mcp/base.py)

- [llama-index-integrations/tools/llama-index-tools-mcp/llama_index/tools/mcp/client.py](sources/llama/llama-index-integrations/tools/llama-index-tools-mcp/llama_index/tools/mcp/client.py) — BasicMCPClient.call_tool；[永久链接](https://github.com/run-llama/llama_index/blob/d2ac544a27c73d2a68e9c57efec4b2ac0ef99892/llama-index-integrations/tools/llama-index-tools-mcp/llama_index/tools/mcp/client.py)

- [llama-index-integrations/tools/llama-index-tools-mcp/README.md](sources/llama/llama-index-integrations/tools/llama-index-tools-mcp/README.md) — Usage / MCP Client Usage；[永久链接](https://github.com/run-llama/llama_index/blob/d2ac544a27c73d2a68e9c57efec4b2ac0ef99892/llama-index-integrations/tools/llama-index-tools-mcp/README.md)

- [llama-index-integrations/tools/llama-index-tools-mcp/tests/test_tools_mcp.py](sources/llama/llama-index-integrations/tools/llama-index-tools-mcp/tests/test_tools_mcp.py) — full file；[永久链接](https://github.com/run-llama/llama_index/blob/d2ac544a27c73d2a68e9c57efec4b2ac0ef99892/llama-index-integrations/tools/llama-index-tools-mcp/tests/test_tools_mcp.py)

- [llama-index-integrations/tools/llama-index-tools-mcp/tests/server.py](sources/llama/llama-index-integrations/tools/llama-index-tools-mcp/tests/server.py) — tool fixtures；[永久链接](https://github.com/run-llama/llama_index/blob/d2ac544a27c73d2a68e9c57efec4b2ac0ef99892/llama-index-integrations/tools/llama-index-tools-mcp/tests/server.py)

- [llama-index-integrations/tools/llama-index-tools-mcp/tests/test_client.py](sources/llama/llama-index-integrations/tools/llama-index-tools-mcp/tests/test_client.py) — full file；[永久链接](https://github.com/run-llama/llama_index/blob/d2ac544a27c73d2a68e9c57efec4b2ac0ef99892/llama-index-integrations/tools/llama-index-tools-mcp/tests/test_client.py)

## S3 — MAF Python / AG-UI 出入站与 provider 生命周期

- [python/packages/core/agent_framework/_types.py](sources/maf/python/packages/core/agent_framework/_types.py) — Content.from_function_result；[永久链接](https://github.com/microsoft/agent-framework/blob/2c49f50cf08ebb6c1687146336f039051f159333/python/packages/core/agent_framework/_types.py)

- [python/packages/ag-ui/agent_framework_ag_ui/_message_adapters.py](sources/maf/python/packages/ag-ui/agent_framework_ag_ui/_message_adapters.py) — normalize_agui_input_messages / both conversions；[永久链接](https://github.com/microsoft/agent-framework/blob/2c49f50cf08ebb6c1687146336f039051f159333/python/packages/ag-ui/agent_framework_ag_ui/_message_adapters.py)

- [python/packages/ag-ui/agent_framework_ag_ui/_client.py](sources/maf/python/packages/ag-ui/agent_framework_ag_ui/_client.py) — _convert_messages_to_agui_format and its call sites；[永久链接](https://github.com/microsoft/agent-framework/blob/2c49f50cf08ebb6c1687146336f039051f159333/python/packages/ag-ui/agent_framework_ag_ui/_client.py)

- [python/packages/ag-ui/agent_framework_ag_ui/_agent_run.py](sources/maf/python/packages/ag-ui/agent_framework_ag_ui/_agent_run.py) — normalize_agui_input_messages and agent.run call sites；[永久链接](https://github.com/microsoft/agent-framework/blob/2c49f50cf08ebb6c1687146336f039051f159333/python/packages/ag-ui/agent_framework_ag_ui/_agent_run.py)

- [python/packages/ag-ui/README.md](sources/maf/python/packages/ag-ui/README.md) — client/server setup and conversation history；[永久链接](https://github.com/microsoft/agent-framework/blob/2c49f50cf08ebb6c1687146336f039051f159333/python/packages/ag-ui/README.md)

- [python/packages/ag-ui/tests/ag_ui/test_message_adapters.py](sources/maf/python/packages/ag-ui/tests/ag_ui/test_message_adapters.py) — full file；[永久链接](https://github.com/microsoft/agent-framework/blob/2c49f50cf08ebb6c1687146336f039051f159333/python/packages/ag-ui/tests/ag_ui/test_message_adapters.py)

- [python/packages/ag-ui/tests/ag_ui/test_http_round_trip.py](sources/maf/python/packages/ag-ui/tests/ag_ui/test_http_round_trip.py) — full file；[永久链接](https://github.com/microsoft/agent-framework/blob/2c49f50cf08ebb6c1687146336f039051f159333/python/packages/ag-ui/tests/ag_ui/test_http_round_trip.py)

- [python/packages/bedrock/agent_framework_bedrock/_chat_client.py](sources/maf/python/packages/bedrock/agent_framework_bedrock/_chat_client.py) — toolResult.status and content.exception；[永久链接](https://github.com/microsoft/agent-framework/blob/2c49f50cf08ebb6c1687146336f039051f159333/python/packages/bedrock/agent_framework_bedrock/_chat_client.py)

- [sdks/typescript/packages/core/src/types.ts](sources/agui/sdks/typescript/packages/core/src/types.ts) — ToolMessageSchema；[永久链接](https://github.com/ag-ui-protocol/ag-ui/blob/54c155826620892610d6f9cc0d697d0c6f70ae7c/sdks/typescript/packages/core/src/types.ts)

- [docs/concepts/messages.mdx](sources/agui/docs/concepts/messages.mdx) — Tool Messages；[永久链接](https://github.com/ag-ui-protocol/ag-ui/blob/54c155826620892610d6f9cc0d697d0c6f70ae7c/docs/concepts/messages.mdx)

- [docs/sdk/python/core/types.mdx](sources/agui/docs/sdk/python/core/types.mdx) — ToolMessage；[永久链接](https://github.com/ag-ui-protocol/ag-ui/blob/54c155826620892610d6f9cc0d697d0c6f70ae7c/docs/sdk/python/core/types.mdx)

- [docs/sdk/js/core/types.mdx](sources/agui/docs/sdk/js/core/types.mdx) — ToolMessage；[永久链接](https://github.com/ag-ui-protocol/ag-ui/blob/54c155826620892610d6f9cc0d697d0c6f70ae7c/docs/sdk/js/core/types.mdx)

## 公开讨论（阶段 B）
S1：issue #22929、PR #22941；S2：issue #22943、PR #22944；PR #22992 涉及两者。先看元数据，再看全部评论／review，不把发起者、bot、社区 review 或未合并提案等同于项目已接受的契约。当前 API 状态只代表抓取时点，不倒填到固定源码或首次审查。
