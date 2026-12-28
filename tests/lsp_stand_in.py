"""A language server which answers every request with nothing and never says it is ready. Stands in for jdtls while it
is still importing: started as `jdtls`, see java_helpers.starting_jdtls().

With STAND_IN_COMMAND in the environment it asks the editor to run that command, as jdtls' add-ons do, and writes the
editor's answer to the file STAND_IN_ANSWER."""
import json
import os
import sys


def send(message: dict):
    body = json.dumps({"jsonrpc": "2.0", **message}).encode()
    sys.stdout.buffer.write(b"Content-Length: %d\r\n\r\n%s" % (len(body), body))
    sys.stdout.buffer.flush()


def main():
    read = sys.stdin.buffer
    command = os.environ.get("STAND_IN_COMMAND")
    while True:
        length = 0
        while (line := read.readline().strip()):
            name, _, value = line.partition(b":")
            if name.lower() == b"content-length":
                length = int(value)
        if not length:
            return

        message = json.loads(read.read(length))
        if message.get("method") == "exit":
            return
        if "id" in message and "method" in message:
            send({"id": message["id"], "result": {"capabilities": {}} if message["method"] == "initialize" else None})
        if message.get("method") == "initialized" and command:
            send({"id": "stand-in", "method": "workspace/executeClientCommand", "params": {"command": command}})
        if message.get("id") == "stand-in" and "method" not in message:
            with open(os.environ["STAND_IN_ANSWER"], "w", encoding="utf-8") as file:
                json.dump(message, file)


main()
