# AcpInstaller: design (approved)

## Intent
A fresh Neovim setup installs `claude-agent-acp` by itself, so the agentic.nvim chat works without a manual step.

## Approaches
1. **Check at startup, install if the command is missing (chosen).** Retries after a failure and recovers after a
   Node version switch. Costs one `executable()` check per start. Same pattern as `manual_install.lua` (jdtls).
2. lazy.nvim `build` hook: runs only when the plugin is installed or updated, no retry at the next start.

## Design
- Class `AcpInstaller` in `lua/plugins/agentic/AcpInstaller.lua`, run at Neovim startup.
- Skips when the command exists (never upgrades it) and in headless runs (no network in tests).
- A working pnpm (`--version` succeeds): `add -g` with the global bin dir `~/.local/bin`. Otherwise
  `npm i -g --prefix ~/.local` (changed after review: no root needed, survives a Node switch, no asdf reshim).
- Runs in the home folder, so a project's `.tool-versions` does not pick the Node version.
- Windows: full path of pnpm/npm (`.cmd` files), `;` in PATH. Not tried on a real Windows machine.
- Version pinned to 0.120.1.
- Runs in the background and notifies the start, success, or failure with the command to retry.
- Test with fake `pnpm` / `npm` commands; update the README.

## Non-goals
Installing Node.js or pnpm; updating an installed adapter.
