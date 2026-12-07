// Copyright (c) Microsoft. All rights reserved.

package toolautocall_test

import (
	"context"
	"encoding/json"
	"fmt"
	"iter"
	"os"
	"testing"

	"github.com/microsoft/agent-framework-go/agent"
	"github.com/microsoft/agent-framework-go/agent/harness/toolautocall"
	"github.com/microsoft/agent-framework-go/message"
	"github.com/microsoft/agent-framework-go/tool"
	"github.com/microsoft/agent-framework-go/tool/mcptool"
	"github.com/modelcontextprotocol/go-sdk/mcp"
)

type systematicMatrix struct {
	MAFGo []struct {
		CellID                 string `json:"cell_id"`
		Sequence               string `json:"sequence"`
		Threshold              int    `json:"threshold"`
		ExpectedBaselineStop   *int   `json:"expected_baseline_stop"`
		ExpectedIntervenedStop *int   `json:"expected_intervened_stop"`
	} `json:"maf_go"`
}

func matrixMCPTool(t *testing.T, attempts *int, sequence string) tool.FuncTool {
	t.Helper()
	ctx := context.Background()
	server := mcp.NewServer(&mcp.Implementation{Name: "systematic-validation", Version: "1"}, nil)
	server.AddTool(&mcp.Tool{Name: "probe", InputSchema: map[string]any{"type": "object"}},
		func(context.Context, *mcp.CallToolRequest) (*mcp.CallToolResult, error) {
			index := *attempts
			(*attempts)++
			failed := sequence[index] == 'F'
			text := "success completed"
			if failed {
				text = "permission denied"
			}
			return &mcp.CallToolResult{Content: []mcp.Content{&mcp.TextContent{Text: text}}, IsError: failed}, nil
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

func matrixProvider(sequence string, callIndex *int, finalReached *bool) agent.RunFunc {
	return func(_ context.Context, _ []*message.Message, _ ...agent.Option) iter.Seq2[*agent.ResponseUpdate, error] {
		return func(yield func(*agent.ResponseUpdate, error) bool) {
			if *callIndex >= len(sequence) {
				*finalReached = true
				yield(&agent.ResponseUpdate{Contents: message.Contents{&message.TextContent{Text: "done"}}}, nil)
				return
			}
			*callIndex++
			yield(&agent.ResponseUpdate{Contents: message.Contents{
				&message.FunctionCallContent{CallID: fmt.Sprintf("call-%d", *callIndex), Name: "probe", Arguments: `{}`},
			}}, nil)
		}
	}
}

func TestSystematicFailureSequences(t *testing.T) {
	matrixPath := os.Getenv("FAILURE_MATRIX_JSON")
	if matrixPath == "" {
		t.Fatal("FAILURE_MATRIX_JSON is required")
	}
	data, err := os.ReadFile(matrixPath)
	if err != nil {
		t.Fatal(err)
	}
	var matrix systematicMatrix
	if err := json.Unmarshal(data, &matrix); err != nil {
		t.Fatal(err)
	}
	intervened := os.Getenv("EXPECT_PATCHED") == "1"
	for _, cell := range matrix.MAFGo {
		cell := cell
		t.Run(cell.CellID, func(t *testing.T) {
			toolAttempts := 0
			providerCalls := 0
			finalReached := false
			threshold := cell.Threshold
			runner := matrixProvider(cell.Sequence, &providerCalls, &finalReached)
			var streamErr error
			for _, err := range toolautocall.New(toolautocall.Config{
				MaximumConsecutiveErrorsPerRequest: &threshold,
			}).Run(runner, context.Background(), []*message.Message{message.NewText("probe")}, agent.WithTool(matrixMCPTool(t, &toolAttempts, cell.Sequence))) {
				if err != nil {
					streamErr = err
					break
				}
			}
			var expectedStop *int
			if intervened {
				expectedStop = cell.ExpectedIntervenedStop
			} else {
				expectedStop = cell.ExpectedBaselineStop
			}
			observedStop := 0
			if streamErr != nil {
				observedStop = toolAttempts
			}
			if expectedStop == nil {
				if streamErr != nil || !finalReached || toolAttempts != len(cell.Sequence) {
					t.Fatalf("no-stop mismatch err=%v final=%v attempts=%d", streamErr, finalReached, toolAttempts)
				}
			} else if streamErr == nil || finalReached || observedStop != *expectedStop {
				t.Fatalf("stop mismatch expected=%d observed=%d err=%v final=%v", *expectedStop, observedStop, streamErr, finalReached)
			}
			t.Logf("MATRIX_RESULT cell=%s sequence=%s threshold=%d intervened=%v observed_stop=%d final=%v", cell.CellID, cell.Sequence, cell.Threshold, intervened, observedStop, finalReached)
		})
	}
}
