# Review v2: re-verification of v1 (Neovim config Sprint 7, Spring Boot)

## At a Glance

| | |
|---|---|
| Scope | The fixes of [v1](../v1/README.md): commit `5738e96` and its diff |
| Code reviewed | `git archive` copies of `5738e96`; line numbers are those |
| Test baseline | `test_java_spring` 9, `test_java_server` 27: **36 passed, 0 failed**, 805 s (the machine was also running the probes). Nothing else was run |
| Verification | Temporary probes with the **real** jdtls and Spring server on generated Spring Boot 4.0.1 projects, offline; four mutated copies for the tests |
| Open findings | 🔴 0 · 🟠 1 · 🟡 2 · 🔵 4 |
| Reviewer wrote the code | No |

Severity: 🔴 High (exploitable hole, data loss, outage-level) · 🟠 Medium (real defect, limited blast radius) · 🟡 Low (minor, hardening) · 🔵 Info (intentional, trade-off). Status: `NEW`, `fixed`, `unchanged Info`.

## Overall Verdict

**The High and both Medium findings of v1 are fixed. One Medium finding is open, so the rule of "Finishing a Task" is not met.**

With the real servers, two Spring projects get their own classpath in either order and when both are opened at once, and a plain Java project opened first no longer matters. `.yml` and `.properties` complete, `:SpringBoot` lists each project's own symbols, nothing listens on a port, and the error and the key press of the first open are gone. `SpringBridge` is a class with injected collaborators.

- [SPR-8](#spr-8) 🟠: on the first open of a Spring project the editor ignores the keys for about 8 seconds. v1 missed it: the plugin waited in the same way.
- [SPR-9](#spr-9) 🟡: after `:LspRestart jdtls` the Spring server gets no more classpath changes.
- [TST-14](#tst-14) 🟡: the tests stay green when the new routing is not wired in.

Both recommendations for SPR-8 and SPR-9 were tried in a probe and worked.

## Findings by Feature

Open findings only.

| Feature | 🔴 | 🟠 | 🟡 | 🔵 | Reviewed in |
|---|---|---|---|---|---|
| Spring Boot | 0 | 1 | 2 | 4 | [v1 spring-boot.md](../v1/spring-boot.md), new ones below |
| Platform, config and deployment | 0 | 0 | 0 | 0 | [v1 platform-config.md](../v1/platform-config.md) |
| **Total open** | **0** | **1** | **2** | **4** | |

**Carried, not in scope:** those listed in [v1](../v1/README.md), not probed.

## New findings

| ID | Severity | Status | Problem |
|---|---|---|---|
| [SPR-8](#spr-8) | 🟠 Medium | NEW | Typed keys wait about 8 s while the classpath listener is registered |
| [SPR-9](#spr-9) | 🟡 Low | NEW | `:LspRestart jdtls` ends the classpath updates of the Spring server |
| [TST-14](#tst-14) | 🟡 Low | NEW | No test fails without the `handlers` or the `connect` line |
| [DES-3](#des-3) | 🔵 Info | NEW | `SpringBoot` reaches into `server.preflight` |

<a id="spr-8"></a>
### SPR-8: the editor freezes on a first open

- **Severity:** 🟠 Medium
- **Categories:** 2 End-to-end flow, 8 Performance
- **Status:** NEW (present in `f9b26cc` too, through the plugin's own `vim.wait` of 8 s)
- **Location:** [`SpringBridge.lua:75-90`](../../../lua/plugins/java/SpringBridge.lua) (`ask` uses `request_sync`), `:21` (`TIMEOUT_MS = 8000`), used for `sts/addClasspathListener`

**Evidence.** A plain Java project open, then a Spring `application.yml`, a mapped key typed every 0.5 s:

```
longest waits: 7.7 7.2 6.7 6.2 5.7 ...   (second run: 7.6 7.1 6.6 ...)
jdtls 2 (one) sts.java.addClasspathListener 8004ms nil=true
```

The 8 s timeout also showed with two Spring projects opened one after the other (both of them), and with both at once: two requests of 8.0 s and 10.7 s, one inside the other (request times; keys were not typed in that run). It does not always happen: when jdtls was idle the answer took 6 to 160 ms.

**Problem.** jdtls queues the command behind the project import, and the editor waits for it inside the request handler, where typed keys are not read.

**Impact.** Right after opening a Spring project the editor seems hung for several seconds. Nothing is lost, the keys arrive afterwards, and completion works although the wait ends without an answer. The other `sts/java*` requests use the same blocking call: a slow jdtls would freeze the keys there too (not observed).

**Recommendation.** For `sts/addClasspathListener`, send the request without waiting and answer `vim.NIL` at once. **Tried: no key waited, completion works.** For the `sts/java*` requests, whose answer is needed, Neovim 0.13 runs server request handlers where they can `coroutine.yield()` (its own `window/showMessageRequest` does), so `ask` could wait without blocking (not tried).

<a id="spr-9"></a>
### SPR-9: a restarted jdtls gets no listener

- **Severity:** 🟡 Low
- **Categories:** 5 Concurrency, 6 Error handling and resources, 7 External integration
- **Status:** NEW
- **Location:** [`SpringBridge.lua:92-94`](../../../lua/plugins/java/SpringBridge.lua) (`listen` only ever enables)

**Evidence.** A Java file open, `:LspRestart jdtls`, then `spring-boot-starter-data-jpa` added to `pom.xml` and the project configuration updated:

| What was restarted | New jdtls asked for a listener | `spring.jpa.show` completes |
|---|---|---|
| `spring-boot` | yes | yes, `spring.jpa.show-sql` |
| `jdtls` | no | no items |
| `jdtls`, with `listen` sending `false` then `true` | yes | yes |

**Problem.** The Spring server is already listening, so the second "enable" does nothing, and the new jdtls never learns where to send the classpath.

**Impact.** Completion keeps the classpath from before the restart until the Spring server or the editor is restarted. `:LspRestart spring-boot` is enough.

**Recommendation.** In `SpringBridge`, when the start command comes from another jdtls client than the last one of that root, disable before enabling. **Tried in the form of the table's last line**, which toggles on every call.

<a id="tst-14"></a>
### TST-14: the wiring is not tested

- **Severity:** 🟡 Low
- **Categories:** 11 Testing
- **Status:** NEW (what is left of [TST-13](../v1/spring-boot.md#tst-13))
- **Location:** [`test_java_spring.py`](../../../tests/test_java_spring.py), [`SpringBoot.lua:44-62`](../../../lua/plugins/java/SpringBoot.lua)

**Evidence.** `test_java_spring` on mutated copies:

| Mutation | Result |
|---|---|
| `opts()` without `handlers = self.bridge:handlers()` | 9 passed |
| `on_init` without `self.bridge:connect(client)` | 9 passed |
| `setup()` without `self.bridge:setup()` | 1 failed |
| `partner` returns the first client | 1 failed |

**Problem and impact.** The bridge is tested on its own with fake clients. Without the first line SPR-1 is back, and without the second a Spring server which starts after its jdtls asked gets no classpath; the suite says nothing in both cases.

**Recommendation.** One test which takes `opts()` from the container's object and asserts that `server.handlers` holds the bridge's entries and that `on_init` calls `connect`.

<a id="des-3"></a>
### DES-3: a collaborator's collaborator

- **Severity:** 🔵 Info
- **Categories:** 9 Design
- **Location:** [`SpringBoot.lua:33-41`](../../../lua/plugins/java/SpringBoot.lua)

`setup()` calls `self.server.preflight:check()`: a dependency which `SpringBoot` uses is not among those it is given. Inject `preflight`. Because `setup()` runs for every `yaml` file, without the package the whole check now also runs for a `docker-compose.yml`, which by reading would include the Lombok download when there is no jar.

## Feature × Category Matrix

Only the categories which a finding touches. ✅ checked, no finding · ⚠️ Medium, Low or Info finding · ❌ High finding · n/a not applicable

| Category | Spring Boot | Platform, config |
|---|---|---|
| 1 Business logic | ⚠️ | n/a |
| 2 End-to-end flow | ⚠️ | ✅ |
| 3 Security | ✅ | n/a |
| 5 Concurrency and idempotency | ⚠️ | n/a |
| 6 Error handling and resources | ⚠️ | ✅ |
| 7 External integration | ⚠️ | n/a |
| 8 Performance | ⚠️ | n/a |
| 9 Design | ⚠️ | n/a |
| 11 Testing | ⚠️ | n/a |
| 12 Operations and build | ✅ | n/a |

## Remediation Priorities

1. [SPR-8](#spr-8) 🟠.
2. [SPR-9](#spr-9) and [TST-14](#tst-14) 🟡.

## Comparison with v1

| Finding | Result | Checked by |
|---|---|---|
| [SPR-1](../v1/spring-boot.md#spr-1) 🔴 | fixed | Real servers: two Spring projects in both orders and both at once, a plain project first; `.yml` and `.properties` of each answered by its own Spring server; symbols per project; `:LspRestart spring-boot` with two projects |
| [SPR-2](../v1/spring-boot.md#spr-2) 🟠 | fixed | No `SERVER_REQUEST_HANDLER_ERROR` in the messages of any run; at 80 columns the only key press asked for was for the offline error below |
| [SPR-3](../v1/spring-boot.md#spr-3) 🟠 | fixed | No listening socket, no MCP message; completion and `:SpringBoot RequestMappings` and `Beans` work without the web server |
| [SPR-7](../v1/spring-boot.md#spr-7) 🔵 | fixed | The README names `:SpringBoot` (read); the command works from `.yml` and Java buffers |
| [PRE-2](../v1/platform-config.md#pre-2) 🟡 | fixed | Package hidden, 80 columns, `.yml`, Java and `docker-compose.yml` first: one message, no key press |
| [TST-13](../v1/spring-boot.md#tst-13) 🟡 | fixed, rest in TST-14 | 4 new tests pass; mutations above |
| [SPR-4](../v1/spring-boot.md#spr-4), [SPR-5](../v1/spring-boot.md#spr-5), [SPR-6](../v1/spring-boot.md#spr-6) 🔵 | unchanged Info | Left open on purpose, not probed again |
| SPR-8, SPR-9, TST-14, DES-3 | new | above |

## Experiments Run

All temporary, in copies under `/tmp`, since deleted. As in v1, the copy's `tests/sandbox.sh` laid a writable temporary overlay over `~/.m2/repository`, and hid the package for PRE-2.

| Experiment | Result |
|---|---|
| Two Spring projects: one then two, two then one, both at once; plain first | SPR-1 fixed |
| Symbols and listening sockets | SPR-3 fixed |
| A key every 0.5 s during a first open, with and without waiting for the listener | SPR-8 |
| `:LspRestart` of each server, then a new dependency; with the toggle | SPR-9 |
| Package hidden | PRE-2 fixed |
| Four mutations | TST-14 |

## Review Limitations

- Offline. The server's request to `api.spring.io` fails in the sandbox and its error message asks for a key at 80 columns; that was not counted. It also made some remote calls of the probes fail, which were repeated.
- Only small generated Spring Boot 4.0.1 projects. No project of the user, no Gradle build, no multi-module build this time, no Spring Boot 2.x or 3.x.
- No `sts/java*` request was seen in the probes, so Java-type answers of the bridge (hover or completion which needs a type from jdtls) were only covered by the tests' fake clients.
- The pom change was applied with `update_project_config`, which also printed "Could not update project configuration: Internal error." in both the working and the failing case; its cause was not examined.
- SPR-8's waits were measured on a loaded machine (load 11 to 15); how often they occur on an idle one is not known.
- The plan was not changed. The line for Task 7: `**Review:** [Sprint 7 v2](../../../review-project/sprint7/v2/README.md)`.
