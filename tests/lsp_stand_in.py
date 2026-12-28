"""A language server which answers every request with nothing and never says it is ready. Stands in for jdtls while it
is still importing: started as `jdtls`, see java_helpers.starting_jdtls()."""
import json
import sys


def main():
    read, write = sys.stdin.buffer, sys.stdout.buffer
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
            result = {"capabilities": {}} if message["method"] == "initialize" else None
            body = json.dumps({"jsonrpc": "2.0", "id": message["id"], "result": result}).encode()
            write.write(b"Content-Length: %d\r\n\r\n%s" % (len(body), body))
            write.flush()


main()
