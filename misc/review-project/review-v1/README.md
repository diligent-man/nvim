# Project review v1: Neovim configuration

Date: 2026-12-16 · Reviewed commit: `5e949ce` · First review (no earlier baseline, so every finding is `NEW`)

## 1. At a Glance

| | |
|---|---|
| **Stack** | Neovim 0.13.0 (LuaJIT), Lua config with lazy.nvim (30 plugins at runtime), one Python helper, one Bash installer |
| **Scope** | 108 Lua files (8,506 lines) and 7 Python / Bash / query / PowerShell files (916 lines), plus lock and config files |
| **Modules** | [Core](core.md), [Utilities](utilities.md), [LSP](lsp.md), [Completion](completion.md), [Telescope](telescope.md), [File tree](file-tree.md), [Interface](ui.md), [Syntax](syntax.md), [Sessions and chat](sessions-and-chat.md), [Platform](platform.md) |
| **Test baseline** | **The project has no test suite.** Instead: all 108 Lua files parse, the Bash and Python files pass syntax checks, and a sandboxed startup loaded 28 of 30 plugins with no config errors |
| **Verification** | Real Neovim sessions in a pseudo-terminal inside a `bwrap` sandbox (real filesystem read-only, no network, throwaway `HOME`), measurements on generated data, and code reading where stated |
| **High findings** | **4**: three are code execution from untrusted file or branch names, one corrupts files |

**Severity** 🔴 High: exploitable hole, data loss or corruption, outage-level performance · 🟠 Medium: real defect with limited reach or a workaround · 🟡 Low: minor defect, hardening, maintainability · 🔵 Info: intentional behavior worth knowing

**Status** `NEW` not in an earlier review · `CONFIRMED` · `UPGRADED` / `DOWNGRADED` · `PARTIALLY REFUTED`

## 2. Overall Verdict

**Strengths**
- Features are split into small modules, and many non-obvious choices are explained in comments (treesitter indentation, the jdtls install, the jump history, private API use in chat headers).
- A committed lock file makes installs reproducible.
- The jdtls installer is careful: lock, checksum, staged extraction, safe re-runs.
- A clean start raises no errors on the reviewed machine.

**Top 3 risks**
1. **Untrusted names execute code.** A git branch name at startup ([UI-1](ui.md#ui-1)), a file name in the Telescope preview ([TEL-1](telescope.md#tel-1)), and a file name in the window title ([CORE-1](core.md#core-1)). Be careful with cloned and downloaded folders until these are fixed.
2. **`<C-w>` silently edits and saves files** ([CORE-2](core.md#core-2)). The fix is one line.
3. **Features that look configured but do not work**, with no error to tell you: backup limit ([CORE-3](core.md#core-3)), inline diagnostics ([LSP-1](lsp.md#lsp-1)), git signs ([UI-2](ui.md#ui-2)), blink menu ([CMP-1](completion.md#cmp-1)), version pins ([PLAT-1](platform.md#plat-1)).

## 3. Findings by Feature

| Feature | 🔴 | 🟠 | 🟡 | 🔵 | Total |
|---|---|---|---|---|---|
| [Core editor](core.md) | 2 | 3 | 5 | 1 | 11 |
| [Utilities](utilities.md) | 0 | 0 | 3 | 1 | 4 |
| [LSP](lsp.md) | 0 | 3 | 4 | 1 | 8 |
| [Completion](completion.md) | 0 | 1 | 3 | 1 | 5 |
| [Telescope](telescope.md) | 1 | 2 | 2 | 1 | 6 |
| [File tree](file-tree.md) | 0 | 1 | 2 | 1 | 4 |
| [Interface](ui.md) | 1 | 1 | 3 | 1 | 6 |
| [Syntax](syntax.md) | 0 | 0 | 0 | 2 | 2 |
| [Sessions and chat](sessions-and-chat.md) | 0 | 0 | 1 | 2 | 3 |
| [Platform](platform.md) | 0 | 1 | 5 | 0 | 6 |
| **Total** | **4** | **12** | **28** | **11** | **55** |

## 4. Feature × Category Matrix

Categories: 1 Business logic · 2 End-to-end flow · 3 Security · 4 Transactions & data · 5 Concurrency · 6 Errors & resources · 7 External integration · 8 Performance · 9 Design · 10 Language idioms · 11 Testing · 12 Operations & build

✅ OK · ⚠️ Medium/Low issues · ❌ High issue or several Medium issues · — Not applicable

Testing is ⚠️ wherever there is code, because of [PLAT-4](platform.md#plat-4).

| Feature | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Core | ❌ | ✅ | ❌ | ❌ | ⚠️ | ⚠️ | — | ✅ | ⚠️ | ❌ | ⚠️ | ✅ |
| Utilities | ⚠️ | — | ✅ | — | — | ⚠️ | — | ⚠️ | ⚠️ | ⚠️ | ⚠️ | ✅ |
| LSP | ⚠️ | ⚠️ | ✅ | — | ✅ | ⚠️ | ⚠️ | ✅ | ⚠️ | ❌ | ⚠️ | ⚠️ |
| Completion | ⚠️ | ⚠️ | — | — | — | ✅ | — | ✅ | ⚠️ | ⚠️ | ⚠️ | ✅ |
| Telescope | ⚠️ | ✅ | ❌ | — | — | ⚠️ | ✅ | ⚠️ | ⚠️ | ⚠️ | ⚠️ | ❌ |
| File tree | ⚠️ | ✅ | ✅ | ✅ | — | ⚠️ | — | ✅ | ⚠️ | ⚠️ | ⚠️ | ✅ |
| Interface | ⚠️ | ⚠️ | ❌ | — | — | ⚠️ | ❌ | ⚠️ | ⚠️ | ⚠️ | ⚠️ | ✅ |
| Syntax | ✅ | ✅ | ✅ | — | — | ✅ | ✅ | ✅ | ✅ | ✅ | ⚠️ | ✅ |
| Sessions, chat | ✅ | ✅ | ✅ | ✅ | — | ⚠️ | ✅ | ✅ | ✅ | ⚠️ | ⚠️ | ⚠️ |
| Platform | — | — | ⚠️ | — | — | — | — | — | ⚠️ | — | ⚠️ | ⚠️ |

## 5. Remediation Priorities

| # | Severity | Area | Action | Link |
|---|---|---|---|---|
| 1 | 🔴 | Startup security | Remove the git heatmap, or stop it using repository values | [UI-1](ui.md#ui-1) |
| 2 | 🔴 | Editing | Change `"NOP"` to `"<Nop>"` | [CORE-2](core.md#core-2) |
| 3 | 🔴 | Preview security | Set `check_mime_type = false`, then apply the telescope pin | [TEL-1](telescope.md#tel-1) |
| 4 | 🔴 | Title security | Use `%F` in `titlestring` | [CORE-1](core.md#core-1) |
| 5 | 🟠 | Pins | Make spec and lock agree, and verify the installed commit | [PLAT-1](platform.md#plat-1) |
| 6 | 🟠 | Backups | Fix the sort format first, then the matching; skip secrets | [CORE-4](core.md#core-4), [CORE-3](core.md#core-3) |
| 7 | 🟠 | File tree | Ignore floating windows in the auto-close handler | [TREE-1](file-tree.md#tree-1) |
| 8 | 🟠 | One-line fixes | Delete the diagnostic `format`; remove `auto_attach = false` | [LSP-1](lsp.md#lsp-1), [UI-2](ui.md#ui-2) |
| 9 | 🟠 | LSP attach | Keep other buffers' signature autocmds; stop overriding `on_attach` | [LSP-2](lsp.md#lsp-2), [LSP-3](lsp.md#lsp-3) |
| 10 | 🟠 | Completion | Keep one engine | [CMP-1](completion.md#cmp-1) |
| 11 | 🟠 | Command line | Remove or tighten the `h` hook | [CORE-5](core.md#core-5) |
| 12 | 🟠 | Startup | Limit the project scan depth; tolerate a missing `SOURCE_ROOT` | [TEL-2](telescope.md#tel-2), [TEL-3](telescope.md#tel-3) |
| 13 | 🟡 | Cleanup | Remaining Low findings, starting with the README and a smoke test | [PLAT-3](platform.md#plat-3), [PLAT-4](platform.md#plat-4) |

## 6. Comparison with the previous review

None: this is the first review.

## 7. Experiments Run (temporary tests, since deleted)

| Experiment | Result |
|---|---|
| Branch `x;id>PWNED_BRANCH;`, start `nvim` and `nvim f.txt` | Marker created both times with `id` output |
| File `$(id>PWNED_PREVIEW)`, find files, then `<C-p>` | Marker created only after the preview opened |
| File `%{writefile([],'PWNED_TITLE')}.txt` as argument | Marker created |
| `:e second.txt` after start | Title still shows the first file |
| Search, then `<C-w>`, then `:q` | `P` line added and written to disk |
| 8 saves of one file | 8 backups (limit 5) |
| Same file name in two folders, same second | One backup survived |
| Sort of the backup timestamp format | 31 Jan ranked newer than 16 Dec |
| `/hello`, `:hi`, `:history`, aborted `:h` and others | Each opened a help tab |
| `<leader>qq` in visual mode | `E16: Invalid range` |
| Fresh `HOME`, two starts | `~/.vim/spell` mode `0o1565`, empty |
| 50 saves with and without the backup autocmd | Median 18.0 ms vs 1.2 ms |
| One diagnostic, with and without `format` | 0 vs 1 inline text |
| Open two Lua files | Signature autocmds only on the second |
| Upstream `pyright` `on_attach` vs configured one | Upstream commands missing |
| Type `string.`, then `<Tab>` / `<CR>` | Built-in menu; `<Tab>` inserts whitespace, `<CR>` accepts |
| Tracked file with a change | Gitsigns not attached |
| `nvim .`, then popup and close (3 kinds) | Neovim exited; did not with the autocmd removed |
| Unset `SOURCE_ROOT` | Telescope config failed |
| Startup vs directories under `SOURCE_ROOT` | 142 ms (0) → 26.4 s (200,000); 123 ms without the project extension |
| Startup vs commits in the current repo | 134 ms (100) → 1,093 ms (200,000) |
| Start without `persistence.nvim` | Spec failed to load |
| lazy target vs lock | 3 mismatches |
| Snippet expansion | `var` placeholders misordered; Python `def` doubled |
| `lstrip` / `rstrip`, signature check, logo index, separator `cond` | Wrong results as described in the findings |
| Dashboard `P` with `PYCHARM` unset | Ran `~/pycharm.sh` |
| Installer without `flock` | Misleading "another install is running" |

## 8. Review Limitations

- **No requirements document.** Intended behavior is inferred from comments, descriptions and config values; see each file's Assumptions.
- **One machine, one version:** Linux with Neovim 0.13.0. Windows, macOS and older Neovim paths were not run.
- **No network in the sandbox:** plugin, server and parser installs, the jdtls download and the live chat agent were not exercised.
- **Not run:** the newer telescope commit (its objects are not in the local clone), most tree file operations, the tree preview toggle, markview and todo-comments behavior, `font_setup.ps1`, the cheat sheet generator.
- **Not checked:** the accuracy of the cheat sheet and `misc/nvim_note.txt`, the other `misc/` rockspec beyond a read, and the third-party plugins beyond the code paths named here.
- **Sandbox differences:** `pyright` did not start there (its Node shim needs the real home), so the `pyright` result comes from running its upstream hook directly. The copied `lua_ls` launcher was repointed into the sandbox.
- **Timings** are for relative comparison only; the generated directory tree is uniform and contains no repositories.
