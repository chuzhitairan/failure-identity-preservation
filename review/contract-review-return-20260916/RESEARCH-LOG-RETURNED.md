# 原始调查记录——首次版本

## 身份与辅助披露

- 记录者：独立审查者。
- 作者帮助：无。
- 外部网络检索：无。只使用任务包内固定源码、测试及导出的公开讨论 JSON。
- 项目执行：无。未声称依赖已安装、未声称完成复现。

## 读取材料

### 入口、规则和模板

- `READ-FIRST.md`
- `RULES.md`
- `CASES.md`
- `REVIEW-FORM.md`
- `MANIFEST.json`
- `SOURCE-MANIFEST.json`

### N1

- `sources/adk/src/google/adk/flows/llm_flows/_tool_caller.py`
- `sources/adk/src/google/adk/flows/llm_flows/_tool_error_handler.py`

重点：结果规范化、FunctionResponse 构造、prepare/execute pipeline、无回调重抛、插件与 canonical error callback 的优先级、遥测 hook 不修改响应。

### N2

- `sources/llama/llama-index-core/llama_index/core/tools/types.py`
- `sources/llama/llama-index-core/llama_index/core/tools/function_tool.py`
- `sources/llama/llama-index-core/llama_index/core/tools/calling.py`
- `sources/llama/llama-index-core/llama_index/core/llms/function_calling.py`
- `sources/llama/llama-index-core/llama_index/core/agent/workflow/base_agent.py`

重点：`ToolOutput` 定义；sync/async 直接返回与 callback override 的不同分支；异常包装；`is_error` 的下游消费者。

### N3 与 N6

- `sources/go/tool/mcptool/mcp.go`
- `sources/go/tool/mcptool/mcp_test.go`
- `sources/go/agent/harness/toolautocall/autocall.go`
- `sources/go/agent/harness/toolautocall/autocall_test.go`
- `sources/go/message/content.go`
- `sources/go/message/content_test.go`
- `public-discussions/go-492.json`
- `public-discussions/go-492-comments.json`（全部评论）
- `public-discussions/go-492-timeline.json`
- `public-discussions/go-189.json`

重点：MCP rich envelope 与 RawRepresentation；`err=nil` 的精确测试；autocall 的连续错误计数依据；维护者 2026-09-09 评论；FunctionResultContent 的专用 JSON 结构、Error 清零和精确负向测试。

### N4

- `sources/maf/python/packages/core/agent_framework/_types.py`
- `sources/maf/python/packages/ag-ui/agent_framework_ag_ui/_message_adapters.py`
- `sources/maf/python/packages/bedrock/agent_framework_bedrock/_chat_client.py`
- `sources/agui/sdks/typescript/packages/core/src/types.ts`

重点：`Content.exception`/call_id 契约；AG-UI outbound/inbound tool message；AG-UI optional `error`；Bedrock `status` 映射和反向映射。

### N5

- `sources/bee/typescript/src/tools/mcp.ts`
- `sources/bee/typescript/src/tools/mcp.test.ts`
- `sources/bee/typescript/src/tools/base.ts`
- `sources/bee/typescript/src/agents/requirement/utils/tool.ts`
- `sources/bee/typescript/src/tools/weather/openMeteo.ts`
- `sources/bee/typescript/tests/e2e/tools/openMeteo.test.ts`
- `sources/bee/docs/src/content/docs/modules/tools.mdx`
- `public-discussions/beeai-1064.json`
- `public-discussions/beeai-1064-comments.json`（全部评论）
- `public-discussions/beeai-1065.json`
- `public-discussions/beeai-1065-files.json`

重点：MCP result 无条件包装；`Tool.run` 的 throw/retry/error emitter；agent 只捕获 `ToolError`；OpenMeteo 对照；Python PR 的文件适用范围。

### N7

- `sources/adk/src/google/adk/models/interactions_utils.py`
- `sources/adk/tests/unittests/models/test_interactions_utils.py`

重点：FunctionResponse→FunctionResultStepParam 的 error-key 检测及测试；FunctionResultStep/Delta→FunctionResponse 忽略独立 `is_error`；现有反向测试只覆盖成功值。

## 使用的本地只读命令类型

- `Get-ChildItem -Force`、`rg --files`：枚举任务包和检查 `AGENTS.md`。
- `Get-Content -Raw`：读取 Markdown/JSON 入口材料。
- `rg -n`：定位类型、转换函数、失败字段、配置、消费者和测试。
- 带行号的 PowerShell `Get-Content` 片段读取：审阅命中点的完整函数/测试上下文。
- `ConvertFrom-Json`：按时间顺序读取 issue、评论、时间线、PR 及文件清单。
- `Get-FileHash -Algorithm SHA256`：核对 `MANIFEST.json`。

## 首轮标签形成顺序

1. 先按源码确定源失败类别、同调用关联和消费者。
2. 再找精确正向测试、负向测试、配置/回调转移规则。
3. 最后读取任务包已提供的公开讨论，记录其时间和路径适用性。
4. 对 N2、N7 拒绝强制单标签，按配置/方向拆分。
5. 所有执行栏均标为静态预测；没有用“可实现修复”反推原行为违约。

## 工具输出摘要（非执行结果）

- `MANIFEST.json` 所列文件 SHA-256：全部匹配。
- 未找到 `AGENTS.md`。
- 未发现本任务包内作者最终标签、研究补丁或运行输出；也未主动搜索包外材料。
- 没有生成、修改或运行项目源码；只新增 `FIRST-REVIEW.md` 和本调查记录。

## 后续版本规则

本文件和 `FIRST-REVIEW.md` 是首次版本。后续若获得 API 文档、测试输出、作者答复或其他证据，应新建带日期的附录，不覆盖这里的原始判断。
