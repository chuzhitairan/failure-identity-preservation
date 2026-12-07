# Source and output receipt

All repositories were selected and revision-frozen before source-outcome
inspection. The working copies were subsequently restored to their frozen
source content after the temporary mapper-patch execution.

| Item | SHA-256 |
|---|---|
| smolagents `src/smolagents/mcp_client.py` | `6F1217EBA3038BFAF4980AC4DB95BBCBA924B76E5874B45EACDF5AA9385B4A74` |
| Strands `mcp_client.py` | `88E5EB51CEB7A815F063BF817DEC36A788673AE87DF15A240168AF4B490449A0` |
| Strands `_executor.py` | `C72A26E74513A8883D1F71BD263E94321FF5B9B9C8922280676727DAC97EB6C2` |
| BeeAI TypeScript `tools/mcp.ts` | `370832075335441899BC899EFC2092FEE2857AA665195B233105BA4AC60D6F96` |
| BeeAI RequirementAgent `utils/tool.ts` | `F34C3AD247A58004D5F47517411D8949A5506829C84A0B61AA2DF4B086978971` |
| BeeAI RequirementAgent `runner.ts` | `625545BC9BA6B152E1BC43DCE07004DA050C81969F3D58C06F1072A095108E13` |
| BeeAI ToolCallingAgent `agent.ts` | `01633BCDD2C810B093DA3EE6210FB3F4852CE9D3B2D57705E090747E37397781` |
| BeeAI Python `tools/mcp/mcp.py` | `4F93A15227B103C896BDCD3D449545D6772CF1F4AD47627A859361D839E6072A` |
| `strands-mcp-boundary.json` | `1169F3CD5ABC3FAED8C91A8D25C293DCE803784853874EB11D569F4082813D46` |
| `beeai-mcp-baseline.json` | `A991350671F616C985D9B70AA378C337B1FACCF584F0EF7AC17A0A369592B6D9` |
| `beeai-mcp-source-patched.json` | `C8638A36F06CC70BCA62D71FE2C7132957BF2B5AFDD413E3A05CEFDA12CD790B` |

BeeAI historical anchor: merged commit
`fecb12717581864b7fae781de05ddbeda35adaf4` (PR #1065, 2025-09-03)
changed only the Python MCP implementation and its Python unit test. The
TypeScript MCP implementation had existed since
`077f1056974dca13f676f019f5c90ed170d4a207` (2025-01-09) and was unchanged by
the repair.
