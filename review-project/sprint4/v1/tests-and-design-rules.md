# Tests and design rules

[Back to the README](README.md)

## Overview

- **Scope:** the diff of [test_java_server.py](../../../tests/test_java_server.py), the plan's ticks, and the OOP and SOLID rules for the new and changed classes.

**Holding:**

- Every test which the plan names for Task 4 exists. `test_java_keys_stay_in_java_buffers` also checks each `desc`, the which-key group and a library class.
- `Editor` and `JavaKeymaps` declare `---@class`, take their one collaborator in `new`, only store there and require nothing. `Container` is still the only file which names them. `LibraryClass` got its list of servers injected (`clients`) in place of a call to `vim.lsp.get_clients`. `JavaKeymaps` knows keys, `Editor` knows nvim-jdtls: one job each. No design finding.

The one test which failed in the full run is [EDT-1](editing-keys.md#edt-1).

## Findings Summary

| ID | Severity | Status | Problem |
|---|---|---|---|
| [TST-7](#tst-7) | 🟡 Low | NEW | A reload which does nothing and two swapped extractions pass the tests of the sprint |

<a id="tst-7"></a>
### TST-7: keys without a test of what they do

- **Severity:** 🟡 Low
- **Categories:** 11 Testing
- **Status:** NEW
- **Location:** [test_java_server.py:279-345](../../../tests/test_java_server.py)

**Evidence.** Temporary mutation runs in copies, with the four editing-key tests:

| Change | Result |
|---|---|
| `Editor:reload` returns at once, and `constant` and `method` call each other's extraction | **4 passed** |
| The visual mapping passes `visual = false` | 1 failed, as it should |

**Problem.** Of the five actions, reload has no test of its effect, and `jc`, `jm`, extraction at the cursor and `gbf` on a selection are never pressed. The plan's rule that class tests use fakes would cover these in milliseconds, and `Editor` is made for it.

**Impact.** A wrong method name for `jc`, `jm` or `ju` passes a green suite.

**Recommendation.** A class test of `Editor` with a fake `jdtls` which records each call and its arguments. With the fix of [EDT-2](editing-keys.md#edt-2), a real `gbf` on a selection which checks that the other lines stay.
