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
| JDKs under `/usr/lib/jvm`, one of them 25 or newer; `curl`, `sha256sum` and `unzip` | [Java](#java): jdtls runs on the newest JDK there was when it was installed, the Spring Boot server on the newest one; `curl` fetches Lombok if `~/.m2` has none; Mason unpacks the Java add-ons with `unzip` |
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
on `PATH` yourself); two editors on one Java project share jdtls's data folder, so use one at a time; the Java setup
looks for JDKs in `/usr/lib/jvm` only, so jdtls gets no list of JDKs and the Spring Boot server runs on `JAVA_HOME`;
the `P` and `I` buttons of the dashboard and `tests/` are Linux only.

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

## Java

jdtls runs one server per project, started by [nvim-jdtls](https://github.com/mfussenegger/nvim-jdtls), with Lombok,
a debugger, a test runner and, in Spring Boot projects, the Spring server. The debugger, test and Spring add-ons are
Mason packages which the config installs when they are missing; restart Neovim afterwards. By hand:

```vim
:MasonInstall java-debug-adapter@0.59.0 java-test@0.47.0 vscode-spring-boot-tools@2.2.0
```

### The project

The folder jdtls works on, searching upward and never above the first `.git`:

- Maven: from the nearest `pom.xml` along the `<module>` lists, up to the build which takes it in.
- Gradle: the outermost folder with `settings.gradle*` or `build.gradle*`.
- Neither: the folder with `.classpath` or `.project`, else the file's own folder.

Opening a Java file, or an `application*.yml` / `.properties` of a Spring Boot project, imports the project: Maven or
Gradle dependencies are downloaded, and a Gradle project's build scripts run, so open only projects you would build.
The first import takes a while; until it is done `jr`, `jt` and `jd` say "jdtls is still starting".

jdtls writes no `.project`, `.classpath` or `.settings` into your projects, but it does compile them: a Maven project
gets `target/`, a Gradle project `bin/` and `.gradle/`. Keep these in the project's `.gitignore`. jdtls keeps its own
data in `~/.cache/jdtls/<folder name>-<digest>/`, its log is `data/.metadata/.log` there, and deleting the folder
starts afresh. A second Neovim on the same project uses `...-2`: it imports again and may take as much memory again
(up to 4 GB of heap per project, 5 GB with Spring Boot).

A new file gets completion and errors after you first save it. `jr`, `jt`, `jd` and `dc` do not start while a Java
file of the project is unsaved, since jdtls compiles the files on disk. Other files (`application.yml`, `pom.xml`) are
not checked: save them first.

Nothing is formatted on save. `gbf` (and Neovim's `gq`) format with 4 spaces and 120 columns
(`local/javaide.nvim/misc/eclipse-format.xml`). A project's `.editorconfig` decides tabs or spaces and the indent width; `gbf` and
`gq` do not use its `max_line_length`; Neovim itself wraps a comment there as you type it. Just after the start `gq`
can do nothing: `gbf` waits for the server.

### Settings

The Java support is a plugin of its own, [javaide.nvim](local/javaide.nvim/README.md), in this repository. Its keys, the
server's heap, the Run window's height and the rest are set in `lua/plugins/java.lua`. The keys below are the defaults.

### Keys

In a Java file, once jdtls is attached:

| Key | Action |
|---|---|
| `<leader>jo` | organize imports |
| `<leader>jv` / `jc` / `jm` | extract variable / constant / method (also on a selection) |
| `gbf` | format the file or the selection |
| `<leader>ju` | reload the project after a build file changed |
| `<leader>jr` | run the main class of the current file; a warning if it has none |
| `<leader>jt` / `jT` | run the test method / class |
| `<leader>jd` / `jD` | debug the test method / class |

After the first Java file, everywhere:

| Key | Action |
|---|---|
| `<leader>jg` | run Maven or Gradle goals in a split (also from a `pom.xml` or a build file, once a Java or Spring configuration file was opened) |
| `<leader>db` / `dB` | breakpoint / conditional breakpoint |
| `<leader>dc` | continue; in a Java file without a session, debug its main class |
| `<leader>dn` / `di` / `do` | step over / into / out |
| `<leader>dt` | stop the program and its debug session |
| `<leader>du` | show or hide the debug panel |
| `<M-2>` | show or hide the Run window |
| `<leader>da` | attach to a program which listens on port 5005 |

### Run window

A run or debug of a main class (`jr`, `dc`) opens the Run window at the bottom, as in IntelliJ: the command the program
was started with, in grey, and its output, under `[Rerun]`, `[Debug]` and `[Stop]` to click. `<M-2>` (Alt+2) hides and
shows it, also while you type input for the program; the output stays until the next run. `[Rerun]` and `[Debug]` end
the program first if it still runs. Some terminals use Alt+2 themselves: GNOME Terminal switches to its second tab when
more than one is open. Test runs and `jg` goals do not show in this window.

### Spring Boot

In a project whose build files name Spring Boot, `application*.yml` and `application*.properties` complete property
names, also before any Java file is open, and `:SpringBoot` lists beans, request mappings and other symbols. Each
project runs its own two servers, together about 2 GB until Neovim quits. The Spring server's built-in web endpoint is
switched off.

### Maven and Gradle

`<leader>jg` uses the project's `mvnw` or `gradlew`, else `mvn` or `gradle` on `PATH`. In a project with both kinds of
build file `jg` runs Maven, but jdtls imports it as a Gradle build. Quotes group words as in a shell (`-Dexec.args="a
b"`), and nothing else is expanded. The goals run at the top of the project, after a warning about its unsaved files;
for one module add `-pl <module> -am` (Maven) or name the task `:<module>:test` (Gradle). Your `JAVA_HOME` and
`~/.m2/settings.xml` are used as they are, so a goal which compiles a newer Java than `JAVA_HOME` fails as it does in
a terminal. Running and testing with `jr`, `jt` and `jd` does not go through Maven or Gradle. `.env` files are not
loaded, neither for goals nor for runs.

In a Maven project jdtls compiles into the same `target/classes`, also a file with errors. Maven takes these classes as
up to date, so **a goal can succeed on code which does not compile**. Run `clean` first when the result counts:
`clean package`, `clean test`. After `clean` alone, or a clean build which failed, `jr` reports `ClassNotFoundException`
until the project is compiled again (`<leader>jg` `compile`).

### Limits

- Organize imports does not offer `java.awt.List` or the JDK's internal packages.
- `jr` while the same class is running or being debugged replaces that session.
- A program with compile errors is started anyway, and fails where the error is.
- Stepping into a JDK method shows no source.
- An extraction which jdtls refuses (a read-only file, for example) says nothing.
- A library class restored from a session stays empty until `:edit`.
- After a pom's source folder changes, an open file can keep a warning such as "is not on the classpath": close it
  (`:bw`) and open it again.

A new build tool or jdtls add-on is one more entry in a list in the plugin (see its README); an add-on from Mason also
needs one in `lua/plugins/mason_lspconfig/utils/servers.lua`, to be installed by itself.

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
python3 tests/run.py                      # all tests, also those of local/javaide.nvim/tests
python3 tests/run.py tests/test_core.py   # one file
```

The tests start the real config in a throwaway `HOME` (see `tests/README.md`). Never start Neovim with this config
on test files outside that sandbox.

## Lua dependencies

None are required. `misc/requirements-configNvim-1.rockspec` lists no dependencies: `luafilesystem`, `jsregexp`
(LuaSnip's `make install_jsregexp` builds its own) and `json4lua` stay commented out on purpose, the last one because
it conflicts with Neovim's LSP API.
