package toolautocall

import (
	"context"
	"encoding/json"
	"fmt"
	"iter"
	"os"
	"testing"

	"github.com/microsoft/agent-framework-go/agent"
	"github.com/microsoft/agent-framework-go/message"
	"github.com/microsoft/agent-framework-go/tool"
	"github.com/microsoft/agent-framework-go/tool/mcptool"
	"github.com/modelcontextprotocol/go-sdk/mcp"
)

type traceMatrix struct {
	MAFGo []struct {
		CellID                 string `json:"cell_id"`
		Sequence               string `json:"sequence"`
		Threshold              int    `json:"threshold"`
		ExpectedBaselineStop   *int   `json:"expected_baseline_stop"`
		ExpectedIntervenedStop *int   `json:"expected_intervened_stop"`
	} `json:"maf_go"`
}

type tracedStep struct {
	CallIndex      int    `json:"call_index"`
	Symbol         string `json:"symbol"`
	ErrCountBefore int    `json:"err_count_before"`
	ErrCountAfter  int    `json:"err_count_after"`
	HostErrPresent bool   `json:"host_error_present"`
	Stopped        bool   `json:"stopped"`
	StopPath       string `json:"stop_path"`
}

type tracedCell struct {
	CellID            string       `json:"cell_id"`
	Sequence          string       `json:"sequence"`
	Threshold         int          `json:"threshold"`
	Variant           string       `json:"variant"`
	ObservedStop      int          `json:"observed_stop"`
	FinalReached      bool         `json:"final_reached"`
	FinalErrCount     int          `json:"final_err_count"`
	CounterSequence   []int        `json:"counter_sequence"`
	Steps             []tracedStep `json:"steps"`
}

type traceOutput struct {
	Variant string       `json:"variant"`
	Cells   []tracedCell `json:"cells"`
}

func traceMCPTool(t *testing.T, attempts *int, sequence string) tool.FuncTool {
	t.Helper()
	ctx := context.Background()
	server := mcp.NewServer(&mcp.Implementation{Name: "counter-trace", Version: "1"}, nil)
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

func traceProvider(sequence string, callIndex *int, finalReached *bool) agent.RunFunc {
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

func TestNativeConsecutiveErrorCounterTraces(t *testing.T) {
	matrixPath := os.Getenv("FAILURE_MATRIX_JSON")
	if matrixPath == "" {
		t.Fatal("FAILURE_MATRIX_JSON is required")
	}
	outPath := os.Getenv("COUNTER_TRACE_OUT")
	if outPath == "" {
		t.Fatal("COUNTER_TRACE_OUT is required")
	}
	variant := os.Getenv("TRACE_VARIANT")
	if variant == "" {
		t.Fatal("TRACE_VARIANT is required")
	}

	data, err := os.ReadFile(matrixPath)
	if err != nil {
		t.Fatal(err)
	}
	var matrix traceMatrix
	if err := json.Unmarshal(data, &matrix); err != nil {
		t.Fatal(err)
	}

	intervened := variant != "original"
	output := traceOutput{
		Variant: variant,
		Cells:   make([]tracedCell, 0, len(matrix.MAFGo)),
	}

	for _, cell := range matrix.MAFGo {
		cell := cell
		t.Run(cell.CellID, func(t *testing.T) {
			toolAttempts := 0
			providerCalls := 0
			finalReached := false
			threshold := cell.Threshold
			steps := make([]tracedStep, 0, len(cell.Sequence))
			counters := make([]int, 0, len(cell.Sequence))

			consecutiveErrorTraceHook = func(ev consecutiveErrorTraceEvent) {
				idx := len(steps) + 1
				steps = append(steps, tracedStep{
					CallIndex:      idx,
					Symbol:         string(cell.Sequence[idx-1]),
					ErrCountBefore: ev.ErrCountBefore,
					ErrCountAfter:  ev.ErrCountAfter,
					HostErrPresent: ev.HostErrPresent,
					Stopped:        ev.Stopped,
					StopPath:       ev.StopPath,
				})
				counters = append(counters, ev.ErrCountAfter)
			}
			defer func() { consecutiveErrorTraceHook = nil }()

			runner := traceProvider(cell.Sequence, &providerCalls, &finalReached)
			var streamErr error
			for _, err := range New(Config{
				MaximumConsecutiveErrorsPerRequest: &threshold,
			}).Run(runner, context.Background(), []*message.Message{message.NewText("probe")}, agent.WithTool(traceMCPTool(t, &toolAttempts, cell.Sequence))) {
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
			if len(steps) != toolAttempts {
				t.Fatalf("trace step count=%d attempts=%d", len(steps), toolAttempts)
			}

			finalErrCount := 0
			if len(counters) > 0 {
				finalErrCount = counters[len(counters)-1]
			}
			output.Cells = append(output.Cells, tracedCell{
				CellID:          cell.CellID,
				Sequence:        cell.Sequence,
				Threshold:       cell.Threshold,
				Variant:         variant,
				ObservedStop:    observedStop,
				FinalReached:    finalReached,
				FinalErrCount:   finalErrCount,
				CounterSequence: counters,
				Steps:           steps,
			})
			t.Logf("COUNTER_TRACE variant=%s cell=%s seq=%s limit=%d stop=%d final=%v counters=%v",
				variant, cell.CellID, cell.Sequence, cell.Threshold, observedStop, finalReached, counters)
		})
	}

	encoded, err := json.MarshalIndent(output, "", "  ")
	if err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(outPath, append(encoded, '\n'), 0644); err != nil {
		t.Fatal(err)
	}
}
