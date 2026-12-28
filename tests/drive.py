"""Drive a real Neovim TUI from a test: type keys into a pseudo terminal, query the state over its socket.

Only usable inside the sandbox (tests/sandbox.sh, or tests/run.py which starts it): the config writes to
HOME when it starts and when a file is saved.
"""
import fcntl
import itertools
import json
import os
import pty
import signal
import struct
import subprocess
import termios
import threading
import time

if os.environ.get("NVIM_TEST_SANDBOX") != "1":
    raise RuntimeError("refusing to start nvim outside the sandbox; use: python3 tests/run.py")

HOME = os.environ["HOME"]
WORK = os.path.join(HOME, "work")
REPO = os.path.join(HOME, ".config", "nvim")
DATA = os.path.join(HOME, ".local", "share", "nvim")
STATE = os.path.join(HOME, ".local", "state", "nvim")

ESC = "\x1b"
# What the TUI asks the terminal, and the answer of a plain dark one
TERMINAL_ANSWERS = (
    (b"\x1b]11;?", b"\x1b]11;rgb:0000/0000/0000\x1b\\"),  # background color
    (b"\x1b[5n", b"\x1b[0n"),  # device status
    (b"\x1b[6n", b"\x1b[1;1R"),  # cursor position
    (b"\x1b[c", b"\x1b[?1;2c"),  # device attributes
)
_ids = itertools.count(1)


def workdir(name: str) -> str:
    """A new empty folder under $HOME/work."""
    path = os.path.join(WORK, f"{name}-{next(_ids)}")
    os.makedirs(path)
    return path


def write(path: str, text: str) -> str:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as file:
        file.write(text)
    return path


def read(path: str) -> str:
    with open(path) as file:
        return file.read()


def git(cwd: str, *args: str) -> str:
    identity = ["-c", "user.name=tester", "-c", "user.email=tester@example.invalid"]
    return subprocess.run(["git", *identity, *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


class Nvim:
    """A Neovim TUI with the full config.

    with Nvim("file.txt", cwd=folder) as nvim:
        nvim.send(":w\\r")
        assert nvim.lua("return vim.api.nvim_buf_line_count(0)") == 1
    """

    def __init__(self, *args: str, cwd: str = None, settle: float = 5, columns: int = 160):
        self.sock = os.path.join(WORK, "run", f"s{next(_ids)}.sock")
        self.output = bytearray()
        self.status = None  # exit status once the process is reaped
        self.pid, self.fd = pty.fork()

        if self.pid == 0:
            os.chdir(cwd or WORK)
            os.execvp("nvim", ["nvim", "--listen", self.sock, *args])

        fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack("HHHH", 43, columns, 0, 0))
        threading.Thread(target=self._drain, daemon=True).start()
        self._wait_for_startup()
        time.sleep(settle)  # VeryLazy plugins and language servers

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def _drain(self):
        """Read what the TUI prints and answer the terminal queries it waits for."""
        tail = b""
        while True:
            try:
                data = os.read(self.fd, 65536)
            except OSError:
                return
            if not data:
                return
            self.output += data
            seen = tail + data
            for query, answer in TERMINAL_ANSWERS:
                for _ in range(seen.count(query) - tail.count(query)):
                    os.write(self.fd, answer)
            tail = seen[-8:]

    def _wait_for_startup(self):
        end = time.time() + 40
        while time.time() < end:
            if os.path.exists(self.sock):
                try:
                    if self.expr("v:vim_did_enter", timeout=3) == "1":
                        return
                except (RuntimeError, subprocess.TimeoutExpired):
                    pass
            time.sleep(0.2)
        raise RuntimeError(f"nvim did not start:\n{bytes(self.output[-2000:])!r}")

    def expr(self, expression: str, timeout: float = 30) -> str:
        """Evaluate a Vimscript expression. It blocks while a prompt is open."""
        result = subprocess.run(
            ["nvim", "--clean", "--server", self.sock, "--remote-expr", expression],
            capture_output=True, text=True, timeout=timeout,
        )
        if result.returncode != 0:
            raise RuntimeError(result.stderr or result.stdout)
        return (result.stdout or result.stderr).rstrip("\n")

    def lua(self, code: str, timeout: float = 30):
        """Run a Lua chunk in the editor and return what it returns (through JSON)."""
        path = os.path.join(WORK, "run", f"q{next(_ids)}.lua")
        write(path, "local result = (function()\n" + code +
              "\nend)()\nif result == nil then result = vim.NIL end\nreturn vim.json.encode(result)\n")
        return json.loads(self.expr(f"luaeval('dofile(_A)', '{path}')", timeout))

    def send(self, keys: str, wait: float = 0.5):
        """Type keys. Send ESC on its own, else the terminal reads it with the next key as <A-key>."""
        os.write(self.fd, keys.encode())
        time.sleep(wait)

    def wait_for(self, code: str, timeout: float = 30):
        """Run a Lua chunk until it returns something truthy, and return that."""
        end = time.time() + timeout
        while True:
            result = self.lua(code)
            if result:
                return result
            if time.time() > end:
                raise AssertionError(f"timed out after {timeout}s waiting for: {code}\n{self.messages()}")
            time.sleep(0.2)

    def messages(self) -> str:
        return self.expr("execute('messages')")

    def exited(self, wait: float = 5) -> bool:
        end = time.time() + wait
        while self.status is None:
            pid, status = os.waitpid(self.pid, os.WNOHANG)
            if pid:
                self.status = status
            elif time.time() > end:
                return False
            else:
                time.sleep(0.1)
        return True

    def close(self):
        if not self.exited(0):
            os.kill(self.pid, signal.SIGKILL)
            self.exited()
        os.close(self.fd)
