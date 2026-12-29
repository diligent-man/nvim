# javaide.nvim

Java in Neovim on top of [nvim-jdtls](https://github.com/mfussenegger/nvim-jdtls),
[nvim-dap](https://github.com/mfussenegger/nvim-dap), [nvim-dap-view](https://github.com/igorlfs/nvim-dap-view) and
[spring-boot.nvim](https://github.com/JavaHello/spring-boot.nvim): one server per project, run and debug as in IntelliJ
with a Run window, tests, Maven and Gradle goals, Spring Boot. What it does and its keys are in the config's README,
under "Java".

## Setup

The spec is `lua/plugins/java.lua`: copy it for another config. `require("javaide").setup(opts)` is the whole interface
a config calls; the spec's `init` also hands Neovim's `:LspRestart` of jdtls to the plugin. The plugins above are
`lazy = true` there and load when this one asks for them.

It expects, and installs none of it:

- Neovim 0.12+, a `jdtls` command and JDKs under `jdtls.jvm_dir`, one of them 25 or newer
- in Mason's folder: `java-debug-adapter@0.59.0`, `java-test@0.47.0`, and `vscode-spring-boot-tools@2.2.0` for Spring

## Options

All are optional. A name which is none of them is reported at the start.

| Option | Default | |
|---|---|---|
| `keys.<action>` | see `Options.lua` | the key of an action, `false` for none |
| `jdtls.max_heap` | `"4G"` | Java's `-Xmx` of the server |
| `jdtls.jvm_dir` | `"/usr/lib/jvm"` | where the JDKs are |
| `jdtls.format_profile` | `false` | an Eclipse formatter profile named `nvim`; `false` for `misc/eclipse-format.xml` |
| `jdtls.install_hint` | `"install it"` | what the warning says to do when there is no `jdtls` |
| `data_dir` | `stdpath("data")` | holds Mason's folder, and a Lombok jar if one is downloaded |
| `cache_dir` | `$XDG_CACHE_HOME`, else `~/.cache` | jdtls keeps its data of each project below it, in `jdtls/` |
| `debug.attach_port` | `5005` | where `attach` looks for a program |
| `run_window.height` | `0.3` | part of the screen |
| `spring.enabled` | `true` | `false`: no Spring server, and nothing of Spring is added to jdtls |
| `warn` | `vim.notify` | `fun(message)`, for warnings of what was asked and can't be done |

## Code

`lua/javaide/init.lua` is the interface. `Container.lua` connects five sub-modules, each a folder whose `init.lua` sets
up its own classes:

| Folder | What is there |
|---|---|
| `project/` | the project of a file, and Maven and Gradle goals |
| `toolchain/` | JDKs, Lombok, the jars of jdtls's add-ons, and the check that they are there |
| `server/` | jdtls: its client per project, its messages, library classes, and the source actions |
| `run/` | run, test and debug, and the Run window |
| `spring/` | the Spring Boot language server beside jdtls |

A new build tool is one more entry in a list in `project/init.lua`, a jdtls add-on from Mason one in
`toolchain/init.lua`. A class names no other: what it needs, its sub-module passes in.

## Tests

In `tests/`, run by the runner of the config which holds the plugin (`tests/README.md` there), with the whole config in
its sandbox:

```sh
python3 tests/run.py local/javaide.nvim/tests/test_java_debug.py   # one file, from the config's root
python3 tests/run.py                                               # all, the config's too
```

They use the config's `tests/drive.py`, `tests/hostile.py` and `tests/sandbox.sh`, so they don't run without it.
