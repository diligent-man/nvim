[Back to the review](README.md)

# Build tools: `BuildTool`

## Overview

**Scope.** [BuildTool.lua](../../../lua/plugins/java/BuildTool.lua) and `test_build_tool_command` in [test_java_project.py](../../../tests/test_java_project.py).

**Flow.** `matches(root)` says whether the tool builds a folder; `command(root)` gives the argument list which Task 6 starts in a terminal.

**Assumptions.** Linux, as the rest of the Java setup. A project's wrapper script is run because the user asks for a goal in that project.

**Checked.** Wrapper executable, not executable (`sh <wrapper>`), and missing, for both tools; hostile folder names give the exact path as one argument (no shell reads it); no `mvnw` or `gradlew` in the user's Java folder (32 found, up to depth 6) has CRLF line endings. A folder named like the wrapper would give `sh <folder>`, which fails with the shell's own message; no real project has one.

## Findings Summary

| ID | Severity | Status | Problem |
|---|---|---|---|
| [BLD-1](#bld-1) | 🔵 Info | NEW | `name` is stored but no method uses it |
| [BLD-2](#bld-2) | 🔵 Info | NEW | `petclinic` matches both Maven and Gradle |

<a id="bld-1"></a>
## BLD-1: unused `name`

- **Severity:** 🔵 Info
- **Categories:** 9 Design
- **Status:** NEW
- **Location:** [BuildTool.lua:19](../../../lua/plugins/java/BuildTool.lua)

The design rule says a constructor takes only what its methods call. `name` is read by no method, and by nothing else yet. The plan's class table lists it, so it is left as planned; use it in a message of Task 6 or drop it then.

<a id="bld-2"></a>
## BLD-2: two tools for one project

- **Severity:** 🔵 Info
- **Categories:** 1 Business logic
- **Status:** NEW
- **Location:** [BuildTool.lua:28-36](../../../lua/plugins/java/BuildTool.lua)

The design calls `petclinic` the Gradle project, and it holds `pom.xml`, `build.gradle`, `settings.gradle`, `mvnw` and `gradlew`. `matches` is true for both tools, so the order of the list in `Container` decides, and the plan puts Maven first: `<leader>jg` there will run `mvnw`. Nothing to change in this sprint; tell the user, or decide the order in Task 6.
