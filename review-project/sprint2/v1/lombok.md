# Lombok

[Back to the README](README.md)

## Overview

- **Scope:** [Lombok.lua](../../../lua/plugins/java/Lombok.lua), new in `4e61eb6`.
- **Assumptions:** `Container` gives `~/.m2/repository` as `repo` and a folder of Neovim's data as `fallback_dir`; `Preflight` calls `download` when `jar()` is nil.
- **Flow:** `jar()` is the newest jar Maven has, else the downloaded one; `download` fetches the pinned version with `curl`, checks it with `sha256sum` and renames it.

**Checked and holding:**
- The pinned SHA-256 is that of the `lombok-1.18.46.jar` in the local Maven repository (whose SHA-1 matches Maven's `.sha1`).
- A real download from Maven Central into a temporary folder: `done(true, path)` after 0.6 s, one file left.
- On the real repository `jar()` gives 1.18.46.
- A wrong checksum and a failed `curl` leave no file and call `done(false, ...)`. Nothing is downloaded headless.
- `curl` gets an argument list, with the limits of `install_jdtls.sh`.

## Findings Summary

| ID | Severity | Status | Problem |
|---|---|---|---|
| [LOM-1](#lom-1) | 🟡 Low | NEW | Two failures of `download` are not reported as such |
| [LOM-2](#lom-2) | 🔵 Info | NEW | Two downloads at once in one editor both fail |
| [LOM-3](#lom-3) | 🔵 Info | NEW | Quitting during a download leaves a `.part` file |
| [LOM-4](#lom-4) | 🔵 Info | NEW | The newest jar in `~/.m2` is run, whoever put it there |

<a id="lom-1"></a>
### LOM-1: failures of `download` which are not reported as such

- **Severity:** 🟡 Low
- **Categories:** 6 Error handling and resources
- **Status:** NEW
- **Location:** [Lombok.lua:80](../../../lua/plugins/java/Lombok.lua) and [Lombok.lua:110-113](../../../lua/plugins/java/Lombok.lua)

**Evidence.** Temporary tests:
- `fallback_dir` below a regular file: `download` raised `Vim:E739: Cannot create directory`; `done` was not called.
- `PATH` without `sha256sum`: `done(false, "the checksum of the download is not the expected one")`.

**Problem.** The contract is `done(ok, message)`, but `mkdir` is not guarded. A `sha256sum` which cannot run and a wrong checksum share one message.

**Impact.** The first gives `Preflight`'s caller, the `FileType` autocommand of Task 3, a traceback instead of one notification. The second names the wrong cause. Both need an unusual machine.

**Recommendation.** `pcall` the `mkdir` and call `done(false, reason)`. Say "sha256sum failed" when `sum.code ~= 0`.

<a id="lom-2"></a>
### LOM-2: two downloads at once

- **Severity:** 🔵 Info
- **Categories:** 5 Concurrency and idempotency
- **Status:** NEW
- **Location:** [Lombok.lua:75-126](../../../lua/plugins/java/Lombok.lua)

**Evidence.** Temporary test with a slow stand-in `curl`, `download` called twice: both `done(false, "the checksum ...")`, no jar left. The two share one `.part` name, which has only the process id.

**Impact.** None if `Preflight` calls `download` once, as the plan's "each message once" implies. Two Neovim windows do not disturb each other.

**Recommendation.** Keep it to one call in Task 3, or keep a "running" flag in the class.

<a id="lom-3"></a>
### LOM-3: a `.part` file left behind

- **Severity:** 🔵 Info
- **Categories:** 6 Error handling and resources
- **Status:** NEW
- **Location:** [Lombok.lua:82](../../../lua/plugins/java/Lombok.lua)

**Evidence.** Temporary test: `:qa!` during a download. `curl` went on to its end and `lombok-1.18.46.jar.<pid>.part` stayed.

**Impact.** About 2 MB per interrupted download. It is never taken for the jar. The window is under a second on this network.

**Recommendation.** None needed. Old `.part` files could be removed before a download.

<a id="lom-4"></a>
### LOM-4: the newest jar in `~/.m2` is run

- **Severity:** 🔵 Info
- **Categories:** 3 Security, 7 External integration
- **Status:** NEW
- **Location:** [Lombok.lua:39-60](../../../lua/plugins/java/Lombok.lua)

**Evidence.** Read, and a probe: `vim.version.parse("999")` is `999.0.0`, so any such folder wins. The effect of a foreign jar was not tried.

**Problem.** It is what the design asks. `~/.m2` is filled by every build, also from repositories which a project's POM names; jdtls resolves those dependencies while it imports. The chosen jar then runs as `-javaagent` in every later server. In the other direction, an old Lombok in `~/.m2` wins over the pinned one, and may not work with jdtls on Java 25.

**Impact.** A risk only with untrusted projects, which can run code during an import anyway (Gradle scripts, annotation processors).

**Recommendation.** Tell the user. If it matters, always use the pinned, checked jar.
