# Library classes: the fix of JDT-6

[Back to the README](README.md)

## Overview

- **Scope:** the diff of [LibraryClass.lua](../../../lua/plugins/java/LibraryClass.lua) in `dd9d81a`, its `clients` collaborator in [Container.lua](../../../lua/plugins/java/Container.lua), and `test_a_late_class_still_arrives`.
- **Flow:** a `jdt://` buffer is read, `LibraryClass:open` asks every server at once, the first source fills the buffer, and the caller is held for up to 5 s so that a jump can set its cursor.

**Is [JDT-6](../../sprint3/v3/README.md#jdt-6) fixed? In part.** Temporary test with a server inside the editor, named `jdtls`, which answers after 7 s:

| Symptom of JDT-6 | `dd9d81a` |
|---|---|
| The late answer is lost | **fixed**: the 5 lines arrive and the server is attached |
| The message says no server has the class | **fixed**: `still looking for this class` |
| A jump into the class raises `Invalid cursor line` | **still so** |

The new test covers the first two with stand-ins. With no server, and with servers which all answer "no", the warning is the old one.

## Findings Summary

| ID | Severity | Status | Problem |
|---|---|---|---|
| [JDT-6](#jdt-6) | 🟡 Low | CONFIRMED, partly fixed | A jump into a class which takes over 5 s still raises an error |
| [JDT-7](#jdt-7) | 🟡 Low | NEW | A late answer brings back a buffer which the user deleted |
| [JDT-8](#jdt-8) | 🔵 Info | NEW | A server which stops before it answers leaves `still looking` as the last word |

<a id="jdt-6"></a>
### JDT-6: the jump still fails on a late class

- **Severity:** 🟡 Low
- **Categories:** 2 End-to-end flow, 6 Error handling and resources
- **Status:** CONFIRMED, partly fixed (first written in [Sprint 3 v3](../../sprint3/v3/README.md#jdt-6))
- **Location:** [LibraryClass.lua:74-79](../../../lua/plugins/java/LibraryClass.lua)

**Evidence.** `vim.lsp.util.show_document` to line 3 of the class: `vim/lsp/util.lua:963: Invalid cursor line: out of range`. The message is `still looking for this class`. Once the source is there, the cursor is on line 1.

**Problem.** After `TIMEOUT_MS`, `open` returns with the buffer still empty, and whoever opened it sets the cursor at once.

**Impact.** An error for a slow class. The source then appears without the jump's line. Jumping again works.

**Recommendation.** Keep the message and wait longer, since the wait can be interrupted. A longer wait makes the error rarer; only remembering the position and setting it in `fill` removes it. Not tried.

<a id="jdt-7"></a>
### JDT-7: a deleted buffer comes back

- **Severity:** 🟡 Low
- **Categories:** 5 Concurrency and idempotency, 6 Error handling and resources
- **Status:** NEW (comes with the fix of JDT-6)
- **Location:** [LibraryClass.lua:60](../../../lua/plugins/java/LibraryClass.lua)

**Evidence.** The server answers after 9 s. `:edit` of the class, and `:bdelete` after the 5 s wait:

| | loaded | listed | clients | lines |
|---|---|---|---|---|
| after `:bdelete` | no | no | 0 | 0 |
| after the answer | **yes** | **yes** | **1** | **5** |

After `:bwipeout` the answer is dropped, as it should be.

**Problem.** The handler checks `nvim_buf_is_valid`, which a deleted buffer still passes.

**Impact.** A class the user closed appears again in the buffer list.

**Recommendation.** Also return when `nvim_buf_is_loaded(buf)` is false. Not tried.

<a id="jdt-8"></a>
### JDT-8: no last word when a server goes away

- **Severity:** 🔵 Info
- **Categories:** 6 Error handling and resources, 7 External integration
- **Status:** NEW
- **Location:** [LibraryClass.lua:54-79](../../../lua/plugins/java/LibraryClass.lua)

**Evidence.** The only server is stopped before it answers: the buffer stays empty and the last message is `still looking for this class`.

**Problem.** The handler of a stopped server never runs, so `pending` does not reach 0. With two servers, "no server has this class" is then not said either.

**Impact.** The user waits for nothing. `:edit` asks again.

**Recommendation.** None needed.
