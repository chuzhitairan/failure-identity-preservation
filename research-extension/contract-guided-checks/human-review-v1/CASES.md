# 固定案例与源码入口

阅读顺序不代表预期分类。所有案例均来自作者已探索范围。

## N1 — Google ADK：工具异常与用户错误回调

比较无回调与用户回调返回 dict 的配置。追踪责任、结果对象和下游状态；不要预设它们应有相同结果。

- [src/google/adk/flows/llm_flows/_tool_caller.py](sources/adk/src/google/adk/flows/llm_flows/_tool_caller.py)；[固定版本](https://github.com/google/adk-python/blob/a119dd7751082dbbd9a65f71e359abdc2be659cc/src/google/adk/flows/llm_flows/_tool_caller.py)

- [src/google/adk/flows/llm_flows/_tool_error_handler.py](sources/adk/src/google/adk/flows/llm_flows/_tool_error_handler.py)；[固定版本](https://github.com/google/adk-python/blob/a119dd7751082dbbd9a65f71e359abdc2be659cc/src/google/adk/flows/llm_flows/_tool_error_handler.py)

## N2 — LlamaIndex：FunctionTool 和 ToolOutput

分析同步／异步函数直接返回 ToolOutput，以及 callback 返回 ToolOutput 的不同分支。失败字段、调用身份与配置各约束什么？

- [llama-index-core/llama_index/core/tools/types.py](sources/llama/llama-index-core/llama_index/core/tools/types.py)；[固定版本](https://github.com/run-llama/llama_index/blob/d2ac544a27c73d2a68e9c57efec4b2ac0ef99892/llama-index-core/llama_index/core/tools/types.py)

- [llama-index-core/llama_index/core/tools/function_tool.py](sources/llama/llama-index-core/llama_index/core/tools/function_tool.py)；[固定版本](https://github.com/run-llama/llama_index/blob/d2ac544a27c73d2a68e9c57efec4b2ac0ef99892/llama-index-core/llama_index/core/tools/function_tool.py)

- [llama-index-core/llama_index/core/tools/calling.py](sources/llama/llama-index-core/llama_index/core/tools/calling.py)；[固定版本](https://github.com/run-llama/llama_index/blob/d2ac544a27c73d2a68e9c57efec4b2ac0ef99892/llama-index-core/llama_index/core/tools/calling.py)

- [llama-index-core/llama_index/core/llms/function_calling.py](sources/llama/llama-index-core/llama_index/core/llms/function_calling.py)；[固定版本](https://github.com/run-llama/llama_index/blob/d2ac544a27c73d2a68e9c57efec4b2ac0ef99892/llama-index-core/llama_index/core/llms/function_calling.py)

- [llama-index-core/llama_index/core/agent/workflow/base_agent.py](sources/llama/llama-index-core/llama_index/core/agent/workflow/base_agent.py)；[固定版本](https://github.com/run-llama/llama_index/blob/d2ac544a27c73d2a68e9c57efec4b2ac0ef99892/llama-index-core/llama_index/core/agent/workflow/base_agent.py)

## N3 — MAF Go：MCP 工具结果与调用预算

从 MCP IsError=true 结果追踪 wrapper、autocall 和预算；同时阅读原生测试及提供的完整 issue 讨论。区分局部返回约定和预算适用类别。

- [tool/mcptool/mcp.go](sources/go/tool/mcptool/mcp.go)；[固定版本](https://github.com/microsoft/agent-framework-go/blob/86079f91803314c1f3a6bbc249b6f3ed0c933854/tool/mcptool/mcp.go)

- [tool/mcptool/mcp_test.go](sources/go/tool/mcptool/mcp_test.go)；[固定版本](https://github.com/microsoft/agent-framework-go/blob/86079f91803314c1f3a6bbc249b6f3ed0c933854/tool/mcptool/mcp_test.go)

- [agent/harness/toolautocall/autocall.go](sources/go/agent/harness/toolautocall/autocall.go)；[固定版本](https://github.com/microsoft/agent-framework-go/blob/86079f91803314c1f3a6bbc249b6f3ed0c933854/agent/harness/toolautocall/autocall.go)

- [agent/harness/toolautocall/autocall_test.go](sources/go/agent/harness/toolautocall/autocall_test.go)；[固定版本](https://github.com/microsoft/agent-framework-go/blob/86079f91803314c1f3a6bbc249b6f3ed0c933854/agent/harness/toolautocall/autocall_test.go)

- [message/content.go](sources/go/message/content.go)；[固定版本](https://github.com/microsoft/agent-framework-go/blob/86079f91803314c1f3a6bbc249b6f3ed0c933854/message/content.go)

另读 public-discussions/go-492.json 和 go-492-comments.json（全部评论）；时间线与 PR #189 一并提供。

## N4 — MAF Python：AG-UI 往返与 Bedrock 编码

以 Content.exception 表达的工具失败经过 outbound 和 inbound serializer，再交给 Bedrock 请求 mapper。请评估每一步的语义承诺、生命周期及替代解释。

- [python/packages/core/agent_framework/_types.py](sources/maf/python/packages/core/agent_framework/_types.py)；[固定版本](https://github.com/microsoft/agent-framework/blob/2c49f50cf08ebb6c1687146336f039051f159333/python/packages/core/agent_framework/_types.py)

- [python/packages/ag-ui/agent_framework_ag_ui/_message_adapters.py](sources/maf/python/packages/ag-ui/agent_framework_ag_ui/_message_adapters.py)；[固定版本](https://github.com/microsoft/agent-framework/blob/2c49f50cf08ebb6c1687146336f039051f159333/python/packages/ag-ui/agent_framework_ag_ui/_message_adapters.py)

- [python/packages/bedrock/agent_framework_bedrock/_chat_client.py](sources/maf/python/packages/bedrock/agent_framework_bedrock/_chat_client.py)；[固定版本](https://github.com/microsoft/agent-framework/blob/2c49f50cf08ebb6c1687146336f039051f159333/python/packages/bedrock/agent_framework_bedrock/_chat_client.py)

- [sdks/typescript/packages/core/src/types.ts](sources/agui/sdks/typescript/packages/core/src/types.ts)；[固定版本](https://github.com/ag-ui-protocol/ag-ui/blob/54c155826620892610d6f9cc0d697d0c6f70ae7c/sdks/typescript/packages/core/src/types.ts)

## N5 — BeeAI TypeScript：MCPTool 与 Tool.run

区分协议工具执行失败、HTTP 非 OK 和 domain-not-found。比较 TypeScript 具体接口及测试；另有 Python 上游修改，请自行判断它的适用范围。

- [typescript/src/tools/mcp.ts](sources/bee/typescript/src/tools/mcp.ts)；[固定版本](https://github.com/i-am-bee/beeai-framework/blob/6a8b28f54073790f9a8135320a0e9ed1d4cef602/typescript/src/tools/mcp.ts)

- [typescript/src/tools/mcp.test.ts](sources/bee/typescript/src/tools/mcp.test.ts)；[固定版本](https://github.com/i-am-bee/beeai-framework/blob/6a8b28f54073790f9a8135320a0e9ed1d4cef602/typescript/src/tools/mcp.test.ts)

- [typescript/src/tools/base.ts](sources/bee/typescript/src/tools/base.ts)；[固定版本](https://github.com/i-am-bee/beeai-framework/blob/6a8b28f54073790f9a8135320a0e9ed1d4cef602/typescript/src/tools/base.ts)

- [typescript/src/agents/requirement/utils/tool.ts](sources/bee/typescript/src/agents/requirement/utils/tool.ts)；[固定版本](https://github.com/i-am-bee/beeai-framework/blob/6a8b28f54073790f9a8135320a0e9ed1d4cef602/typescript/src/agents/requirement/utils/tool.ts)

- [typescript/src/tools/weather/openMeteo.ts](sources/bee/typescript/src/tools/weather/openMeteo.ts)；[固定版本](https://github.com/i-am-bee/beeai-framework/blob/6a8b28f54073790f9a8135320a0e9ed1d4cef602/typescript/src/tools/weather/openMeteo.ts)

- [typescript/tests/e2e/tools/openMeteo.test.ts](sources/bee/typescript/tests/e2e/tools/openMeteo.test.ts)；[固定版本](https://github.com/i-am-bee/beeai-framework/blob/6a8b28f54073790f9a8135320a0e9ed1d4cef602/typescript/tests/e2e/tools/openMeteo.test.ts)

- [docs/src/content/docs/modules/tools.mdx](sources/bee/docs/src/content/docs/modules/tools.mdx)；[固定版本](https://github.com/i-am-bee/beeai-framework/blob/6a8b28f54073790f9a8135320a0e9ed1d4cef602/docs/src/content/docs/modules/tools.mdx)

另读 public-discussions/beeai-1064*.json 与 beeai-1065*.json（含修改文件）。

## N6 — MAF Go：FunctionResultContent 的 JSON 往返

研究序列化前后的 Error 与 Result，并查看具体原生测试。此处的生命周期是否与即时调用路径相同？请先确定被测转换的契约。

- [message/content.go](sources/go/message/content.go)；[固定版本](https://github.com/microsoft/agent-framework-go/blob/86079f91803314c1f3a6bbc249b6f3ed0c933854/message/content.go)

- [message/content_test.go](sources/go/message/content_test.go)；[固定版本](https://github.com/microsoft/agent-framework-go/blob/86079f91803314c1f3a6bbc249b6f3ed0c933854/message/content_test.go)

## N7 — Google ADK：Interactions 成对转换

对 FunctionResultStep/Delta 与 FunctionResponse 的两个方向分别建立证据。判断哪些行为被测试明确约束，哪些需要对称性推断。

- [src/google/adk/models/interactions_utils.py](sources/adk/src/google/adk/models/interactions_utils.py)；[固定版本](https://github.com/google/adk-python/blob/a119dd7751082dbbd9a65f71e359abdc2be659cc/src/google/adk/models/interactions_utils.py)

- [tests/unittests/models/test_interactions_utils.py](sources/adk/tests/unittests/models/test_interactions_utils.py)；[固定版本](https://github.com/google/adk-python/blob/a119dd7751082dbbd9a65f71e359abdc2be659cc/tests/unittests/models/test_interactions_utils.py)
