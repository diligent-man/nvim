[Back to the README](README.md)

# Tests and design rules

## Overview

**Scope.** [test_java_debug.py](../../../tests/test_java_debug.py), [lsp_stand_in.py](../../../tests/lsp_stand_in.py), [java_helpers.py](../../../tests/java_helpers.py), the changes of [test_java_server.py](../../../tests/test_java_server.py), and the design rules of the plan for the two new classes. Line numbers are those of `ec437ce`.

**Design rules.** `JavaRunner` and `DebugSession` have one job each, get their collaborators through `new`, require no plugin and no other class of the folder, and are wired in `Container.lua`. Plugin modules come as functions, so they stay lazy. The one exception is [DES-2](#des-2).

**Tests.** The real-server tests use marker files as proof that code ran, which is a sound check. `tests/README.md` rules are followed: everything runs in the sandbox.

## Findings summary

| ID | Severity | Problem |
|---|---|---|
| [TST-8](#tst-8) | 🟡 Low | The test helper leaves insert mode before each key, and no test looks for the output window |
| [TST-9](#tst-9) | 🟡 Low | `di`, `do`, `dB` and `jD` have no test |
| [TST-10](#tst-10) | 🟡 Low | `test_nothing_to_run` waits a fixed 10 s and failed in the full suite |
| [DES-2](#des-2) | 🟡 Low | `DebugSession` takes `notify` and never uses it |

<a id="tst-8"></a>
## TST-8: the tests step around the two worst faults

- **Severity:** 🟡 Low
- **Categories:** 11 Testing
- **Status:** NEW
- **Location:** [test_java_debug.py:48-51](../../../tests/test_java_debug.py), [test_java_debug.py:71-78](../../../tests/test_java_debug.py)

`press_at` runs `stopinsert` before every key, so all tests pass with [RUN-1](run-and-test.md#run-1). `test_run_main` checks the marker file only, so it passes with [RUN-2](run-and-test.md#run-2).

**Recommendation.** Send the keys of a debug session without `stopinsert`, assert the mode after a launch, and assert that a window shows the output after `jr`.

<a id="tst-9"></a>
## TST-9: four keys have no test

- **Severity:** 🟡 Low
- **Categories:** 11 Testing
- **Status:** NEW
- **Location:** [JavaKeymaps.lua:75](../../../lua/plugins/java/JavaKeymaps.lua)

By reading: no test in `tests/test_java_*.py` sends ` di`, ` do`, ` dB` or ` jD`, or calls `step_into`, `step_out` or `conditional_breakpoint`. Swapping `di` and `do`, or an empty `dB`, would pass. No mutant was run.

**Recommendation.** A class test of `DebugSession` with fakes, as `test_editor_calls_the_right_action` does for `Editor`.

<a id="tst-10"></a>
## TST-10: a fixed wait in `test_nothing_to_run`

- **Severity:** 🟡 Low
- **Categories:** 11 Testing
- **Status:** NEW
- **Location:** [test_java_debug.py:151-160](../../../tests/test_java_debug.py)

In the full suite the assertion `"No main class found" in nvim.messages()` failed, with no message at all. The file alone, run again: 7 of 7 passed. The machine was loaded both times. The lookup of a first `jr` alone takes about 9 s on such a load ([RUN-5](run-and-test.md#run-5)), against a wait of 10 s.

**Recommendation.** `wait_for` the message with a limit of 60 s.

<a id="des-2"></a>
## DES-2: an unused collaborator

- **Severity:** 🟡 Low
- **Categories:** 9 Design
- **Status:** NEW
- **Location:** [DebugSession.lua:26](../../../lua/plugins/java/DebugSession.lua), [Container.lua:137-145](../../../lua/plugins/java/Container.lua)

The rule of the plan: "A constructor takes only what its methods call." No method of `DebugSession` calls `self.notify`. The plan's table of classes lists it too. Either use it ([DBG-1](debug-session.md#dbg-1)) or drop it from the class, the container and the table.
