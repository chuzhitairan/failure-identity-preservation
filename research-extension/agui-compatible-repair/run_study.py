"""Bounded candidate-repair validation using native MAF code and consumer."""
from __future__ import annotations

import argparse
from contextlib import redirect_stdout, redirect_stderr
import difflib
import hashlib
import importlib.metadata
import inspect
import io
import json
from pathlib import Path
import subprocess
import sys
import types

MAF = "2c49f50cf08ebb6c1687146336f039051f159333"
AGUI = "54c155826620892610d6f9cc0d697d0c6f70ae7c"
ADAPTER = "python/packages/ag-ui/agent_framework_ag_ui/_message_adapters.py"
TS_ROOT = "sdks/typescript/packages/core/"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def git(repo, *args):
    return subprocess.check_output(["git", "-c", f"safe.directory={repo.resolve().as_posix()}", "-C", str(repo), *args])


def replace_once(text, before, after):
    if text.count(before) != 1:
        raise ValueError(f"Patch anchor not unique: {before}")
    return text.replace(before, after, 1)


def edits(source, outbound=False, inbound=False, historical=False):
    if outbound:
        anchor = '                        "toolCallId": fr.call_id,\n'
        line = ('                        "error": fr.exception,\n' if historical else
                '                        **({"error": fr.exception} if fr.exception is not None else {}),\n')
        source = replace_once(source, anchor, anchor + line)
    if inbound:
        source = replace_once(source,
            'contents=[Content.from_function_result(call_id=str(tool_call_id), result=func_result)],',
            'contents=[Content.from_function_result(\n'
            '                    call_id=str(tool_call_id), result=func_result, exception=msg.get("error")\n'
            '                )],')
    return source


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--maf-repo", type=Path, required=True)
    p.add_argument("--agui-repo", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    out = args.output.resolve()
    if out.exists():
        raise SystemExit("Use a new output directory; historical results must not be replaced")
    repo = args.maf_repo.resolve()
    if git(repo, "rev-parse", "HEAD").decode().strip() != MAF:
        raise RuntimeError("Wrong MAF checkout")
    package_paths = ["python/packages/" + name for name in ("core", "ag-ui", "bedrock")]
    if git(repo, "status", "--porcelain", "--", *package_paths).strip():
        raise RuntimeError("Working package differs from pin")
    sys.path[:0] = [str(repo / path) for path in package_paths]
    from agent_framework import Content, Message
    from agent_framework_ag_ui import _message_adapters as original
    from agent_framework_bedrock import BedrockChatClient

    loaded = []
    for obj in (Content, original, BedrockChatClient):
        path = Path(inspect.getfile(obj)).resolve()
        rel = path.relative_to(repo).as_posix()
        raw = git(repo, "show", f"{MAF}:{rel}")
        if path.read_text(encoding="utf-8") != raw.decode().replace("\r\n", "\n"):
            raise RuntimeError(f"Loaded source mismatch: {rel}")
        loaded.append({"path": rel, "pinned_sha256": sha(raw), "loaded_sha256": sha(path.read_bytes())})
    source = git(repo, "show", f"{MAF}:{ADAPTER}").decode().replace("\r\n", "\n")
    out.mkdir(parents=True)
    source_dir = out / "pinned"
    source_dir.mkdir()
    for name in ("types.ts", "metadata.ts"):
        (source_dir / name).write_bytes(git(args.agui_repo, "show", f"{AGUI}:{TS_ROOT}src/{name}"))
    (source_dir / "package.json").write_bytes(git(args.agui_repo, "show", f"{AGUI}:{TS_ROOT}package.json"))
    (source_dir / "_message_adapters.py").write_text(source, encoding="utf-8")

    modules = {"original": original}
    variants = (("outbound", True, False, False), ("inbound", False, True, False),
                ("candidate", True, True, False), ("historical", True, True, True))
    for label, outbound, inbound, historical in variants:
        code = edits(source, outbound, inbound, historical)
        module = types.ModuleType(original.__name__ + "_" + label)
        module.__package__ = original.__package__
        module.__file__ = str(out / (label + "_message_adapters.py"))
        Path(module.__file__).write_text(code, encoding="utf-8")
        exec(compile(code, module.__file__, "exec"), module.__dict__)
        modules[label] = module
    patch = "".join(difflib.unified_diff(source.splitlines(keepends=True),
                                        edits(source, True, True).splitlines(keepends=True),
                                        fromfile="a/" + ADAPTER, tofile="b/" + ADAPTER))
    (out / "candidate.patch").write_text(patch, encoding="utf-8")

    consumer = object.__new__(BedrockChatClient)

    def observe(module, messages):
        before = [msg.to_dict() for msg in messages]
        wire = module.agent_framework_messages_to_agui(messages)
        after = [msg.to_dict() for msg in messages]
        if before != after:
            raise AssertionError("Outbound mutated input")
        restored = module.agui_messages_to_agent_framework(wire)
        states = []
        for message in restored:
            for content in message.contents:
                block = consumer._convert_content_to_bedrock_block(content)
                states.append({"call_id": content.call_id, "exception": content.exception,
                               "result": content.result, "bedrock": block})
        return {"wire": wire, "states": states, "input_unchanged": True}

    rows = []
    for error_name, error in (("none", None), ("empty", ""), ("text", "permission denied"), ("unicode", "权限不足")):
        for text_name, text in (("empty", ""), ("words", "error failed permission denied")):
            message = Message(role="tool", message_id="m-1", contents=[
                Content.from_function_result(call_id="call-1", result=text, exception=error)])
            observations = {label: observe(module, [message]) for label, module in modules.items()}
            good = observations["candidate"]
            state = good["states"][0]
            # The native Bedrock encoder tests truthiness, not presence. Keep
            # this independent observation: empty error is preserved by the
            # serializers but the existing consumer still encodes success.
            expected_status = "error" if error else "success"
            assert state["exception"] == error and state["result"] == text
            assert state["bedrock"]["toolResult"]["status"] == expected_status
            assert state["call_id"] == good["wire"][0]["toolCallId"] == "call-1"
            assert ("error" in good["wire"][0]) == (error is not None)
            if error is None:
                assert observations["original"] == good
            rows.append({"id": error_name + "-" + text_name, "source_exception": error,
                         "source_result": text, "observations": observations,
                         "candidate_preserves_exception": state["exception"] == error,
                         "candidate_bedrock_matches_error_presence":
                             (state["bedrock"]["toolResult"]["status"] == ("error" if error is not None else "success"))})

    mixed_errors = ["permission denied", None, "", None]
    mixed_message = Message(role="tool", message_id="mixed", contents=[
        Content.from_function_result(call_id=f"call-{i}", result="same payload", exception=e)
        for i, e in enumerate(mixed_errors)])
    mixed = observe(modules["candidate"], [mixed_message])
    assert [s["exception"] for s in mixed["states"]] == mixed_errors
    assert len({w["id"] for w in mixed["wire"]}) == 4
    assert [s["bedrock"]["toolResult"]["status"] for s in mixed["states"]] == ["error", "success", "success", "success"]

    passthrough = []
    for wire in ({"id": "a", "role": "tool", "toolCallId": "a", "content": "ok"},
                 {"id": "b", "role": "tool", "toolCallId": "b", "content": "failed", "error": "denied"}):
        before = dict(wire)
        old = original.agent_framework_messages_to_agui([wire])
        new = modules["candidate"].agent_framework_messages_to_agui([wire])
        assert old == new == [before] and wire == before
        passthrough.append({"wire": wire, "unchanged": True})

    receipt = {"maf_revision": MAF, "agui_revision": AGUI, "loaded_sources": loaded,
               "tool_sha256": sha(Path(__file__).read_bytes()),
               "plan_sha256": sha(Path(__file__).with_name("PLAN.md").read_bytes()),
               "python": sys.version,
               "distributions": sorted((d.metadata["Name"], d.version) for d in importlib.metadata.distributions()),
               "cells": rows, "mixed": mixed, "passthrough": passthrough,
               "counts": {"source_cells": 8, "conditions_per_cell": 5, "mixed_batches": 1,
                          "mixed_results": 4, "passthrough_cases": 2},
               "claim": "Bounded experimental patch compatibility, no production-safety or acceptance claim."}
    (out / "native.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt["counts"]))


if __name__ == "__main__":
    main()
