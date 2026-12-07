// This exploratory probe is copied into tool/mcptool so it can call the
// package-private framework-to-MCP result converter.
package mcptool

import (
	"errors"
	"fmt"
	"testing"

	"github.com/microsoft/agent-framework-go/message"
)

func TestResearchProbeMCPExportFailureCarrier(t *testing.T) {
	failed := functionResultToMCPCallToolResult(&message.FunctionResultContent{
		CallID: "call-1",
		Error:  errors.New("permission denied"),
		Result: "permission denied",
	})
	control := functionResultToMCPCallToolResult(&message.FunctionResultContent{
		CallID: "call-control",
		Result: "ok",
	})
	if !failed.IsError {
		t.Fatal("failed FunctionResultContent exported with IsError=false")
	}
	if control.IsError {
		t.Fatal("successful FunctionResultContent exported with IsError=true")
	}
	fmt.Printf("RESEARCH_MCP_EXPORT failed_is_error=%t failed_content_count=%d control_is_error=%t\n",
		failed.IsError, len(failed.Content), control.IsError)
}
