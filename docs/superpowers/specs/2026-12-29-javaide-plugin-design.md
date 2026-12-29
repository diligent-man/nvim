# javaide.nvim: the Java support as a plugin

**Intent.** The Java support is a plugin like the others: one short spec file holds the settings, the code is apart from
the config. Approved by the user on 2026-12-29.

**Approaches.** (1) A plugin folder in this repository: a real `setup(opts)`, one history, one test suite; can get its own
repository later. **Chosen.** (2) Its own repository now: shareable, but each change needs a commit, a push and a new pin
here. (3) Only `opts`, the files stay: still part of the config.

**Design.**
- Code, its README and the formatter profile: `local/javaide.nvim/`, modules `javaide.*`.
- `lua/plugins/java.lua`: the spec of `javaide.nvim` with `opts`, and the pinned plugins it uses, each loaded on demand.
- Options, all optional, the defaults being the behaviour before: `keys` (a name per action, `false` for none), `jdtls`
  (`max_heap`, `jvm_dir`, `format_profile`, `install_hint`), `debug.attach_port`, `run_window.height`, `spring.enabled`,
  `warn`. A name which is none of these is reported.
- The plugin uses nothing of the config's `lua/utils`.
- What loads when does not change: a `.java` file or a Spring `application*.yml` / `.properties` loads it, nothing else.

**Not part of it.** Installing jdtls and the Mason packages stays the config's job.

**Sub-modules** (approved later the same day). The classes are in `project/`, `toolchain/`, `server/`, `run/` and
`spring/`, each with an `init.lua` which sets up its own; `Container.lua` only connects them. Run and debug share a
folder, since they need each other. The plugin's tests are in its `tests/`; the config's runner finds them.
