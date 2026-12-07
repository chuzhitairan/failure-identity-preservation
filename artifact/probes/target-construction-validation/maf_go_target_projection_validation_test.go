// Copyright (c) Microsoft. All rights reserved.

package toolautocall_test

import (
	"context"
	"fmt"
	"iter"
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

func targetProjectionMCPTool(t *testing.T, isError bool) tool.FuncTool {
	t.Helper()
	ctx := context.Background()
	server := mcp.NewServer(&mcp.Implementation{Name: "target-projection", Version: "1"}, nil)
	server.AddTool(
		&mcp.Tool{Name: "publish", InputSchema: map[string]any{"type": "object"}},
		func(context.Context, *mcp.CallToolRequest) (*mcp.CallToolResult, error) {
			return &mcp.CallToolResult{
				Meta:              mcp.Meta{"requestId": "req-1"},
				Content:           []mcp.Content{&mcp.TextContent{Text: "permission denied"}},
				StructuredContent: map[string]any{"code": "denied"},
				IsError:           isError,
			}, nil
		},
	)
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

func targetProjectionSequenceTool(t *testing.T, attempts *int, failures []bool) tool.FuncTool {
	t.Helper()
	ctx := context.Background()
	server := mcp.NewServer(&mcp.Implementation{Name: "target-sequence", Version: "1"}, nil)
	server.AddTool(
		&mcp.Tool{Name: "publish", InputSchema: map[string]any{"type": "object"}},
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
		},
	)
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

func targetProjectionProvider(callID string, reached *bool, observed **message.FunctionResultContent) agent.RunFunc {
	turn := 0
	return func(_ context.Context, messages []*message.Message, _ ...agent.Option) iter.Seq2[*agent.ResponseUpdate, error] {
		return func(yield func(*agent.ResponseUpdate, error) bool) {
			turn++
			if turn == 1 {
				yield(&agent.ResponseUpdate{Contents: message.Contents{
					&message.FunctionCallContent{CallID: callID, Name: "publish", Arguments: `{}`},
				}}, nil)
				return
			}
			*reached = true
			for _, msg := range messages {
				for _, content := range msg.Contents {
					if result, ok := content.(*message.FunctionResultContent); ok {
						*observed = result
					}
				}
			}
			yield(&agent.ResponseUpdate{Contents: message.Contents{&message.TextContent{Text: "done"}}}, nil)
		}
	}
}

func TestTargetProjectionPreservesWrapperContract(t *testing.T) {
	value, err := targetProjectionMCPTool(t, true).Call(context.Background(), `{}`)
	if err != nil {
		t.Fatalf("wrapper returned Go error: %v", err)
	}
	contents, ok := value.([]message.Content)
	if !ok || len(contents) != 1 {
		t.Fatalf("wrapper result=%T len=%d, want one []message.Content", value, len(contents))
	}
	raw, ok := contents[0].Header().RawRepresentation.(*mcp.CallToolResult)
	if !ok || raw == nil || !raw.IsError {
		t.Fatalf("raw representation=%T IsError=%v", contents[0].Header().RawRepresentation, ok && raw.IsError)
	}
	if raw.Meta["requestId"] != "req-1" || !strings.Contains(fmt.Sprint(value), "permission denied") {
		t.Fatalf("preserved result missing metadata or diagnostic: %#v", value)
	}
	t.Log("wrapper_contract=nil_error payload_preserved=true raw_is_error=true")
}

func TestTargetProjectionRestoresHostPolicy(t *testing.T) {
	for _, tc := range []struct {
		name       string
		isError    bool
		limit      int
		wantStop   bool
		wantTarget bool
	}{
		{name: "failure_limit_zero", isError: true, limit: 0, wantStop: true},
		{name: "failure_limit_one", isError: true, limit: 1, wantTarget: true},
		{name: "success_limit_zero", isError: false, limit: 0, wantTarget: true},
	} {
		t.Run(tc.name, func(t *testing.T) {
			reached := false
			var observed *message.FunctionResultContent
			provider := targetProjectionProvider("call-1", &reached, &observed)
			a := agent.New(
				agent.ProviderConfig{ProviderName: "target-projection", Run: provider},
				agent.Config{
					Middlewares: []agent.Middleware{toolautocall.New(toolautocall.Config{
						MaximumConsecutiveErrorsPerRequest: &tc.limit,
					})},
					Tools: []tool.Tool{targetProjectionMCPTool(t, tc.isError)},
				},
			)
			_, err := a.RunText(context.Background(), "publish").Collect()
			if (err != nil) != tc.wantStop {
				t.Fatalf("RunText error=%v, want stop=%v", err, tc.wantStop)
			}
			if reached == tc.wantStop {
				t.Fatalf("second provider turn=%v, want stop=%v", reached, tc.wantStop)
			}
			if tc.wantTarget {
				if observed == nil || observed.CallID != "call-1" {
					t.Fatalf("target=%#v, want call-1", observed)
				}
				if (observed.Error != nil) != tc.isError {
					t.Fatalf("target error=%v, source IsError=%v", observed.Error, tc.isError)
				}
				if tc.isError {
					contents, ok := observed.Result.([]message.Content)
					if !ok || len(contents) != 1 {
						t.Fatalf("target result=%T, want preserved content", observed.Result)
					}
					raw, ok := contents[0].Header().RawRepresentation.(*mcp.CallToolResult)
					if !ok || raw == nil || !raw.IsError {
						t.Fatalf("target raw representation=%T", contents[0].Header().RawRepresentation)
					}
				}
			}
			t.Logf("source_is_error=%v limit=%d stopped=%v second_turn=%v target_error=%v", tc.isError, tc.limit, tc.wantStop, reached, observed != nil && observed.Error != nil)
		})
	}
}

func TestTargetProjectionAcrossBudgets(t *testing.T) {
	for _, limit := range []int{0, 1, 3} {
		t.Run(fmt.Sprintf("limit_%d", limit), func(t *testing.T) {
			failures := make([]bool, limit+2)
			for i := range failures {
				failures[i] = true
			}
			attempts := 0
			builder := agenttest.NewResponseBuilder()
			for i := range failures {
				if i > 0 {
					builder.NewTurn()
				}
				builder.AddFunctionCall(fmt.Sprintf("call-%d", i+1), "publish", `{}`)
			}
			finalTurnReached := false
			builder.NewTurn(func(context.Context, []*message.Message, ...agent.Option) {
				finalTurnReached = true
			}).AddText("done")
			runner := &agenttest.Runner{Responses: builder.Build()}
			var streamErr error
			for _, err := range toolautocall.New(toolautocall.Config{
				MaximumConsecutiveErrorsPerRequest: &limit,
			}).Run(runner.Run, context.Background(), []*message.Message{message.NewText("publish")}, agent.WithTool(targetProjectionSequenceTool(t, &attempts, failures))) {
				if err != nil {
					streamErr = err
					break
				}
			}
			if streamErr == nil || finalTurnReached || attempts != limit+1 {
				t.Fatalf("limit=%d attempts=%d stream_error=%v final_turn=%v", limit, attempts, streamErr, finalTurnReached)
			}
			t.Logf("limit=%d stop_after=%d wrapper_error=nil", limit, attempts)
		})
	}
}

func TestTargetProjectionConsecutiveReset(t *testing.T) {
	limit := 1
	for _, tc := range []struct {
		name       string
		failures   []bool
		shouldStop bool
	}{
		{name: "failure_success_failure", failures: []bool{true, false, true}},
		{name: "failure_success_failure_failure", failures: []bool{true, false, true, true}, shouldStop: true},
	} {
		t.Run(tc.name, func(t *testing.T) {
			attempts := 0
			builder := agenttest.NewResponseBuilder()
			for i := range tc.failures {
				if i > 0 {
					builder.NewTurn()
				}
				builder.AddFunctionCall(fmt.Sprintf("call-%d", i+1), "publish", `{}`)
			}
			finalTurnReached := false
			builder.NewTurn(func(context.Context, []*message.Message, ...agent.Option) {
				finalTurnReached = true
			}).AddText("done")
			runner := &agenttest.Runner{Responses: builder.Build()}
			var streamErr error
			for _, err := range toolautocall.New(toolautocall.Config{
				MaximumConsecutiveErrorsPerRequest: &limit,
			}).Run(runner.Run, context.Background(), []*message.Message{message.NewText("publish")}, agent.WithTool(targetProjectionSequenceTool(t, &attempts, tc.failures))) {
				if err != nil {
					streamErr = err
					break
				}
			}
			if (streamErr != nil) != tc.shouldStop || finalTurnReached == tc.shouldStop || attempts != len(tc.failures) {
				t.Fatalf("attempts=%d stream_error=%v final_turn=%v want_stop=%v", attempts, streamErr, finalTurnReached, tc.shouldStop)
			}
			t.Logf("sequence=%v stopped=%v final_turn=%v", tc.failures, tc.shouldStop, finalTurnReached)
		})
	}
}
