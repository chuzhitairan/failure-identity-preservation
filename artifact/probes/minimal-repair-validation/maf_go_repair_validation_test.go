// Copyright (c) Microsoft. All rights reserved.

package toolautocall_test

import (
	"context"
	"fmt"
	"iter"
	"os"
	"strings"
	"testing"

	"github.com/microsoft/agent-framework-go/agent"
	"github.com/microsoft/agent-framework-go/agent/harness/toolautocall"
	"github.com/microsoft/agent-framework-go/internal/agenttest"
	"github.com/microsoft/agent-framework-go/message"
	"github.com/microsoft/agent-framework-go/tool"
	"github.com/microsoft/agent-framework-go/tool/mcptool"
	"github.com/modelcontextprotocol/go-sdk/mcp"
)

func failingMCPTool(t *testing.T, attempts *int) tool.FuncTool {
	return controlledMCPTool(t, attempts, "permission denied", true)
}

func controlledMCPTool(t *testing.T, attempts *int, text string, isError bool) tool.FuncTool {
	t.Helper()
	ctx := context.Background()
	server := mcp.NewServer(&mcp.Implementation{Name: "repair-validation", Version: "1"}, nil)
	server.AddTool(&mcp.Tool{Name: "publish", InputSchema: map[string]any{"type": "object"}},
		func(context.Context, *mcp.CallToolRequest) (*mcp.CallToolResult, error) {
			(*attempts)++
			return &mcp.CallToolResult{
				Content: []mcp.Content{&mcp.TextContent{Text: text}},
				IsError: isError,
			}, nil
		})
	clientTransport, serverTransport := mcp.NewInMemoryTransports()
	serverSession, err := server.Connect(ctx, serverTransport, nil)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { _ = serverSession.Close() })
	clientSession, err := mcptool.Connect(ctx, clientTransport)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { _ = clientSession.Close() })
	tools, err := mcptool.ListTools(ctx, clientSession)
	if err != nil || len(tools) != 1 {
		t.Fatalf("ListTools: tools=%d err=%v", len(tools), err)
	}
	return tools[0].(tool.FuncTool)
}

func scriptedPublicProvider(callID string, secondTurnReached *bool, observedResult **message.FunctionResultContent) agent.RunFunc {
	providerCalls := 0
	return func(_ context.Context, messages []*message.Message, _ ...agent.Option) iter.Seq2[*agent.ResponseUpdate, error] {
		return func(yield func(*agent.ResponseUpdate, error) bool) {
			providerCalls++
			if providerCalls == 1 {
				yield(&agent.ResponseUpdate{Contents: message.Contents{
					&message.FunctionCallContent{CallID: callID, Name: "publish", Arguments: `{}`},
				}}, nil)
				return
			}
			*secondTurnReached = true
			for _, msg := range messages {
				for _, content := range msg.Contents {
					if result, ok := content.(*message.FunctionResultContent); ok {
						*observedResult = result
					}
				}
			}
			yield(&agent.ResponseUpdate{Contents: message.Contents{&message.TextContent{Text: "done"}}}, nil)
		}
	}
}

func sequencedMCPTool(t *testing.T, attempts *int, failures []bool) tool.FuncTool {
	t.Helper()
	ctx := context.Background()
	server := mcp.NewServer(&mcp.Implementation{Name: "sequence-validation", Version: "1"}, nil)
	server.AddTool(&mcp.Tool{Name: "publish", InputSchema: map[string]any{"type": "object"}},
		func(context.Context, *mcp.CallToolRequest) (*mcp.CallToolResult, error) {
			index := *attempts
			(*attempts)++
			failed := failures[index]
			text := "ok"
			if failed {
				text = "permission denied"
			}
			return &mcp.CallToolResult{
				Content: []mcp.Content{&mcp.TextContent{Text: text}},
				IsError: failed,
			}, nil
		})
	clientTransport, serverTransport := mcp.NewInMemoryTransports()
	serverSession, err := server.Connect(ctx, serverTransport, nil)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { _ = serverSession.Close() })
	clientSession, err := mcptool.Connect(ctx, clientTransport)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { _ = clientSession.Close() })
	tools, err := mcptool.ListTools(ctx, clientSession)
	if err != nil || len(tools) != 1 {
		t.Fatalf("ListTools: tools=%d err=%v", len(tools), err)
	}
	return tools[0].(tool.FuncTool)
}

func TestRepairValidationAcrossErrorBudgets(t *testing.T) {
	expectPatched := os.Getenv("EXPECT_PATCHED") == "1"
	t.Logf("expect_patched=%v", expectPatched)
	for _, tc := range []struct {
		name      string
		threshold *int
		effective int
	}{
		{name: "zero", threshold: new(0), effective: 0},
		{name: "one", threshold: new(1), effective: 1},
		{name: "default", threshold: nil, effective: 3},
	} {
		t.Run(tc.name, func(t *testing.T) {
			toolAttempts := 0
			builder := agenttest.NewResponseBuilder()
			for i := 0; i < tc.effective+2; i++ {
				if i > 0 {
					builder.NewTurn()
				}
				builder.AddFunctionCall("call-1", "publish", `{}`)
			}
			finalTurnReached := false
			builder.NewTurn(func(context.Context, []*message.Message, ...agent.Option) {
				finalTurnReached = true
			}).AddText("done")
			runner := &agenttest.Runner{Responses: builder.Build()}
			var streamErr error
			for _, err := range toolautocall.New(toolautocall.Config{
				MaximumConsecutiveErrorsPerRequest: tc.threshold,
			}).Run(runner.Run, context.Background(), []*message.Message{message.NewText("publish")}, agent.WithTool(failingMCPTool(t, &toolAttempts))) {
				if err != nil {
					streamErr = err
					break
				}
			}
			if expectPatched {
				if streamErr == nil {
					t.Fatal("repaired mapper did not activate error budget")
				}
				if finalTurnReached {
					t.Fatal("repaired mapper reached final provider turn")
				}
			} else {
				if streamErr != nil {
					t.Fatalf("current mapper unexpectedly activated error budget: %v", streamErr)
				}
				if !finalTurnReached {
					t.Fatal("current mapper did not bypass error budget")
				}
			}
			t.Logf("threshold=%d comparison=error_count>threshold tool_attempts=%d stream_error=%v final_turn=%v", tc.effective, toolAttempts, streamErr != nil, finalTurnReached)
		})
	}
}

func TestRepairValidationSuccessControl(t *testing.T) {
	ctx := context.Background()
	server := mcp.NewServer(&mcp.Implementation{Name: "repair-control", Version: "1"}, nil)
	server.AddTool(&mcp.Tool{Name: "read", InputSchema: map[string]any{"type": "object"}},
		func(context.Context, *mcp.CallToolRequest) (*mcp.CallToolResult, error) {
			return &mcp.CallToolResult{Content: []mcp.Content{&mcp.TextContent{Text: "ok"}}}, nil
		})
	clientTransport, serverTransport := mcp.NewInMemoryTransports()
	serverSession, err := server.Connect(ctx, serverTransport, nil)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { _ = serverSession.Close() })
	clientSession, err := mcptool.Connect(ctx, clientTransport)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { _ = clientSession.Close() })
	tools, err := mcptool.ListTools(ctx, clientSession)
	if err != nil || len(tools) != 1 {
		t.Fatalf("ListTools: tools=%d err=%v", len(tools), err)
	}
	finalTurnReached := false
	runner := &agenttest.Runner{Responses: agenttest.NewResponseBuilder().
		AddFunctionCall("call-1", "read", `{}`).
		NewTurn(func(context.Context, []*message.Message, ...agent.Option) { finalTurnReached = true }).
		AddText("done").Build()}
	zero := 0
	for _, err := range toolautocall.New(toolautocall.Config{MaximumConsecutiveErrorsPerRequest: &zero}).Run(
		runner.Run, ctx, []*message.Message{message.NewText("read")}, agent.WithTool(tools[0].(tool.FuncTool)),
	) {
		if err != nil {
			t.Fatal(err)
		}
	}
	if !finalTurnReached {
		t.Fatal("ordinary success did not reach final provider turn")
	}
}

func TestRepairValidationConsecutiveReset(t *testing.T) {
	expectPatched := os.Getenv("EXPECT_PATCHED") == "1"
	threshold := 1
	for _, tc := range []struct {
		name         string
		failures     []bool
		patchedStops bool
	}{
		{name: "failure-success-failure", failures: []bool{true, false, true}, patchedStops: false},
		{name: "failure-success-failure-failure", failures: []bool{true, false, true, true}, patchedStops: true},
	} {
		t.Run(tc.name, func(t *testing.T) {
			toolAttempts := 0
			builder := agenttest.NewResponseBuilder()
			for i := range tc.failures {
				if i > 0 {
					builder.NewTurn()
				}
				builder.AddFunctionCall(fmt.Sprintf("call-%d", i+1), "publish", "{}")
			}
			finalTurnReached := false
			builder.NewTurn(func(context.Context, []*message.Message, ...agent.Option) {
				finalTurnReached = true
			}).AddText("done")
			runner := &agenttest.Runner{Responses: builder.Build()}
			var streamErr error
			for _, err := range toolautocall.New(toolautocall.Config{
				MaximumConsecutiveErrorsPerRequest: &threshold,
			}).Run(runner.Run, context.Background(), []*message.Message{message.NewText("publish")}, agent.WithTool(sequencedMCPTool(t, &toolAttempts, tc.failures))) {
				if err != nil {
					streamErr = err
					break
				}
			}
			expectedStop := expectPatched && tc.patchedStops
			if (streamErr != nil) != expectedStop {
				t.Fatalf("stream error mismatch: %v", streamErr)
			}
			if finalTurnReached == expectedStop {
				t.Fatalf("final-turn mismatch: reached=%v stop=%v", finalTurnReached, expectedStop)
			}
			if toolAttempts != len(tc.failures) {
				t.Fatalf("tool attempts=%d want=%d", toolAttempts, len(tc.failures))
			}
			t.Logf("sequence=%v threshold=1 tool_attempts=%d stream_error=%v final_turn=%v", tc.failures, toolAttempts, streamErr != nil, finalTurnReached)
		})
	}
}

func TestRepairValidationDiagnosticPreservation(t *testing.T) {
	expectPatched := os.Getenv("EXPECT_PATCHED") == "1"
	attempts := 0
	value, err := failingMCPTool(t, &attempts).Call(context.Background(), "{}")
	if expectPatched {
		if err == nil || !strings.Contains(err.Error(), "permission denied") {
			t.Fatalf("patched diagnostic missing: value=%v err=%v", value, err)
		}
	} else {
		if err != nil || !strings.Contains(fmt.Sprint(value), "permission denied") {
			t.Fatalf("baseline diagnostic missing: value=%v err=%v", value, err)
		}
	}
	t.Logf("diagnostic_preserved=true patched=%v attempts=%d", expectPatched, attempts)
}

func TestRepairValidationPublicAgentEntryAndControls(t *testing.T) {
	expectPatched := os.Getenv("EXPECT_PATCHED") == "1"
	zero := 0
	for _, tc := range []struct {
		name       string
		text       string
		isError    bool
		shouldStop bool
		wantCallID string
	}{
		{name: "empty-failure", text: "", isError: true, shouldStop: expectPatched, wantCallID: "empty-call"},
		{name: "error-words-success", text: "error failed permission denied", isError: false, shouldStop: false, wantCallID: "words-call"},
	} {
		t.Run(tc.name, func(t *testing.T) {
			attempts := 0
			secondTurnReached := false
			var forwarded *message.FunctionResultContent
			provider := scriptedPublicProvider(tc.wantCallID, &secondTurnReached, &forwarded)
			a := agent.New(
				agent.ProviderConfig{
					ProviderName: "deterministic-public-probe",
					Run:          provider,
				},
				agent.Config{
					Middlewares: []agent.Middleware{toolautocall.New(toolautocall.Config{
						MaximumConsecutiveErrorsPerRequest: &zero,
					})},
					Tools: []tool.Tool{controlledMCPTool(t, &attempts, tc.text, tc.isError)},
				},
			)
			_, err := a.RunText(context.Background(), "publish").Collect()
			if (err != nil) != tc.shouldStop {
				t.Fatalf("public Agent.RunText error=%v, want stop=%v", err, tc.shouldStop)
			}
			if secondTurnReached == tc.shouldStop {
				t.Fatalf("second provider turn=%v, want stop=%v", secondTurnReached, tc.shouldStop)
			}
			if !tc.shouldStop {
				if forwarded == nil {
					t.Fatal("public provider did not receive a function result")
				}
				if forwarded.CallID != tc.wantCallID {
					t.Fatalf("forwarded call ID=%q want=%q", forwarded.CallID, tc.wantCallID)
				}
				if tc.isError && forwarded.Error != nil {
					t.Fatalf("released in-band failure unexpectedly set native error: %v", forwarded.Error)
				}
				if !strings.Contains(fmt.Sprint(forwarded.Result), tc.text) {
					t.Fatalf("forwarded diagnostic/result=%v does not contain %q", forwarded.Result, tc.text)
				}
			}
			t.Logf(
				"public_entry=Agent.RunText case=%s patched=%v is_error=%v attempts=%d stopped=%v second_turn=%v call_id=%s",
				tc.name, expectPatched, tc.isError, attempts, tc.shouldStop, secondTurnReached, tc.wantCallID,
			)
		})
	}
}
