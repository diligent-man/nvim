# Starting and attaching the server

[Back to the README](README.md)

## Overview

- **Scope:** [JdtServer.lua](../../../lua/plugins/java/JdtServer.lua), [init.lua](../../../lua/plugins/java/init.lua), and what nvim-jdtls (pin `6e9d953f`, not part of this repository) does when they call it.
- **Assumptions:** several projects are often open in one editor; the user restores sessions with persistence.nvim.
- **Flow:** `FileType java` → `JdtServer:start` → `Preflight:check` → `ServerConfig:build(ProjectRoot:find(file))` → `jdtls.start_or_attach` inside the buffer.

**Checked and holding:**
- One client per project; two projects get two clients, each attached to its own file.
- A second Java file of a project reuses the client; one server process is started.
- Scratch, `nofile` and `jdt://` buffers start nothing.
- Folders `dự án 1` and `c# 100% [x] {y} it's` with the real server: attached, the deliberate error reported.
- Every shape of `tests/hostile.py` as a folder, also with a file which does not exist yet: nothing ran.
- Definition into the JDK works, and `<A-o>` returns.
- Rename, organize imports and format work with the real server after an edit (the version-0 workaround of nvim-lspconfig is not needed for these).

## Findings Summary

| ID | Severity | Status | Problem |
|---|---|---|---|
| [JDT-1](#jdt-1) | 🟠 Medium | NEW | With two projects open, a class of a dependency opens as an empty buffer |
| [JDT-2](#jdt-2) | 🟠 Medium | NEW | Opening a path which does not exist creates the file and its folders |
| [JDT-3](#jdt-3) | 🔵 Info | NEW | A library class buffer restored from a session stays empty |

<a id="jdt-1"></a>
### JDT-1: library classes are empty with more than one project

- **Severity:** 🟠 Medium
- **Categories:** 1 Business logic, 2 End-to-end flow, 7 External integration, 11 Testing
- **Status:** NEW
- **Location:** [init.lua:2](../../../lua/plugins/java/init.lua) (brings in the handler); upstream `lua/jdtls.lua:1242-1243` of nvim-jdtls

**Evidence.** Temporary tests with the real server, `<A-i>` on `lombok.Getter` in a project with `lib/lombok-1.18.46.jar`:

| Editor | Buffer |
|---|---|
| Only that project | 25 lines |
| Another project's file opened first, then this one | **1 empty line**, attached to the other project's server |
| The same, with a second file of this project edited in between | **1 empty line** |
| This project's file opened first, then the other, then back | 25 lines |

A trace shows the chain: `lsp.util.locations_to_items` calls `bufload` on the `jdt://` URI, nvim-jdtls' `BufReadCmd` runs, and `vim.fn.bufnr("#")` there names the first file opened, not the one the jump started from. `open_classfile` asks that file's server, which does not know the jar and answers with nothing. Setting `#` to the current buffer before the jump did not help.

**Problem.** nvim-jdtls guesses the client from the alternate buffer, which is wrong inside `bufload`. Only the project of the first file opened can show its dependencies' classes.

**Impact.** Working on two projects in one editor, go-to-definition into a dependency gives a blank buffer, with no message. It stays loaded, so jumping again shows the same blank. JDK classes work, because every server has them. Nothing is written or lost.

**Recommendation.** Take over `BufReadCmd jdt://*` with a class of our own (wired in `Container`) which asks the client of the buffer the request came from, or else each jdtls client until one returns content, and attaches that one. Not tried. Test: two projects, the class of the second.

<a id="jdt-2"></a>
### JDT-2: opening a new path writes to the user's project

- **Severity:** 🟠 Medium
- **Categories:** 1 Business logic, 4 Transactions and data, 6 Error handling and resources
- **Status:** NEW
- **Location:** [JdtServer.lua:44-51](../../../lua/plugins/java/JdtServer.lua); upstream `lua/jdtls/setup.lua:77-102` (`maybe_implicit_save`)

**Evidence.** Temporary tests with a stand-in server:

| Action | Result |
|---|---|
| `nvim src/main/java/a/b/Typo.java` in a project without those folders, then `:qa!` | folders and an empty `Typo.java` are on disk |
| Save a session with `Gone.java`, delete the file and its folder, restore with `<leader>ps` | **both are created again** |
| `:edit /usr/share/nvprobe/New.java` (read-only) | a Lua traceback through `JdtServer.lua`, a hit-enter prompt, no server |
| `nvim -R New.java` | at startup: `'readonly' option is set for "New.java". Do you wish to write anyway? (Y)es, [N]o` |

**Problem.** `start_or_attach` creates the folders and writes a buffer whose file does not exist. The implementer ruled to leave this as upstream does it. The design's anti-goal is files appearing in the Java repositories, and the user did not ask for a write. No test covers it.

**Impact.** A mistyped name, a file removed by `git checkout` or `git mv` and then restored from a session or reloaded, leaves a new empty file in the repository, which can be committed by mistake. Read-only places give errors on open. Before this sprint nothing was written.

**Recommendation.** In `JdtServer:start`, when the file is not on disk, do not start yet: attach on the buffer's first `BufWritePost`. nvim-jdtls then never writes. Test the three rows above. If the user prefers the upstream behaviour, say so in the README.

<a id="jdt-3"></a>
### JDT-3: a restored `jdt://` buffer is blank

- **Severity:** 🔵 Info
- **Categories:** 2 End-to-end flow
- **Status:** NEW
- **Location:** [init.lua:11](../../../lua/plugins/java/init.lua) (`ft = "java"`)

**Evidence.** Temporary test with the real server: open `String.java` with `<A-i>`, quit, restore with `<leader>ps`. The `jdt://` buffer is current with 1 empty line, `Main.java` is not loaded yet, no message.

**Problem.** nvim-jdtls is loaded only by a Java filetype, so its `BufReadCmd` does not exist when the session opens the buffer.

**Impact.** A blank window after a restore. The editor stays usable and does not hang (the plan's Review Focus holds). `test_class_file_buffer_without_server_returns` opens a Java file first, so it does not cover this cold case.

**Recommendation.** Leave it, or load nvim-jdtls also on `BufReadPre jdt://*`.
