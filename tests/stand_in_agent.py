#!/usr/bin/python3
"""A stand-in for the chat agent program (claude-agent-acp): it speaks just enough of the protocol to ask for an
edit of a file whose path the test chooses. No model, no network.

STAND_IN_SCENARIO names a JSON file: {"path": ..., "given": "content" | "rawInput" | "locations", "log": ...}.
The answer to the permission question is appended to the log file.
"""
import json
import os
import sys

with open(os.environ["STAND_IN_SCENARIO"]) as file:
    scenario = json.load(file)

prompt_id = None
PERMISSION_ID = 1000


def send(message: dict):
    sys.stdout.write(json.dumps({"jsonrpc": "2.0", **message}) + "\n")
    sys.stdout.flush()


def update(tool_call: dict):
    send({"method": "session/update", "params": {"sessionId": "stand-in", "update": tool_call}})


def edit_call() -> dict:
    path, given = scenario["path"], scenario["given"]
    call = {"toolCallId": "edit-1", "kind": "edit", "status": "pending", "title": "Write a file"}
    if given == "content":
        call["content"] = [{"type": "diff", "path": path, "oldText": None, "newText": "new line\n"}]
    else:
        call["rawInput"] = {"new_string": "new line\n", "old_string": ""}
        if given == "rawInput":
            call["rawInput"]["file_path"] = path
        else:
            call["locations"] = [{"path": path}]
    return call


for line in sys.stdin:
    message = json.loads(line)
    method, ident = message.get("method"), message.get("id")

    if method == "initialize":
        send({"id": ident, "result": {"protocolVersion": 1, "agentCapabilities": {}, "authMethods": []}})
    elif method == "session/new":
        send({"id": ident, "result": {"sessionId": "stand-in"}})
    elif method == "session/prompt":
        prompt_id = ident
        update({"sessionUpdate": "tool_call", **edit_call()})
        send({"id": PERMISSION_ID, "method": "session/request_permission", "params": {
            "sessionId": "stand-in", "toolCall": edit_call(), "options": [
                {"optionId": "allow_once", "name": "Allow", "kind": "allow_once"},
                {"optionId": "reject_once", "name": "Reject", "kind": "reject_once"},
            ]}})
    elif ident == PERMISSION_ID:
        with open(scenario["log"], "a") as log:
            log.write(json.dumps(message.get("result")) + "\n")
        update({"sessionUpdate": "tool_call_update", "toolCallId": "edit-1", "status": "completed"})
        send({"id": prompt_id, "result": {"stopReason": "end_turn"}})
    elif ident is not None and method:
        send({"id": ident, "result": {}})
