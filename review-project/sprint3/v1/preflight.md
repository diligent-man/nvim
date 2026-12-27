# Missing-part reports

[Back to the README](README.md)

## Overview

- **Scope:** [Preflight.lua](../../../lua/plugins/java/Preflight.lua).
- **Assumptions:** until Task 5, `java-debug-adapter` and `java-test` are not installed on this machine (only jdtls and the schemas are in Mason's `share`).
- **Flow:** `JdtServer:start` calls `check()` for every Java buffer; each missing part is told once; only a missing `jdtls` command stops the start.

**Checked and holding:**
- With everything absent: four messages, `false`, none repeated, one download (`test_preflight_names_each_missing_part`).
- With the add-ons missing the server still starts.
- `Lombok:download` is asked for once per editor.
- Read, not run: when jdtls is missing, `manual_install` is already installing it while this message says to run the script; the script's lock keeps the two apart.

## Findings Summary

| ID | Severity | Status | Problem |
|---|---|---|---|
| [PRE-1](#pre-1) | 🟡 Low | NEW | Opening the first Java file stops at a hit-enter prompt today |

<a id="pre-1"></a>
### PRE-1: two warnings at once make a hit-enter prompt

- **Severity:** 🟡 Low
- **Categories:** 2 End-to-end flow, 12 Operations and build
- **Status:** NEW
- **Location:** [Preflight.lua:71-75](../../../lua/plugins/java/Preflight.lua)

**Evidence.** Temporary test, `nvim Main.java` with the real Mason folder: the screen shows `Press ENTER`, after the two warnings `java-debug-adapter@0.59.0 is missing` and `java-test@0.47.0 is missing`.

**Problem.** Each package is its own notification, and two of them do not fit the command line.

**Impact.** In the user's editor now, every first Java file of a session asks for a key. It ends when Task 5 installs the two packages.

**Recommendation.** Install the two packages now (the first command of Task 5 Step 1), or gather what is missing and notify once. That one notification ends the prompt was not tried.
