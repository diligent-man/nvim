# Tests and design rules

[Back to the README](README.md)

## Overview

- **Scope:** [test_java_project.py](../../../tests/test_java_project.py), [test_hostile_java.py](../../../tests/test_hostile_java.py), the plan's ticks, and the OOP/SOLID rules for the three new classes.

**Design rules, checked by reading and by `test_classes_are_not_wired_to_each_other`:** each class has one job, takes its collaborators in `new`, only stores there, requires no class or plugin, declares `---@class` and returns `{ Name = Name }`. `MasonBundle` states the `BundleProvider` contract (but see [MAS-1](mason-bundle.md#mas-1)).

**Plan:** all tests of the Task 2 table exist and pass. [TST-2](../../sprint1/v2/README.md#tst-2) is fixed (the walk catches ROOT-6 when its fix is removed). [TST-3](../../sprint1/v2/README.md#tst-3) is fixed (every test named for Task 1 exists; Step 5 names four classes).

**Mutation checks which the Task 2 tests do catch:** symlinked JDKs listed, checksum not checked, headless ignored, jar listed twice.

## Findings Summary

| ID | Severity | Status | Problem |
|---|---|---|---|
| [TST-4](#tst-4) | 🟡 Low | NEW | Three behaviours of Task 2 have no test |

<a id="tst-4"></a>
### TST-4: three behaviours without a test

- **Severity:** 🟡 Low
- **Categories:** 11 Testing
- **Status:** NEW
- **Location:** [test_java_project.py:272](../../../tests/test_java_project.py) (JDKs), [test_java_project.py:323](../../../tests/test_java_project.py) (Lombok)

**Evidence.** Temporary mutation runs; in each case the tests named stayed green.

| Change to the code | Tests run |
|---|---|
| `JdkCatalog:major_of` without the `1.x` branch | `test_jdks_and_runtimes` |
| `Lombok:jar` takes the downloaded jar before Maven's | the four tests of jar and download |
| `Lombok:spawn` without `pcall` | both download tests |

**Problem.** A Java 8 `release` file which says `1.8.0_392` (the fake JDK 8 has none), the order of Maven's jar and the downloaded one, and a missing `curl` are untested.

**Impact.** A later change could turn a JDK 8 into "Java 1", keep an old downloaded Lombok, or raise when `curl` is absent, with a green suite.

**Recommendation.** Add a JDK whose folder has no version and whose `release` says `1.8.0_392`; a case with both jars; a download with a `PATH` without `curl`.
