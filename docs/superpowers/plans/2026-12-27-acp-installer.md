# AcpInstaller Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A fresh Neovim setup installs `claude-agent-acp` by itself.

**Architecture:** A small class checks for the command when agentic.nvim is configured (at startup) and, if it is missing, installs it in the background with pnpm or npm. It follows `lua/plugins/mason_lspconfig/utils/manual_install.lua`.

**Tech Stack:** Lua, `vim.system`, the Python test harness in `tests/`.

**Spec:** `docs/superpowers/specs/2026-12-27-acp-installer-design.md`

## Global Constraints

- Package `@agentclientprotocol/claude-agent-acp`, version `0.120.1`, command `claude-agent-acp`.
- pnpm global bin dir: `~/.local/bin`.
- An existing command is never upgraded. Headless runs install nothing.
- Never run `nvim` with this config outside `tests/sandbox.sh`: use `python3 tests/run.py`.
- No commits unless the user asks. `lazy-lock.json` and `lua/plugins/tree/tree.lua` have unrelated changes: leave them.

## Review Focus

- Neither pnpm nor npm (no Node.js): one clear error, Neovim starts normally.
- The package manager exits 0 but the command is still not found: reported as a failure, not success.
- `pnpm` shim exists but has no version for the current Node: failure shows its output and the retry command.
- No network: failure is reported, the next start retries.
- Two Neovim windows on a fresh machine install at once: accepted, no lock; pnpm/npm handle it, and a failure retries.

---

### Task 1: The `AcpInstaller` class

**Files:**
- Create: `lua/plugins/agentic/AcpInstaller.lua`
- Test: `tests/test_acp_installer.py`

**Interfaces:**
- Consumes: `require("utils.path").ensure_local_bin_on_path()`
- Produces: module `{ AcpInstaller = AcpInstaller }`, in the style of `PromptHeader.lua`:
  - `AcpInstaller.new(opts?: {cmd?: string, package?: string, version?: string, bin_dir?: string}) -> AcpInstaller` (defaults: the values in Global Constraints)
  - `AcpInstaller:command() -> string[]|nil`: the install command, `nil` without pnpm and npm
  - `AcpInstaller:install() -> boolean`: true when an install was started

- [ ] **Step 1: Write the failing tests**

Run the class inside `Nvim()`. Each test makes a folder of fake executables (`#!/bin/sh`, appending `$0 $*` to a log file), sets `vim.env.PATH = fake .. ":/usr/bin:/bin"`, and uses `cmd = "fake-acp"` with a `bin_dir` in the workdir, so the real installed adapter does not interfere. Capture `vim.notify` messages into a table.

| Test | Fakes | Assertions |
|---|---|---|
| `test_present_command_is_left_alone` | `fake-acp`, `pnpm` | `install()` is false; log empty; no notification |
| `test_pnpm_installs_pinned_version` | `pnpm` (creates `fake-acp` in the fake folder), `npm` | log is one line ending `--config.global-bin-dir=<bin_dir> add -g @agentclientprotocol/claude-agent-acp@0.120.1`; npm not called; a success notification |
| `test_npm_fallback_reshims_asdf` | `npm` (creates `fake-acp`), `asdf` | log has `npm install -g @agentclientprotocol/claude-agent-acp@0.120.1` then `asdf reshim nodejs` |
| `test_no_package_manager` | none | `install()` is false; one ERROR naming pnpm and npm |
| `test_failure_reports_output_and_retry` | `pnpm` printing `boom`, exit 1 | ERROR contains `boom` and `Retry: ` |
| `test_success_without_command_is_failure` | `pnpm`, exit 0, creates nothing | ERROR, no success notification |
| `test_headless_does_nothing` | `pnpm` | run `nvim --headless` with `install()`: returns false, log empty |

For the no-package-manager case, set `PATH` to the fake folder alone, so a system `npm` cannot be found.

- [ ] **Step 2: Run them to verify they fail**

Run: `python3 tests/run.py tests/test_acp_installer.py`
Expected: FAIL, module `plugins.agentic.AcpInstaller` not found

- [ ] **Step 3: Implement the class**

`install()` in this order: `ensure_local_bin_on_path()`; return false if `#vim.api.nvim_list_uis() == 0` or `cmd` is executable; `command()`, ERROR if nil; create `bin_dir`; notify the start; `vim.system(command, { text = true }, ...)` with results handled in `vim.schedule`. After exit 0 with npm and `asdf` executable, run `asdf reshim nodejs` before checking that `cmd` is executable. A failure shows the last 6 output lines and `Retry: <command>`.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `python3 tests/run.py tests/test_acp_installer.py`
Expected: `7 passed, 0 failed`

### Task 2: Run it at startup and document it

**Files:**
- Modify: `lua/plugins/agentic/setup.lua` (header comment and `config`)
- Modify: `README.md` (requirements row for Node.js; install steps)

**Interfaces:**
- Consumes: `require("plugins.agentic.AcpInstaller").AcpInstaller.new():install()`

- [ ] **Step 1: Call the installer at the end of `config`**, and replace the `-- Needs: npm i -g ...` comment with one saying the adapter installs itself and needs Node.js 22 or newer.
- [ ] **Step 2: Update `README.md`**: the requirement is Node.js 22 or newer (pnpm optional); the adapter is installed in the background at first start; give the manual command for a failed install.
- [ ] **Step 3: Check the pnpm flag on the real pnpm** (read only, installs nothing)

Run: `pnpm --config.global-bin-dir=/tmp/x config get global-bin-dir`
Expected: `/tmp/x`

- [ ] **Step 4: Run the whole suite**

Run: `python3 tests/run.py` (about 15 minutes)
Expected: no failures
