/**
 * Deterministic public-entry probe for BeeAI's MCPTool -> ToolCallingAgent path.
 *
 * Run from the frozen BeeAI TypeScript checkout after `yarn install --immutable`:
 *   yarn tsx ../../artifact/extension/probes/beeai_mcp_public_entry_probe.ts
 *
 * The baseline condition uses the real MCPTool. The preservation condition
 * subclasses that tool only to add the missing failure projection immediately
 * after the real mapper returns. It does not change the Agent consumer.
 */

import { MCPTool } from "../../../.tmp/extension-beeai/typescript/src/tools/mcp.ts";
import { ToolError } from "../../../.tmp/extension-beeai/typescript/src/tools/base.ts";
import { ToolCallingAgent } from "../../../.tmp/extension-beeai/typescript/src/agents/toolCalling/agent.ts";
import { RequirementAgent } from "../../../.tmp/extension-beeai/typescript/src/agents/requirement/agent.ts";
import { DummyChatModel } from "../../../.tmp/extension-beeai/typescript/src/adapters/dummy/backend/chat.ts";
import {
  ChatModelInput,
  ChatModelOutput,
} from "../../../.tmp/extension-beeai/typescript/src/backend/chat.ts";
import {
  AssistantMessage,
  ToolMessage,
} from "../../../.tmp/extension-beeai/typescript/src/backend/message.ts";
import { UnconstrainedMemory } from "../../../.tmp/extension-beeai/typescript/src/memory/unconstrainedMemory.ts";
import type { GetRunContext } from "../../../.tmp/extension-beeai/typescript/src/context.ts";
import { writeFileSync } from "node:fs";

type SourceResult = {
  isError?: boolean;
  content: Array<{ type: "text"; text: string }>;
};

class ScriptedChatModel extends DummyChatModel {
  private turn = 0;

  protected async _create(
    _input: ChatModelInput,
    _run: GetRunContext<this>,
  ): Promise<ChatModelOutput> {
    this.turn += 1;
    if (this.turn === 1) {
      return new ChatModelOutput([
        new AssistantMessage({
          type: "tool-call",
          toolCallId: "call_mcp",
          toolName: "demo_mcp",
          input: {},
        }),
      ]);
    }
    return new ChatModelOutput([
      new AssistantMessage({
        type: "tool-call",
        toolCallId: "call_final",
        toolName: "final_answer",
        input: { response: "done" },
      }),
    ]);
  }

  protected async *_createStream(
    input: ChatModelInput,
    run: GetRunContext<this>,
  ): AsyncGenerator<ChatModelOutput, void> {
    yield await this._create(input, run);
  }
}

class PreservingMCPTool extends MCPTool {
  protected async _run(input: any, options: any, run: any) {
    const output = await super._run(input, options, run);
    if (output.result?.isError === true) {
      throw new ToolError(JSON.stringify(output.result.content));
    }
    return output;
  }
}

function makeTool(source: SourceResult, preserving: boolean): MCPTool {
  const client = {
    callTool: async () => structuredClone(source),
    listTools: async () => ({ tools: [] }),
  };
  const tool = {
    name: "demo_mcp",
    description: "deterministic MCP tool",
    inputSchema: { type: "object", properties: {}, additionalProperties: false },
  };
  const ToolClass = preserving ? PreservingMCPTool : MCPTool;
  return new ToolClass({ client: client as any, tool: tool as any });
}

async function runCondition(
  condition: string,
  source: SourceResult,
  preserving: boolean,
) {
  const tool = makeTool(source, preserving);
  const memory = new UnconstrainedMemory();
  const agent = new ToolCallingAgent({
    llm: new ScriptedChatModel(),
    memory,
    tools: [tool],
    execution: { totalMaxRetries: 3, maxRetriesPerStep: 0 },
  });
  const output = await agent.run({ prompt: "run the deterministic tool" });
  const toolMessages = output.memory.messages
    .filter((message) => message instanceof ToolMessage)
    .map((message) => message.toPlain());
  const first = toolMessages[0] as any;
  const outputType = first?.content?.[0]?.output?.type;
  const outputValue = first?.content?.[0]?.output?.value;
  return {
    condition,
    source_is_error: source.isError ?? null,
    target_tool_message_output_type: outputType,
    target_tool_message_output_value: outputValue,
    target_tool_call_id: first?.content?.[0]?.toolCallId ?? null,
    diagnostic_text_preserved: String(outputValue ?? "").includes(source.content[0]?.text ?? ""),
    target_tool_message: first ?? null,
    final_text: output.result.text,
  };
}

async function runRequirementCondition(
  condition: string,
  source: SourceResult,
  preserving: boolean,
) {
  const tool = makeTool(source, preserving);
  const agent = new RequirementAgent({
    llm: new ScriptedChatModel(),
    tools: [tool],
    toolCallChecker: false,
    execution: { totalMaxRetries: 3, maxRetriesPerStep: 1, maxIterations: 3 },
  });
  const output = await agent.run({ prompt: "run the deterministic tool" });
  const step = output.state.steps[0];
  return {
    condition,
    source_is_error: source.isError ?? null,
    step_error: step?.error?.constructor?.name ?? null,
    step_error_message: step?.error?.message ?? null,
    step_output: step?.output?.getTextContent() ?? null,
    iteration: output.state.iteration,
    final_text: output.result.text,
  };
}

async function main() {
  const sourcePatched = process.env.BEEAI_SOURCE_PATCHED === "1";
  const failed: SourceResult = {
    isError: true,
    content: [{ type: "text", text: "boom" }],
  };
  const successA: SourceResult = {
    isError: false,
    content: [{ type: "text", text: "ok" }],
  };
  const successB: SourceResult = {
    content: [{ type: "text", text: "ok-default" }],
  };
  const failedEmpty: SourceResult = {
    isError: true,
    content: [{ type: "text", text: "" }],
  };
  const successErrorWords: SourceResult = {
    isError: false,
    content: [{ type: "text", text: "error failed permission denied" }],
  };

  const rows = [
    await runCondition("observed-failure", failed, false),
    await runCondition("preserved-failure", failed, true),
    await runCondition("successful-explicit", successA, false),
    await runCondition("successful-default", successB, false),
    await runCondition("failed-empty", failedEmpty, false),
    await runCondition("success-error-words", successErrorWords, false),
  ];
  const requirementRows = [
    await runRequirementCondition("observed-failure", failed, false),
    await runRequirementCondition("preserved-failure", failed, true),
    await runRequirementCondition("successful-explicit", successA, false),
    await runRequirementCondition("successful-default", successB, false),
    await runRequirementCondition("failed-empty", failedEmpty, false),
    await runRequirementCondition("success-error-words", successErrorWords, false),
  ];

  const expectedObservedType = sourcePatched ? "error-text" : "text";
  if (rows[0].target_tool_message_output_type !== expectedObservedType) {
    throw new Error(`observed failed result did not enter ${expectedObservedType}`);
  }
  if (rows[1].target_tool_message_output_type !== "error-text") {
    throw new Error("preserved failed result did not enter the error-text branch");
  }
  if (rows[2].target_tool_message_output_type !== "text" || rows[3].target_tool_message_output_type !== "text") {
    throw new Error("successful controls changed branch");
  }
  if (rows[4].target_tool_message_output_type !== expectedObservedType) {
    throw new Error("empty failed payload did not follow machine status");
  }
  if (rows[5].target_tool_message_output_type !== "text") {
    throw new Error("success payload containing error words was misclassified");
  }
  if (!rows[0].diagnostic_text_preserved || rows[0].target_tool_call_id !== "call_mcp") {
    throw new Error("observed mapper did not preserve diagnostic text and call id");
  }
  const expectedObservedError = sourcePatched ? "ToolError" : null;
  if (requirementRows[0].step_error !== expectedObservedError) {
    throw new Error(`observed RequirementAgent classification was not ${expectedObservedError}`);
  }
  if (requirementRows[1].step_error !== "ToolError") {
    throw new Error("preserved RequirementAgent condition did not record ToolError");
  }
  if (requirementRows[2].step_error !== null || requirementRows[3].step_error !== null) {
    throw new Error("RequirementAgent successful controls changed classification");
  }
  if (requirementRows[4].step_error !== expectedObservedError) {
    throw new Error("RequirementAgent empty failure did not follow machine status");
  }
  if (requirementRows[5].step_error !== null) {
    throw new Error("RequirementAgent inferred failure from diagnostic words");
  }

  const payload = {
    project: "BeeAI Framework TypeScript",
    verdict: sourcePatched ? "SOURCE_PATCH_PASS" : "STRICT_CANDIDATE",
    source_patched: sourcePatched,
    tool_calling_agent_rows: rows,
    requirement_agent_rows: requirementRows,
  };
  const rendered = JSON.stringify(payload, null, 2);
  if (process.env.OUTPUT_PATH) {
    writeFileSync(process.env.OUTPUT_PATH, `${rendered}\n`, "utf8");
  }
  console.log(rendered);
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
