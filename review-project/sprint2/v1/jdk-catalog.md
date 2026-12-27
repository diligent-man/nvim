# JDK catalog

[Back to the README](README.md)

## Overview

- **Scope:** [JdkCatalog.lua](../../../lua/plugins/java/JdkCatalog.lua), new in `4e61eb6`.
- **Assumptions:** `Container` gives `/usr/lib/jvm` as `jvm_dir`.
- **Flow:** `runtimes()` goes into `settings.java.configuration.runtimes`; `latest()` gives the Java of the Spring server (Task 7).

**Checked and holding:**
- On the real `/usr/lib/jvm`: `JavaSE-1.8`, `-17`, `-21`, `-25` (default), each the OpenJDK folder. The symlinks and the `openjdk-*` folders without `javac` are left out.
- A missing folder gives empty lists and `latest()` = nil.
- `release` is read only as a plain file, at most 64 KB; folder names are not expanded.

## Findings Summary

| ID | Severity | Status | Problem |
|---|---|---|---|
| [JDK-1](#jdk-1) | 🔵 Info | NEW | Two kinds of JDK would be left out or misnamed |

<a id="jdk-1"></a>
### JDK-1: a symlinked JDK, and a JDK older than 8

- **Severity:** 🔵 Info
- **Categories:** 1 Business logic
- **Status:** NEW
- **Location:** [JdkCatalog.lua:63](../../../lua/plugins/java/JdkCatalog.lua), [JdkCatalog.lua:103](../../../lua/plugins/java/JdkCatalog.lua)

**Evidence.** Read. Both follow the plan's rules; neither case exists on this machine.

**Problem.**
- A JDK which is only a symlink in `/usr/lib/jvm` (to `/opt`, say) is not listed. The design says "Every JDK found".
- A JDK 6 or 7 would be named `JavaSE-6` / `JavaSE-7`; Eclipse's names are `JavaSE-1.6` / `JavaSE-1.7`. Not tried against jdtls.

**Impact.** None today.

**Recommendation.** Leave it; if such a JDK is added, list symlinks whose target is not already listed and use `JavaSE-1.x` below 9.
