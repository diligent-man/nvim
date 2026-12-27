# Tests and design rules

[Back to the README](README.md)

## Overview

- **Scope:** [test_java_server.py](../../../tests/test_java_server.py), [java_helpers.py](../../../tests/java_helpers.py), the changes of [test_hostile_java.py](../../../tests/test_hostile_java.py) and [test_lsp.py](../../../tests/test_lsp.py), the plan's ticks, and the OOP/SOLID rules for the new classes.

**Holding:** every test named for Task 3 exists and passes (`test_java_server`: 9 passed). `Readiness`, `Preflight`, `ServerConfig` and `JdtServer` declare `---@class`, take their collaborators in `new`, only store there and require no class or plugin.

## Findings Summary

| ID | Severity | Status | Problem |
|---|---|---|---|
| [DES-1](#des-1) | 🟡 Low | NEW | `ServerConfig` also shows status messages and reports exits |
| [TST-5](#tst-5) | 🟡 Low | NEW | Five deliberate breaks of Task 3 leave the server tests green |

<a id="des-1"></a>
### DES-1: three jobs in `ServerConfig`

- **Severity:** 🟡 Low
- **Categories:** 9 Design
- **Status:** NEW
- **Location:** [ServerConfig.lua:81-104](../../../lua/plugins/java/ServerConfig.lua)

**Evidence.** Read.

**Problem.** The design rules (a requirement of the user) say one job per class and collaborators passed to `new`. The class builds the config, draws the status line (`nvim_echo`) and words the exit report (`vim.notify`). `Container` has a `notify` which `Preflight` gets and this class does not, so the exit message also lacks the `[java]` prefix.

**Impact.** The messages cannot be tested with a fake, and a change of wording edits the config class.

**Recommendation.** A small class with `status(result)` and `stopped(code, log)`, given `notify`, passed to `ServerConfig`. It also gives [CFG-1](platform-config.md#cfg-1) the safe status handler to register.

<a id="tst-5"></a>
### TST-5: behaviour of Task 3 without a test

- **Severity:** 🟡 Low
- **Categories:** 11 Testing
- **Status:** NEW
- **Location:** [test_java_server.py:58-73](../../../tests/test_java_server.py), [test_java_server.py:211](../../../tests/test_java_server.py)

**Evidence.** Temporary mutation runs in copies of the repository; `test_java_server.py` gave 9 passed each time.

| Change | What no test sees |
|---|---|
| no `nvim_buf_call` in `JdtServer:start` | the buffer nvim-jdtls writes |
| `Readiness` no longer hands the status on | the server's progress disappears |
| exit status 143 reported too | the ruling about a stopped server |
| no `buftype` or URI guard | scratch Java buffers |
| `enable = false` ignored, so Neovim starts jdtls too | a second client: with the root equal to the `.git` folder, `vim.lsp.start` reuses the one client |

Also untested: a new file, two projects, `:LspRestart`, a real second editor.

**Impact.** The findings of this review passed a green suite, and the last row could return unseen.

**Recommendation.** With the fixes, add: a nested project (`.git` above the `pom.xml`) for the one-client test, two projects, a new file, `:LspRestart`, and class tests of `Readiness` and of the exit report with fakes.
