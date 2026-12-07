// This exploratory probe is copied into provider/aguiprovider so it can call
// the package-private conversion functions exercised by the native adapter.
package aguiprovider

import (
	"encoding/json"
	"errors"
	"fmt"
	"testing"

	"github.com/microsoft/agent-framework-go/message"
)

func TestResearchProbeAGUIFailureCarrier(t *testing.T) {
	source := &message.Message{
		ID:   "msg-1",
		Role: message.RoleTool,
		Contents: message.Contents{&message.FunctionResultContent{
			CallID: "call-1",
			Error:  errors.New("permission denied"),
			Result: "permission denied",
		}},
	}

	converted, err := toAGUIToolMessages(source)
	if err != nil {
		t.Fatal(err)
	}
	if len(converted) != 1 {
		t.Fatalf("converted messages = %d, want 1", len(converted))
	}
	payload, err := json.Marshal(converted[0])
	if err != nil {
		t.Fatal(err)
	}

	single, ok, err := toAGUIMessage(source)
	if err != nil {
		t.Fatal(err)
	}
	if !ok {
		t.Fatal("single-message mapper rejected tool result")
	}
	singlePayload, err := json.Marshal(single)
	if err != nil {
		t.Fatal(err)
	}

	fmt.Printf("RESEARCH_PROBE multi=%s single=%s multi_error=%q single_error=%q\n",
		payload, singlePayload, converted[0].Error, single.Error)

	control := &message.Message{
		ID:   "msg-control",
		Role: message.RoleTool,
		Contents: message.Contents{&message.FunctionResultContent{
			CallID: "call-control",
			Result: "ok",
		}},
	}
	controlConverted, err := toAGUIToolMessages(control)
	if err != nil {
		t.Fatal(err)
	}
	if len(controlConverted) != 1 {
		t.Fatalf("control converted messages = %d, want 1", len(controlConverted))
	}
	controlPayload, err := json.Marshal(controlConverted[0])
	if err != nil {
		t.Fatal(err)
	}
	fmt.Printf("RESEARCH_CONTROL multi=%s error=%q\n", controlPayload, controlConverted[0].Error)
}
