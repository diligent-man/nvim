# Editing keys

[Back to the README](README.md)

## Overview

- **Scope:** [Editor.lua](../../../lua/plugins/java/Editor.lua), [JavaKeymaps.lua](../../../lua/plugins/java/JavaKeymaps.lua), the wiring in [Container.lua](../../../lua/plugins/java/Container.lua), the which-key group and icon, and what the keys call: nvim-jdtls `6e9d953f`, `vim.lsp.buf.format` of Neovim 0.13.0 and jdtls 1.64.0. Line numbers are those of `dd9d81a`.
- **Flow:** jdtls attaches to a buffer, `JavaKeymaps:attach` maps the keys in it (not in a buffer with a `buftype`), a key calls `Editor`, `Editor` calls nvim-jdtls or `vim.lsp.buf.format`.
- **Assumption:** the keys exist only once jdtls is attached, as the plan says.

**Probed with the real server, in the sandbox:**

| Case | Result |
|---|---|
| Extract, charwise selection, forward and backward; `selection=exclusive` | works |
| Extract, linewise (two statements, method) and blockwise (one line, variable; two lines, method) | works |
| Extract at the cursor without a selection, several candidates | a `Choices:` list; picking works, cancelling changes nothing |
| Extract at a comment or a brace, no selection | `No selection found that could be extracted` |
| Extract of a selection which cannot be extracted | nothing, no message ([EDT-5](#edt-5)) |
| Organize imports: unused import; ambiguous `List` and `Date`, picking both, one or none | works, each pick goes to its own type ([EDT-3](#edt-3) about what is offered) |
| `gbf` normal, `V` selection, charwise | file or selection; a short charwise selection changes nothing |
| `gbf` blockwise | **the whole file** ([EDT-2](#edt-2)) |
| `gbf` shortly after the server is ready | 7 to 10 s, sometimes a timeout ([EDT-1](#edt-1)) |
| Keys pressed while the server is importing (`jo`, `gbf`, `jv`, `ju`) | no traceback; `jo`, `gbf` and `jv` took effect |
| Reload | `java/projectConfigurationsUpdate` is sent with the project, no message |
| Unsaved buffer (`gbf`, `jv`) | works on the text in the buffer |
| Read-only file (mode 444) | `jo` edits with Vim's `W10` warning, `gbf` edits; extraction does nothing ([EDT-5](#edt-5)) |
| Second Java buffer of the same server | one client, all keys there, extraction works |
| New file, not yet saved (no client) | no keys, as designed: ` jo` then does what Vim does with these keys (`j`, `o`) |
| The server has stopped | keys stay; each gives one line (`No LSP client ...`, `Format request failed ...`), no traceback |
| Clashes | no global map starts with `<leader>j`; `gbf` is not used beside `gbd`, `gbr`, `gbR`, `gbca` and the others |

`gbf` in a buffer which is not `modifiable` raises Neovim's own traceback (`Buffer is not 'modifiable'`). A Java file is only in that state when the user sets it, so it is not a finding.

## Findings Summary

| ID | Severity | Status | Problem |
|---|---|---|---|
| [EDT-1](#edt-1) | 🟠 Medium | NEW | The first `gbf` of a server can pass the 10 s limit: the editor waits, nothing is formatted |
| [EDT-2](#edt-2) | 🟡 Low | NEW | `gbf` on a blockwise selection formats the whole file |
| [EDT-3](#edt-3) | 🟡 Low | NEW | Organize imports asks for `List` and offers a compiler-internal class first |
| [EDT-4](#edt-4) | 🔵 Info | NEW | An extraction lands on text typed while it was on its way |
| [EDT-5](#edt-5) | 🔵 Info | NEW | A refused extraction says nothing |

<a id="edt-1"></a>
### EDT-1: the first format can time out

- **Severity:** 🟠 Medium
- **Categories:** 2 End-to-end flow, 6 Error handling and resources, 7 External integration, 8 Performance, 11 Testing
- **Status:** NEW
- **Location:** [Editor.lua:8-9](../../../lua/plugins/java/Editor.lua), [Editor.lua:35-37](../../../lua/plugins/java/Editor.lua), [test_java_server.py:303-325](../../../tests/test_java_server.py)

**Evidence.** The full suite on the copy of `dd9d81a`: `test_java_server::test_format_only_on_request` **failed**. The second project of the test was never formatted, and `:messages` had `[LSP][jdtls] timeout`. A temporary probe running beside the suite got the same message and an unchanged buffer. The same request, timed with `request_sync` on a file of 5 lines:

| Machine (32 CPUs, the user's virtual machines running) | First request after ready | Next one |
|---|---|---|
| Load 8 to 12 | 7.3, 7.6, 7.7 (a range), 7.9 (a range), 8.1, 8.2 s | under 0.1 s |
| The same, limited to 4 CPUs (`taskset`) | 8.8 (a range), 9.2, 9.5 s | under 0.1 s |
| Beside the full suite | over 10 s, twice out of twice | |
| First request 30 s after ready | under 0.1 s | under 0.1 s |

Alone, the failing test passed 3 of 3 times, and 2 of 2 on 4 CPUs.

**Problem.** For some time after it reports ready, jdtls answers a format request late. `FORMAT_TIMEOUT_MS` leaves a margin of 2 s or less on this machine, and `vim.lsp.buf.format` waits in the foreground.

**Impact.** The first `gbf` after opening a project stops the editor for 7 to 10 s. On a busy machine it then gives up with `[LSP][jdtls] timeout`, which does not say that a second try works. The suite can fail for this reason, so `tests/pre-push` can stop a push. A large module such as `so-main` was not measured.

**Recommendation.** Give the request much more time (60 s), since the wait is the same whether the answer is then used or thrown away. Or ask with `async = true`, which frees the editor, but then an answer for text which has changed since must be dropped. Say in the message that the server is still busy. Not tried.

<a id="edt-2"></a>
### EDT-2: a blockwise selection formats the file

- **Severity:** 🟡 Low
- **Categories:** 1 Business logic, 2 End-to-end flow
- **Status:** NEW
- **Location:** [JavaKeymaps.lua:46-48](../../../lua/plugins/java/JavaKeymaps.lua), [Editor.lua:35-37](../../../lua/plugins/java/Editor.lua)

**Evidence.** A badly indented class with the methods `one()` (lines 2 to 4) and `two()` (lines 5 to 7). `<C-v>jj` on line 2, then `gbf`: **both** methods are indented and a blank line is put between them. `Vjj` there changes `one()` only. In Neovim 0.13.0, `vim.lsp.buf.format` takes the selection as range only in the modes `v` and `V`; any other mode gives no range.

**Problem.** The key is `gbf` in the mode `x`, which includes blockwise, and the design says "Format file or selection".

**Impact.** Lines the user did not select change. `u` restores them.

**Recommendation.** In the mapping, turn a blockwise selection into a linewise one before the call (`normal! V`), or pass `range`. After any visual format the selection also stays active; leaving visual mode would match `=`. Not tried.

<a id="edt-3"></a>
### EDT-3: internal types are offered by organize imports

- **Severity:** 🟡 Low
- **Categories:** 1 Business logic, 7 External integration
- **Status:** NEW
- **Location:** [ServerConfig.lua:71-78](../../../lua/plugins/java/ServerConfig.lua)

**Evidence.** A class with the fields `List<String> names;` and `Date when;`, then ` jo`:

```
Choose type List to import | 1: com.sun.tools.javac.util.List, 2: java.util.List, 3: java.awt.List
Choose type Date to import | 1: java.sql.Date, 2: sun.util.calendar.LocalGregorianCalendar.Date,
                             3: sun.util.calendar.BaseCalendar.Date, 4: java.util.Date
```

With `java.completion.filteredTypes = { "java.awt.*", "com.sun.*", "sun.*", "jdk.*" }` sent to the running server, only `Date` was asked (`java.sql.Date`, `java.util.Date`) and `java.util.List` was imported by itself.

**Problem.** The settings sent to jdtls filter no types.

**Impact.** A prompt for the most common Java type, where `1` imports a class of the compiler which a project cannot use.

**Recommendation.** Add `completion.filteredTypes` to `ServerConfig:settings()`. It filters completion too; `java.awt.*` should stay out of the list if a project of the user builds an AWT or Swing interface.

<a id="edt-4"></a>
### EDT-4: a late extraction edit corrupts typed text

- **Severity:** 🔵 Info (limit of nvim-jdtls, which the design chose)
- **Categories:** 4 Transactions and data, 5 Concurrency and idempotency, 7 External integration
- **Status:** NEW
- **Location:** [Editor.lua:29-31](../../../lua/plugins/java/Editor.lua)

**Evidence.** ` jv` on `1 + 2`, then at once `ggO// typed`. The answer then replaced the old positions:

```
// typed
public class Main {
    publint i = 1 + 2;
        int total = iin(String[] args) {
```

The first extraction of a server took 5.9 s, the next 0.2 s.

**Problem.** The request runs in the background and the edit is applied without comparing the buffer with the one it was made for.

**Impact.** Broken source if the user types in the seconds after the first extraction. `u` restores it.

**Recommendation.** None needed now. If it bites, say that the extraction is running.

<a id="edt-5"></a>
### EDT-5: a refused extraction says nothing

- **Severity:** 🔵 Info
- **Categories:** 6 Error handling and resources, 7 External integration
- **Status:** NEW
- **Location:** [Editor.lua:29-31](../../../lua/plugins/java/Editor.lua)

**Evidence.** ` jv` on the selection `1 +`, ` jm` on a selected `}`, and ` jv` and ` jm` on `1 + 2` in a file of mode 444: `java/getRefactorEdit` answered with nothing, the buffer and `:messages` stayed as they were. The same ` jv` in a writable file works.

**Problem.** nvim-jdtls returns without a word on an empty answer.

**Impact.** The key looks dead, most surprisingly in a read-only file, where `jo` and `gbf` do work.

**Recommendation.** None needed. Worth a line in the README table of Task 8.
