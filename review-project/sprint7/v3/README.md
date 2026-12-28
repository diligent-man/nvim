# Review v3: re-verification of v2 (Neovim config Sprint 7, Spring Boot)

## At a Glance

| | |
|---|---|
| Scope | The fixes of [v2](../v2/README.md): commit `6c2a400` and its diff |
| Code reviewed | `git archive` copies of `6c2a400` |
| Test baseline | `test_java_spring`: **13 passed, 0 failed**, 73 s. Nothing else was run |
| Verification | Temporary probes with the **real** jdtls and Spring server on generated Spring Boot 4.0.1 projects, offline; four mutated copies for the tests |
| Open findings | 🔴 0 · 🟠 0 · 🟡 0 · 🔵 3 |
| Reviewer wrote the code | No |

Severity: 🔴 High (exploitable hole, data loss, outage-level) · 🟠 Medium (real defect, limited blast radius) · 🟡 Low (minor, hardening) · 🔵 Info (intentional, trade-off). Status: `fixed`, `unchanged Info`.

## Overall Verdict

**The four findings of v2 are fixed and no new one was found. No High or Medium finding is open, so the rule of "Finishing a Task" is met.**

Typed keys are read while jdtls is busy, a restarted jdtls gets the classpath listener again, completion works as before for two projects, and nothing is raised when the editor quits or a server restarts with a request pending. The `sts/java*` requests, which v2 could not trigger, were seen and answered. What stays open is the three Info items of v1.

## Findings by Feature

Open findings only.

| Feature | 🔴 | 🟠 | 🟡 | 🔵 | Reviewed in |
|---|---|---|---|---|---|
| Spring Boot | 0 | 0 | 0 | 3 | [v1 spring-boot.md](../v1/spring-boot.md) |
| Platform, config and deployment | 0 | 0 | 0 | 0 | [v1 platform-config.md](../v1/platform-config.md) |
| **Total open** | **0** | **0** | **0** | **3** | |

**Carried, not in scope:** those listed in [v1](../v1/README.md), not probed.

## Feature × Category Matrix

Only the categories which the fixed findings touch. ✅ checked, no finding · ⚠️ Medium, Low or Info finding · ❌ High finding · n/a not applicable

| Category | Spring Boot |
|---|---|
| 2 End-to-end flow | ✅ |
| 5 Concurrency and idempotency | ✅ |
| 6 Error handling and resources | ✅ |
| 7 External integration | ✅ |
| 8 Performance | ✅ |
| 9 Design | ✅ |
| 11 Testing | ✅ |

## Remediation Priorities

None.

## Comparison with v2

| Finding | Result | Checked by |
|---|---|---|
| [SPR-8](../v2/README.md#spr-8) 🟠 | fixed | A mapped key every 0.3 s during the first open of two projects, a plain Java project open before them: 150 and 134 keys, longest wait 0.01 s, while each listener request still took 8.0 s. `.yml` and `.properties` of both complete afterwards |
| [SPR-9](../v2/README.md#spr-9) 🟡 | fixed | Two projects, `:LspRestart jdtls`, then `spring-boot-starter-data-jpa` added: both new jdtls clients were asked to remove and add a listener, and `spring.jpa.show-sql` completes |
| [TST-14](../v2/README.md#tst-14) 🟡 | fixed | Each of these makes a test fail: no `handlers` in `opts()` (2 tests), no `connect` (2), no disable before enable (1), a blocking wait in `ask` (2) |
| [DES-3](../v2/README.md#des-3) 🔵 | fixed | `preflight` is injected (read; the test without the package passes). Its side remark still holds: without the package a `yaml` file runs the whole check |
| [SPR-4](../v1/spring-boot.md#spr-4), [SPR-5](../v1/spring-boot.md#spr-5), [SPR-6](../v1/spring-boot.md#spr-6) 🔵 | unchanged Info | Left open, not probed again |

## What else was checked

The new way of waiting yields the coroutine of the request handler. Neovim 0.13.0 does start each server request's handler in one (`vim/lsp/rpc.lua:475`). In the probes, `coroutine.resume` was wrapped to record a coroutine which dies with an error; none did, and no `SERVER_REQUEST_HANDLER_ERROR` reached the messages or `lsp.log`.

| Case | Result |
|---|---|
| `:qa!` with a request pending | exit status 0 after 0.2 s, no error on screen or in `lsp.log` |
| `:LspRestart spring-boot` with a request pending | no error; the new server completes `.yml` |
| `:LspRestart jdtls` with a request pending | no error; the new jdtls gets the listener, `.yml` completes |
| `:LspRestart spring-boot` with two projects, nothing pending | both complete |
| `sts/java*`: hover, completion and definition on `server.shutdown` and its value | `sts.java.type`, `javadocHoverLink`, `javadoc` and `location` were asked of jdtls and answered; hover shows the enum constant, completion offers `graceful` and `immediate` |

## Experiments Run

All temporary, in copies under `/tmp`, since deleted. As before, the probe copy's `tests/sandbox.sh` laid a writable temporary overlay over `~/.m2/repository`.

| Experiment | Result |
|---|---|
| Keys on a first open; completion for two projects | SPR-8 fixed |
| `:LspRestart` of each server, then a new dependency | SPR-9 fixed |
| Quit and restarts with a request pending | no error |
| Hover, completion, definition in `.yml` and Java | `sts/java*` answered |
| Four mutations | TST-14 fixed |

## Review Limitations

- Offline, with only small generated Spring Boot 4.0.1 projects: no project of the user, no Gradle or multi-module build this time, no Spring Boot 2.x or 3.x.
- Of the `sts/java*` requests, the type search, the sub and super types, the code completions and `project/gav` were not seen.
- The request pending at quit and restart was the classpath listener; a pending `sts/java*` request goes through the same code and was not tried.
- A custom `@ConfigurationProperties` class of the generated project got no hover or completion in `.yml`. It was not examined, and no claim is made about it: no annotation processor was configured.
- `update_project_config` printed "Could not update project configuration: Internal error." as in v2, while the new dependency arrived all the same; its cause was not examined.
- `test_java_server` was not run, although `Container.lua` changed how `JdtServer` gets its preflight.
- The plan was not changed. The line for Task 7: `**Review:** [Sprint 7 v3](../../../review-project/sprint7/v3/README.md) (0 High, 0 Medium open)`.
