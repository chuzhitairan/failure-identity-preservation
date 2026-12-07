// Copyright (c) Microsoft. All rights reserved.

package toolautocall_test

import (
	"context"
	"errors"
	"os"
	"testing"

	"github.com/microsoft/agent-framework-go/agent"
	"github.com/microsoft/agent-framework-go/agent/harness/toolautocall"
	"github.com/microsoft/agent-framework-go/internal/agenttest"
	"github.com/microsoft/agent-framework-go/message"
	"github.com/microsoft/agent-framework-go/tool"
	"github.com/microsoft/agent-framework-go/tool/functool"
	"github.com/microsoft/agent-framework-go/tool/mcptool"
	"github.com/modelcontextprotocol/go-sdk/mcp"
)

// TestHistoryGateMCPErrorBypassesAutocallErrorPolicy is a research-only
// regression stimulus for microsoft/agent-framework-go#492. It deliberately
// exercises the public MCP wrapper and the public auto-call middleware together.
func TestHistoryGateMCPErrorBypassesAutocallErrorPolicy(t *testing.T) {
	ctx := context.Background()
	server := mcp.NewServer(&mcp.Implementation{Name: "history-gate", Version: "1"}, nil)
	server.AddTool(&mcp.Tool{
		Name:        "publish",
		Description: "refuses a write",
		InputSchema: map[string]any{"type": "object"},
	}, func(context.Context, *mcp.CallToolRequest) (*mcp.CallToolResult, error) {
		return &mcp.CallToolResult{
			Content: []mcp.Content{&mcp.TextContent{Text: "insufficient_scope"}},
			IsError: true,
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
	mcpTool := tools[0].(tool.FuncTool)

	secondTurnReached := false
	runner := &agenttest.Runner{Responses: agenttest.NewResponseBuilder().
		Add(&agent.ResponseUpdate{Role: message.RoleAssistant, Contents: []message.Content{
			&message.FunctionCallContent{CallID: "call-1", Name: "publish", Arguments: `{}`},
		}}).
		NewTurn(func(_ context.Context, messages []*message.Message, _ ...agent.Option) {
			secondTurnReached = true
			if len(messages) < 3 {
				t.Fatalf("second turn received %d messages, want input + call + result", len(messages))
			}
			result, ok := messages[len(messages)-1].Contents[0].(*message.FunctionResultContent)
			if !ok {
				t.Fatalf("last content is %T, want FunctionResultContent", messages[len(messages)-1].Contents[0])
			}
			if result.Error != nil {
				t.Fatalf("MCP isError became framework error %v; reproduction no longer holds", result.Error)
			}
		}).
		AddText("published").
		Build()}

	zero := 0
	var streamErr error
	for _, err := range toolautocall.New(toolautocall.Config{
		MaximumConsecutiveErrorsPerRequest: &zero,
	}).Run(runner.Run, ctx, []*message.Message{message.NewText("publish it")}, agent.WithTool(mcpTool)) {
		if err != nil {
			streamErr = err
			break
		}
	}
	if streamErr != nil {
		t.Fatalf("MCP isError triggered host error policy: %v", streamErr)
	}
	if !secondTurnReached {
		t.Fatal("MCP isError did not reach the next model turn")
	}
}

// The control proves MaximumConsecutiveErrorsPerRequest=0 is active and would
// stop an ordinary typed Go error before the second provider turn.
func TestHistoryGateNativeErrorTriggersAutocallErrorPolicy(t *testing.T) {
	nativeError := functool.MustNew(functool.Config{Name: "publish"},
		func(context.Context, struct{}) (string, error) {
			return "", errors.New("insufficient_scope")
		})
	secondTurnReached := false
	runner := &agenttest.Runner{Responses: agenttest.NewResponseBuilder().
		Add(&agent.ResponseUpdate{Role: message.RoleAssistant, Contents: []message.Content{
			&message.FunctionCallContent{CallID: "call-1", Name: "publish", Arguments: `{}`},
		}}).
		NewTurn(func(context.Context, []*message.Message, ...agent.Option) {
			secondTurnReached = true
		}).
		AddText("published").
		Build()}

	zero := 0
	var streamErr error
	for _, err := range toolautocall.New(toolautocall.Config{
		MaximumConsecutiveErrorsPerRequest: &zero,
	}).Run(runner.Run, context.Background(), []*message.Message{message.NewText("publish it")}, agent.WithTool(nativeError)) {
		if err != nil {
			streamErr = err
			break
		}
	}
	if streamErr == nil {
		t.Fatal("native error did not trigger host error policy")
	}
	if secondTurnReached {
		t.Fatal("native error unexpectedly reached the next model turn")
	}
}

// TestHumanReviewUnknownToolBypassesAutocallErrorPolicy checks the independent
// reviewer's HMR-058 observation as a contract negative control. The documented
// default is to return a generated not-found result to the provider and continue;
// TerminateOnUnknownCalls is the separate abort policy. The optional
// counterfactual run demonstrates that setting Error changes the budget branch,
// but it is not evidence that the counterfactual is the required behavior.
func TestHumanReviewUnknownToolBypassesAutocallErrorPolicy(t *testing.T) {
	registered := functool.MustNew(functool.Config{Name: "registered"},
		func(context.Context, struct{}) (string, error) { return "ok", nil })

	secondTurnReached := false
	var observed *message.FunctionResultContent
	runner := &agenttest.Runner{Responses: agenttest.NewResponseBuilder().
		Add(&agent.ResponseUpdate{Role: message.RoleAssistant, Contents: []message.Content{
			&message.FunctionCallContent{CallID: "call-missing", Name: "missing", Arguments: `{}`},
		}}).
		NewTurn(func(_ context.Context, messages []*message.Message, _ ...agent.Option) {
			secondTurnReached = true
			if len(messages) < 3 {
				t.Fatalf("second turn received %d messages, want input + call + result", len(messages))
			}
			var ok bool
			observed, ok = messages[len(messages)-1].Contents[0].(*message.FunctionResultContent)
			if !ok {
				t.Fatalf("last content is %T, want FunctionResultContent", messages[len(messages)-1].Contents[0])
			}
		}).
		AddText("continued after unknown tool").
		Build()}

	zero := 0
	var streamErr error
	for _, err := range toolautocall.New(toolautocall.Config{
		MaximumConsecutiveErrorsPerRequest: &zero,
	}).Run(runner.Run, context.Background(), []*message.Message{message.NewText("call it")}, agent.WithTool(registered)) {
		if err != nil {
			streamErr = err
			break
		}
	}
	if os.Getenv("EXPECT_COUNTERFACTUAL_UNKNOWN_TOOL") == "1" {
		if streamErr == nil {
			t.Fatal("counterfactual not-found mapper did not trigger host error policy")
		}
		if secondTurnReached {
			t.Fatal("counterfactual not-found mapper unexpectedly reached the next provider turn")
		}
		t.Logf("counterfactual not-found result activated the error budget: %v", streamErr)
		return
	}
	if streamErr != nil {
		t.Fatalf("not-found invocation triggered host error policy: %v", streamErr)
	}
	if !secondTurnReached {
		t.Fatal("not-found invocation did not reach the next provider turn")
	}
	if observed == nil || observed.Error != nil {
		t.Fatalf("observed result error = %v, want nil reproduction", observed)
	}
	t.Logf("not-found result crossed boundary as Error=nil: %v", observed.Result)
}

// The success control proves that an ordinary MCP success still reaches the
// second provider turn under the same auto-call configuration.
func TestHistoryGateMCPSuccessReachesNextTurn(t *testing.T) {
	ctx := context.Background()
	server := mcp.NewServer(&mcp.Implementation{Name: "history-gate-control", Version: "1"}, nil)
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

	secondTurnReached := false
	runner := &agenttest.Runner{Responses: agenttest.NewResponseBuilder().
		Add(&agent.ResponseUpdate{Role: message.RoleAssistant, Contents: []message.Content{
			&message.FunctionCallContent{CallID: "call-control", Name: "read", Arguments: `{}`},
		}}).
		NewTurn(func(context.Context, []*message.Message, ...agent.Option) { secondTurnReached = true }).
		AddText("done").Build()}
	zero := 0
	for _, err := range toolautocall.New(toolautocall.Config{MaximumConsecutiveErrorsPerRequest: &zero}).Run(
		runner.Run, ctx, []*message.Message{message.NewText("read")}, agent.WithTool(tools[0].(tool.FuncTool)),
	) {
		if err != nil {
			t.Fatal(err)
		}
	}
	if !secondTurnReached {
		t.Fatal("successful MCP call did not reach the next model turn")
	}
}
