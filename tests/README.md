# Tests

```sh
python3 tests/run.py                      # every tests/test_*.py and local/*/tests/test_*.py
python3 tests/run.py tests/test_core.py   # one file (or several)
python3 tests/run.py -j 2                 # at most two files at a time (default: one per CPU)
python3 tests/run.py -t 600               # kill a file which takes longer than 600 s (default: 1200) and count it as failed
```

Files run in parallel, each in its own sandbox (a file which walks the hostile names, `test_hostile_*.py`, runs in three sandboxes, each with a third of the names, and is reported as `test_hostile_tree[1/3]`); the output of a file is printed when it is done, then the totals.
The exit code is not 0 when a test fails or a file does not get to its end.

**Never run the config or `nvim` on test files outside the sandbox**: the config writes to `HOME` on startup and on save.

| File | Role |
|---|---|
| `sandbox.sh` | Runs a command in `bwrap` with an empty `HOME`, `/run` and `/var` (no sockets of the session); the repository and the installed tools are mounted read-only, without network. |
| `run.py` | Runs each test file in its own sandbox, in parallel, and calls its `test_*` functions in order. |
| `drive.py` | Drives a real `nvim` TUI: types keys into a pseudo terminal, queries the state over `--listen`. Refuses to run outside the sandbox. |
| `hostile.py` | The hostile names (`SHAPES`: file and folder names which an Ex command, `expand()` or a shell would run, also with the modifiers of `%`, `#` and `<cfile>`) and helpers shared by the `test_hostile_*.py` files. A new route walks every shape; use `without(chars)` only for a feature which can't carry such a name for a reason of its own, and say why. `BREAK` is the name with a line break (`test_line_breaks*.py`). |
| `pre-push` | A git hook which runs the suite before a push (see below). |
| `stand_in_agent.py` | A stand-in for the chat agent program (`test_hostile_agent.py`). |
| `test_*.py` | The tests. Those of a plugin which is part of the repository are in `local/<plugin>/tests`, and import `drive` and `hostile` from here. |

Needs `bwrap`, `python3`, `git`, and the plugins and Mason packages already installed (nothing is downloaded). The Java tests also need jdtls in `~/App` (`scripts/install_jdtls.sh`), a JDK in `/usr/lib/jvm` and Lombok and a few other jars in `~/.m2/repository`; `local/javaide.nvim/tests/java_helpers.py` names a jar which is missing.

## Before a push

The suite runs only when someone starts it. To have git run it before every push, enable the hook once, in the root of
the clone (it is not enabled by cloning):

```sh
ln -s ../../tests/pre-push .git/hooks/pre-push
```

A push then waits for the whole run and stops when a test fails; `git push --no-verify` skips the check once, and
`rm .git/hooks/pre-push` turns it off.

## Writing a test

```python
from drive import Nvim, workdir, write

def test_something():
    folder = workdir("something")                 # under $HOME/work, not /tmp ('backupskip')
    write(f"{folder}/f.txt", "alpha\n")

    with Nvim("f.txt", cwd=folder) as nvim:       # waits for startup, then `settle` seconds
        nvim.send("dd")                           # keys, as typed
        assert nvim.lua("return vim.api.nvim_buf_get_lines(0, 0, -1, false)") == [""]
```

- Send `drive.ESC` on its own: followed at once by another key it is read as `<A-key>`.
- A `-- More --` or hit-enter prompt blocks `expr()` / `lua()`: close it first (`vim.o.more = false`, then `<CR>` or Esc).
- Tests of one file share the sandbox (backups, state), so look only at what the test itself made.
