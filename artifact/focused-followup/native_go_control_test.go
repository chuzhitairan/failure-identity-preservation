package toolautocall_test

import (
    "context"
    "errors"
    "fmt"
    "testing"

    "github.com/microsoft/agent-framework-go/agent"
    "github.com/microsoft/agent-framework-go/agent/harness/toolautocall"
    "github.com/microsoft/agent-framework-go/internal/agenttest"
    "github.com/microsoft/agent-framework-go/message"
    "github.com/microsoft/agent-framework-go/tool/functool"
)

func TestFocusedNativeControl(t *testing.T) {
    for _, failed := range []bool{true, false} {
        for _, limit := range []int{0, 1} {
            t.Run(fmt.Sprintf("failed_%v_limit_%d", failed, limit), func(t *testing.T) {
                native := functool.MustNew(functool.Config{Name: "probe"}, func(context.Context, struct{}) (string, error) {
                    if failed { return "", errors.New("permission denied") }
                    return "permission denied", nil
                })
                reached := false
                var observed *message.FunctionResultContent
                runner := &agenttest.Runner{Responses: agenttest.NewResponseBuilder().
                    AddFunctionCall("call-1", "probe", `{}`).
                    NewTurn(func(_ context.Context, messages []*message.Message, _ ...agent.Option) {
                        reached = true
                        for _, m := range messages {
                            for _, c := range m.Contents {
                                if frc, ok := c.(*message.FunctionResultContent); ok { observed = frc }
                            }
                        }
                    }).AddText("done").Build()}
                var streamErr error
                for _, err := range toolautocall.New(toolautocall.Config{MaximumConsecutiveErrorsPerRequest: &limit}).Run(
                    runner.Run, context.Background(), []*message.Message{message.NewText("probe")}, agent.WithTool(native)) {
                    if err != nil { streamErr = err; break }
                }
                stop := failed && limit == 0
                if (streamErr != nil) != stop || reached == stop { t.Fatalf("stop=%v reached=%v want stop=%v", streamErr, reached, stop) }
                target := "not_observed_before_stop"
                if reached {
                    if observed == nil || observed.CallID != "call-1" || (observed.Error != nil) != failed { t.Fatalf("target mismatch: %#v", observed) }
                    target = fmt.Sprintf("%v", observed.Error != nil)
                }
                t.Logf("FOCUSED_CONTROL failed=%v limit=%d stopped=%v continued=%v target_error=%s", failed, limit, stop, reached, target)
            })
        }
    }
}
