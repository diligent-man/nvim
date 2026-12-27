[Back to the review](README.md)

# Tests and design rules

## Overview

**Scope.** [test_java_project.py](../../../tests/test_java_project.py) and the user's design rules on the three classes.

**Design rules.** `BuildTool`, `ProjectRoot` and `Workspace` each have one job, follow the form of `AcpInstaller` (`---@class`, `__index`, `new(deps)`, `return { X = X }`, file named after the class), only store in their constructors, require nothing and do not inherit. Remarks: [ROOT-4](project-location.md#root-4), [BLD-1](build-tool.md#bld-1).

**Plan tests.** All eight tests of the Task 1 table exist under the planned names, assert what the table says, and pass in a fresh run (`test_java_project: 8 passed, 0 failed`). They build the classes with their own data, and drive the real editor.

## Findings Summary

| ID | Severity | Status | Problem |
|---|---|---|---|
| [TST-1](#tst-1) | 🟡 Low | NEW | The "no class requires another" test only finds `require(` |

<a id="tst-1"></a>
## TST-1: the design rule test can be passed by breaking the rule

- **Severity:** 🟡 Low
- **Categories:** 11 Testing, 9 Design
- **Status:** NEW
- **Location:** [test_java_project.py:142-146](../../../tests/test_java_project.py)

**Evidence.** The predicate is `"require(" in text`. For the text `local Workspace = require "plugins.java.Workspace".Workspace` followed by `pcall(require, "lazy")` it evaluates to `False`. Both lines break the rule. `os.listdir` also leaves out subfolders of `lua/plugins/java/` (there is none today).

**Problem.** The test is the only automatic guard of the user's dependency rule for the classes still to come. The plan words it as "contains `require(`", so the test follows the plan.

**Impact.** A wired class can pass Tasks 2 to 7 unnoticed. No current class is wired.

**Recommendation.** Search for the word (`re.search(r"\brequire\b", line)`) in lines with the `--` comment cut off, and walk the folder with `os.walk`.
