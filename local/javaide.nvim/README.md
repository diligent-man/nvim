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

`lua/javaide/init.lua` is the interface and `Container.lua` wires the classes; only these two name other classes and
plugins. A new build tool or jdtls add-on is one more entry in a list in `Container.lua`.
