# AG-UI 兼容性补强结果

2026-09-17。这是对 P2-10 实验干预的后续维护检查，不增加路径、实现簇或缺陷数量。
作者侧 AI 完成；不是独立审查者执行，也没有上游批准。

## 结果

旧实验补丁无条件写入 error，因此普通成功会得到 `error: null`。
固定 AG-UI TypeScript `ToolMessageSchema` 定义为 `z.string().optional()`：
字段可以省略，但 null 不属于允许值。本轮直接运行完整固定 schema，而非手写近似判断。

新候选仅在 `exception is not None` 时生成 error，inbound 则读取标准工具消息的 error。
八个输入覆盖 None、空字符串、非空错误与 Unicode 错误，以及空／含错误词 payload；
每个输入执行 original、outbound、inbound、candidate、historical 五种条件。

| 检查 | 实际结果 |
|---|---|
| 历史双向干预的 8 个 wire 消息 | 6 通过，2 个成功消息因 error=null 被拒绝 |
| 新候选的 8 个 wire 消息 | 全部通过，exception／payload／call ID 按检查范围保留 |
| 一个混合并行结果消息 | 4 个 wire 消息全部通过，保留各自 call ID 与异常值 |
| 已转换字典对照 | 2 项通过；原始与候选输出、输入均不变 |
| 同一原生 message-adapter 测试文件 | 原始 128/128；候选 128/128，测试 ID 集合一致 |

全表 schema 检查共 46 个消息，包括其他三个条件；这不是 46 个独立案例。
Node 24.19.0，Zod 3.25.67，满足固定包的 ^3.22.4 依赖约束。只做 TypeScript
类型擦除与本地导入解析，不替换 schema；没有运行完整 AG-UI conformance suite。

## 保留了没有恢复最终状态的反例

第一次运行预期所有非 None 异常均得到 Bedrock error，遇空字符串时失败。
源码核对显示 Bedrock 使用 truthiness：空字符串即使被完整保存，也输出 success。
run-1 留存，EXECUTION-NOTES.md 记录此变化；run-2 明确记录两个输入未达到原先
“按是否存在错误字段判断”的终端预期，没有改 fixture 或补丁来隐藏反例。

混合消息对应异常 `["permission denied", None, "", None]`，最终 status 为
`[error, success, success, success]`。这不被称为一个新 Bedrock 缺陷：还需要
其空值政策的责任证据。它说明本候选的已验证承诺是**序列化保留**，不能泛称
所有失败值都恢复最终处理，也不能仅凭 128 个旧测试通过宣称生产安全。

## 证据与修复边界

- MAF 固定版本：2c49f50cf08ebb6c1687146336f039051f159333。
- AG-UI 固定版本：54c155826620892610d6f9cc0d697d0c6f70ae7c。
- `results/run-2/candidate.patch`：两处映射修改，仅针对标准工具消息。
- `native.json`：40 个单消息条件、混合消息、字典对照、真实 Bedrock 编码。
- `schema.json`：逐消息完整 schema 的结果与错误路径。
- `pytest-original.json`、`pytest-candidate.json`：同一 128 项测试及原始输出。
- pinned 目录：固定 TS 定义、元数据依赖、包配置和原始 Python mapper。
- pinned-native-tests：未改写的测试文件、conftest 和项目测试配置。

实际原生模块逐一与 git blob 核对；测试文件来自固定 git blob。
补丁在隔离模块中编译，不修改上游工作树。仅运行 message-adapter 文件，不是
完整项目 CI、网络服务测试、生产负载测试或维护者确认。未发送 issue/PR。

这项结果已以短段纳入 Draft 36；旧干预与旧运行仍完整保留。
