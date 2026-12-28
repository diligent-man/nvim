# Neovim configuration

Lua configuration for Neovim, managed with [lazy.nvim](https://github.com/folke/lazy.nvim). It is developed on Linux
(a few mappings call `xdg-open` and `~/.local/bin`); the Windows font script is in `misc/font_setup/win`.

Layout: `init.lua` loads `lua/utils/PluginManager.lua` (bootstraps lazy.nvim, sets the leader to `<Space>`, loads the
plugin specs in `lua/plugins/`) and then `lua/core/` (options, keymaps, autocmds). Plugin versions are pinned in
`lazy-lock.json`.

## Requirements

Needed at the first start:

| Tool | Why |
|---|---|
| Neovim 0.12 or newer (developed on 0.13) | the `main` branch of nvim-treesitter needs 0.12; the config also uses `vim.system`, `vim.uv`, `vim.iter` |
| `git` | lazy.nvim clones itself and every plugin; the git signs, dashboard and heatmap run `git` |
| `make` and a C compiler | telescope-fzf-native (`make`), LuaSnip (`make install_jsregexp`), tree-sitter parsers |
| `tree-sitter` CLI 0.26.1 or newer, in `~/.local/bin` | nvim-treesitter (`main` branch) builds the parsers with it. Use the GitHub release binary, not npm. Without it the config only warns and no parser is installed |
| A [Nerd Font](https://www.nerdfonts.com/) in your terminal | the icons in the status line, tree, dashboard and menus |

Needed by a feature:

| Tool | Feature |
|---|---|
| `rg` (ripgrep) on the `PATH` of Neovim | `<leader>flg` (live multigrep) and todo-comments. A shell alias or function is not enough: Neovim starts `rg` itself |
| `file` | Telescope skips binary files in the preview using `file --mime-type` |
| A clipboard provider (`wl-clipboard`, `xclip`, ...) | `clipboard` is set to `unnamed,unnamedplus`; see `:checkhealth provider` |
| `xdg-open` | the dashboard links and `.` in the file tree |
| Node.js 22 or newer (pnpm optional) | the Claude chat (`<leader>a`, agentic.nvim). Its agent program, `claude-agent-acp`, is installed in the background at startup when the command is missing. So is the program for pasting images (`wl-clipboard`, or `xclip` under X11): the system package manager runs through `pkexec`, which asks for your password |
| `curl`, `tar`, `sha256sum`, `python3`, `flock` and a JDK 25 or newer | `scripts/install_jdtls.sh`, which the config runs in the background at startup when the `jdtls` command is missing, so the JDK must exist before the first start. Set `JDTLS_JAVA_HOME` if the JDK is not under `/usr/lib/jvm`, `/opt/java` or `~/.sdkman` |
| `bwrap` (bubblewrap) and `python3` | the tests in `tests/` |

Language servers and formatters are installed by Mason (lua_ls, stylua, pyright, clangd, bashls,
docker_language_server, sqls, cmake). Mason needs the tools of its packages, for example Node.js and npm for pyright
and bashls; check `:Mason` and `:checkhealth mason`.

The color scheme is [diligent-man/dracula-pro.nvim](https://github.com/diligent-man/dracula-pro.nvim), which is the
author's own repository: lazy.nvim has to be able to clone it.

### Environment variables

All are optional; the feature that needs one says so when it is missing.

| Variable | Use |
|---|---|
| `SOURCE_ROOT` | Folder with your projects, relative to `$HOME` on Linux (`SOURCE_ROOT=src` means `~/src`). `<leader>fp` lists the projects found under it. Unset: no folder is searched |
| `PYCHARM` | Folder of PyCharm; the `P` button of the dashboard runs `./pycharm.sh` there. Unset: the button prints "not set" |
| `INTELLIJ` | Folder of IntelliJ IDEA; the `I` button runs `./idea` there. Unset: the same message |
| `LUA_PATH` | Appended to `package.path` (Linux only), for modules installed with LuaRocks. Unused otherwise |

## Windows

The same files run on Windows (`%LOCALAPPDATA%\nvim`). It needs the same Neovim version and tools, with these
differences: `~/.local/bin` is `%USERPROFILE%\.local\bin`; `jdtls` is not installed automatically (put the command
on `PATH` yourself); two editors on one Java project share jdtls's data folder, so use one at a time; the `P` and `I` buttons of the dashboard and `tests/` are Linux only.

## First run

1. Clone this repository to `~/.config/nvim` (`$XDG_CONFIG_HOME/nvim`) and install the tools above.
2. Put `~/.local/bin` on your `PATH` and install the `tree-sitter` CLI there. (The config adds `~/.local/bin` to
   Neovim's `PATH` itself, in case a login shell lacks it on a fresh machine.)
3. Start `nvim`. lazy.nvim clones itself and installs every plugin at the commit in `lazy-lock.json`; wait for
   `:Lazy` to finish, then restart. If a plugin is not at its locked commit, run `:Lazy restore`.
4. Mason installs the language servers listed above in the background (`:Mason` shows the progress), and
   nvim-treesitter builds its parsers (this needs the CLI and a C compiler).
5. `scripts/install_jdtls.sh` installs the Java language server in the background at the first start. If it
   failed (for example no JDK 25), install the JDK and run `bash scripts/install_jdtls.sh` yourself.
6. `claude-agent-acp` is installed in the background too, into `~/.local/bin`, with pnpm or else npm. If it failed,
   it is tried again at the next start; the error message shows the command to run yourself. The same holds for
   `wl-clipboard` / `xclip`, for which a dialog asks for your password.
7. Check the setup with `:checkhealth` (provider, mason, lazy).

## Keys

`<Space>` is the leader and which-key shows the keys that follow it. A printable cheat sheet is in
`misc/cheat_sheet` (`generate.py` builds the PDF and PNGs).

## Sessions

A session is saved on every quit, into `~/.local/state/nvim/sessions`, and `<leader>ps`, `<leader>pl`, `<leader>pS`
and the start screen restore one.

A file or folder name can hold a line break, and whatever follows it in the name would be run as a command. So no
session is saved while such a name is open (or when the folder's name is too long for a file): you get a warning as soon
as such a name appears, once, since one printed at quit can't be read. One which already holds such a name is not
restored: you get a warning, and the file is not deleted (the next session saved for that folder replaces it, as
always). This config only checks what it restores itself, not `:source` or `nvim -S`. To list the files which hold one,
then look at them and delete them:

```sh
grep -lE '(^|[^\\])(\\\\)*\\$' ~/.local/state/nvim/sessions/*.vim
```

To look for such names in a project before you open it: `find . -name $'*\n*'`.

## Tests

```sh
python3 tests/run.py                      # all tests
python3 tests/run.py tests/test_core.py   # one file
```

The tests start the real config in a throwaway `HOME` (see `tests/README.md`). Never start Neovim with this config
on test files outside that sandbox.

## Lua dependencies

None are required. `misc/requirements-configNvim-1.rockspec` lists no dependencies: `luafilesystem`, `jsregexp`
(LuaSnip's `make install_jsregexp` builds its own) and `json4lua` stay commented out on purpose, the last one because
it conflicts with Neovim's LSP API.
