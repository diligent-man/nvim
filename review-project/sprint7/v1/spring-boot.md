# Spring Boot (Sprint 7 review v1)

[Back to the README](README.md)

## Overview

**Scope.** [`SpringBoot.lua`](../../../lua/plugins/java/SpringBoot.lua), [`SpringBundle.lua`](../../../lua/plugins/java/SpringBundle.lua), the `spring-boot.nvim` spec in [`init.lua`](../../../lua/plugins/java/init.lua), the wiring in [`Container.lua`](../../../lua/plugins/java/Container.lua), and [`test_java_spring.py`](../../../tests/test_java_spring.py), as at `76003e0`. Plugin files (`spring-boot.nvim` at `9880be4`, `nvim-jdtls`) are cited by their path inside the plugin.

**Assumption.** Several projects are opened in one editor (the design says "one server per project", and `Source/Java` holds many).

**Flow.** A `java`, `yaml` or `jproperties` buffer loads the plugin. `SpringBoot:root_dir` keeps the plugin's gate, takes the project's folder, checks its build files for Spring, starts jdtls unattached for a configuration file, and lets the Spring server start. jdtls imports the project and asks the editor to run `vscode-spring-boot.ls.start`; the editor tells the Spring server to listen; the server registers a classpath listener in jdtls; jdtls sends the classpath back through the editor.

**What works, checked with the real jdtls and Spring server** on a Spring Boot 4.0.1 project resolved offline:

| Case | Result |
|---|---|
| `application.yml` opened first, no Java file | `port` and 16 more items |
| Java file first, then `.yml` | works; symbol query `@/` returns `@/hello -- GET` |
| `application.properties` opened first, then the `.yml` | both work (`server.port` and 16 more) |
| Multi-module build (aggregator, `lib`, `web`), `web`'s `.yml` first | works; one jdtls and one Spring server at the aggregator |
| A new `application.yml`, after `:w` | works |
| A plain Java project; `docker-compose.yml` | no Spring server, no message |
| After `:qa!` | no Java process left within 1 s |

## Findings Summary

| ID | Severity | Status | Problem |
|---|---|---|---|
| [SPR-1](#spr-1) | 🔴 High | NEW | With a second Java project in the editor, a Spring project gets no classpath: no completion, no message |
| [SPR-2](#spr-2) | 🟠 Medium | NEW | Every first open of a Spring project shows `SERVER_REQUEST_HANDLER_ERROR` from jdtls and waits for a key |
| [SPR-3](#spr-3) | 🟠 Medium | NEW | The Spring server opens an unauthenticated MCP endpoint nobody asked for, and its announcement waits for a key |
| [TST-13](#tst-13) | 🟡 Low | NEW | No test reaches the classpath handshake: the suite is green with SPR-1 and SPR-2 |
| [SPR-4](#spr-4) | 🔵 Info | NEW | Each Spring project costs about 1.9 GB until the editor quits; a `.yml` alone starts jdtls |
| [SPR-5](#spr-5) | 🔵 Info | NEW | A new `application.yml` has no completion until it is saved |
| [SPR-6](#spr-6) | 🔵 Info | NEW | Spring which comes only through a dependency outside the project's folder is not seen |
| [SPR-7](#spr-7) | 🔵 Info | NEW | The README does not name `:SpringBoot`, the command for bean and endpoint symbols |

---

<a id="spr-1"></a>
## SPR-1: a second project gets no classpath

- **Severity:** 🔴 High. The sprint's feature stops working, silently, in an ordinary session, and one project's classpath is handed to another project's server.
- **Categories:** 1 Business logic, 2 End-to-end flow, 5 Concurrency, 7 External integration
- **Status:** NEW
- **Location:** `spring-boot.nvim` `lua/spring_boot/util.lua:28-45` (`get_client` and `get_spring_boot_client` return `clients[1]`), `lua/spring_boot/jdtls.lua:4-6`; wired without any pairing in [`Container.lua:235-250`](../../../lua/plugins/java/Container.lua) and [`init.lua:14`](../../../lua/plugins/java/init.lua)

**Evidence.** Real servers, the plugin's two forwarding functions wrapped to log the client they use.

Two Spring projects, `one/` then `two/`, in one repository:

```
one yml: 17 items        two yml: 0 items after 60 s
clients: 1 jdtls one, 2 spring-boot one, 3 jdtls two, 4 spring-boot two
23.5 to boot  enableClasspathListening   client=2
23.6 to jdtls addClasspathListener       client=1
23.7 to boot  classpath .../two-1/one    client=2
46.9 to boot  enableClasspathListening   client=2     <- asked for by project two's jdtls
```

Spring server 4 is never told to listen.

A plain Java file first, then a Spring project's `application.yml`:

```
clients: 1 jdtls plain, 2 jdtls app, 3 spring-boot app
14.9 to jdtls addClasspathListener       client=1     <- the plain project's jdtls
14.9 to boot  classpath .../plain        client=3     <- the app's server gets the plain project's classpath
app yml: 0 items after 60 s
```

**Problem.** The plugin assumes one jdtls and one Spring server. This config runs one of each per project, and nothing pairs them.

**Impact.** Only the first Java project of a session can have Spring completion, and if that is not a Spring project, none has. Symbols and Java-file support of the other projects depend on the same classpath (inferred, not measured). Messages stay empty about it. Restarting the editor with the Spring project first is the only way round.

**Recommendation** (not tried). Pair the clients by `root_dir`, in a class of this config injected with a client lookup:

- `sts/addClasspathListener`, `sts/removeClasspathListener` and the `sts/java*` requests come with the Spring client's `ctx.client_id`: give them as `server.handlers` in `opts()` and send them to the jdtls of the same root.
- Remember that client in the callback command, so that classpath events go back to it.
- `vscode-spring-boot.ls.start` comes with the jdtls `ctx.client_id`: enable listening on the Spring client of that root, also when that client starts later.
- The settings push after a classpath event has to take the same client.

One Spring server for all projects would not be enough: the listener would still be registered in one jdtls only. Add a test with two projects and a stand-in which records which client got the request.

---

<a id="spr-2"></a>
## SPR-2: an error and a key press on every first open

- **Severity:** 🟠 Medium
- **Categories:** 2 End-to-end flow, 6 Error handling, 7 External integration
- **Status:** NEW
- **Location:** `spring-boot.nvim` `lua/spring_boot.lua:87-91` (the command returns nothing) and `:58-66` (its own handler is left out when nvim-jdtls is there); `nvim-jdtls` `lua/jdtls.lua:854-871` returns the `nil` as the answer

**Evidence.** In every run with a resolved Spring project, yml first or Java first:

```
LSP[jdtls]: Error SERVER_REQUEST_HANDLER_ERROR: '.../lua/vim/lsp/rpc.lua:480: method "workspace/executeClientCommand": either a result or an error must be sent to the server in response'
```

At 80 columns it stops at "Press ENTER or type command to continue". jdtls writes the same as an exception to its log.

**Problem.** A JSON-RPC request is answered with neither a result nor an error.

**Impact.** The first impression of each Spring project is an error with a traceback-like text which blocks the keys. Completion works all the same.

**Recommendation.** After `setup()`, wrap `vim.lsp.commands["vscode-spring-boot.ls.start"]` so that it returns `vim.NIL`. **Tried in the probe: no message, completion works.** By reading, not run: where no Spring server exists yet or at all, the same command reaches `util.boot_execute_command` (`util.lua:67-85`), which yields outside a coroutine; the wrapper of SPR-1's fix should not call it there.

---

<a id="spr-3"></a>
## SPR-3: an MCP endpoint nobody asked for

- **Severity:** 🟠 Medium
- **Categories:** 3 Security, 12 Operations
- **Status:** NEW
- **Location:** [`SpringBoot.lua:28-38`](../../../lua/plugins/java/SpringBoot.lua) passes no `jvm_args`; the server's own `application.properties` has `spring.ai.mcp.server.enabled=true`, `server.port=0`, `server.address=localhost`

**Evidence.**

- Each Spring server listens on a random port of `127.0.0.1`. An `initialize` with no credentials succeeds; `tools/list` returns 18 tools, among them `getResolvedProjectClasspath`, `getProjectList`, `getRequestMappings`, `getBeanDetails` and `getProjectDiagnostics`; `getProjectList` answered with the project's name and Java version.
- The same `initialize` with `Origin: http://evil.example` and a foreign `Host` also gets status 200.
- `LSP[spring-boot] Embedded Spring Tools MCP server started at port: N` stops an 80 column editor at "Press ENTER" while jdtls starts.
- In VS Code the setting `boot-java.ai.mcp-server-enabled` is off by default (the package's `package.json`).

**Problem.** The server's packaged default is on, and nothing here turns it off.

**Impact.** Any local process, also of another user of the machine, can read the structure of the open project. Because `Origin` and `Host` are not checked, a web page could reach it by DNS rebinding after finding the port (not tried). It is loopback only, and the tools seen are queries.

**Recommendation.** Pass `jvm_args = { "-Dspring.main.web-application-type=none" }` from `opts()`. **Tried: no listening port, no message, completion works** (symbols were not checked with it). `-Dspring.ai.mcp.server.enabled=false` alone left the port and the message.

---

<a id="tst-13"></a>
## TST-13: nothing tests the handshake

- **Severity:** 🟡 Low
- **Categories:** 11 Testing
- **Status:** NEW
- **Location:** [`test_java_spring.py`](../../../tests/test_java_spring.py)

**Evidence.** Its 5 tests pass. The jdtls stand-in never asks for a client command and never gets a classpath listener; `test_spring_jars_are_bundled` checks one jar name; no test has two projects or asks for a completion.

**Problem and impact.** The part which makes completion work, the forwarding between the two servers, is not exercised, so SPR-1 and SPR-2 passed the suite.

**Recommendation.** Let the stand-in send `workspace/executeClientCommand` and record the commands it receives; assert the answer and, with two projects, the client.

---

<a id="spr-4"></a>
## SPR-4: processes and memory

- **Severity:** 🔵 Info
- **Categories:** 8 Performance

Measured resident memory per Spring project: jdtls 1.4 to 1.5 GB, Spring server 340 to 400 MB (limits `-Xmx4G` and `-Xmx1G`). Two projects: about 3.8 GB. Opening only `application.yml` starts both, as the plan says. All end with the editor.

Start cost is small: loading `spring-boot.nvim` 33 ms; the first open of a plain `yaml` file 364 ms in all, with no server started (how much of it is this sprint's was not measured); the dependency check on a copy of the `so-main` build files (397 `pom.xml`, 12 of them name Spring Boot) 12 to 16 ms.

<a id="spr-5"></a>
## SPR-5: a new file before its first save

- **Severity:** 🔵 Info
- **Categories:** 2 End-to-end flow

The Spring server attaches to an unsaved new `application.yml`, but jdtls waits for the save ([`JdtServer.lua`](../../../lua/plugins/java/JdtServer.lua), `start_on_save`), so there are no items and nothing says why. After `:w` completion works. In a project where a Java file is already open this does not apply (by reading).

<a id="spr-6"></a>
## SPR-6: Spring which the build files do not name

- **Severity:** 🔵 Info
- **Categories:** 1 Business logic

`has_dependency` looks for `spring-boot` or `springframework.boot` in the build files under the project's folder. For a module which gets Spring only through a dependency beside it (its own `pom.xml` names neither) it answered `false` for that module's folder. In a reactor the root is the aggregator, so the sibling is read; a parent or platform outside the folder is not. No Spring server starts then, and nothing says so. This is the rule of the plan.

<a id="spr-7"></a>
## SPR-7: symbols are not documented

- **Severity:** 🔵 Info
- **Categories:** 12 Operations

The design's goal "bean and endpoint symbols" is served by the plugin's `:SpringBoot` command. The README's Java section does not name it, and no key of `<leader>j` runs it.

## Checked without a finding

- **Design.** `SpringBoot` and `SpringBundle` are classes with injected collaborators; only `Container.lua` names concrete classes and plugins. `SpringBundle` joined the providers without a change to `ServerConfig` or `Preflight`'s loop, as the plan's check for open/closed asks.
- **Java for the server.** `java_cmd` is the newest JDK's.
- **Errors in a plain project.** None: no message, no client.
