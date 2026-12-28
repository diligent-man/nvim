# Review v1: Neovim config Sprint 7 (Task 7, Spring Boot)

## At a Glance

| | |
|---|---|
| Stack | Neovim v0.13.0 config in Lua; tests in Python driving a real editor inside `bwrap`; `spring-boot.nvim` `9880be4`, `vscode-spring-boot-tools` 2.2.0, jdtls 1.64.0 |
| Scope | Task 7 of the [plan](../../../docs/superpowers/plans/2026-12-27-java-dev.md), commit `f9b26cc`, range `6190067..f9b26cc`, read as it is at `76003e0` |
| Code reviewed | A `git archive` copy of `76003e0`; line numbers are those |
| Test baseline | `test_java_spring` 5, `test_plugins` 9, `test_java_server` 27: **41 passed, 0 failed**, 449 s. The rest of the suite was not run |
| Verification | Temporary probes in the sandbox with the **real** jdtls and Spring server, on Spring Boot 4.0.1 projects resolved offline |
| New findings | 🔴 1 · 🟠 2 · 🟡 2 · 🔵 4 |
| Reviewer wrote the code | No |

Severity: 🔴 High (exploitable hole, data loss, outage-level) · 🟠 Medium (real defect, limited blast radius) · 🟡 Low (minor, hardening) · 🔵 Info (intentional, trade-off). Status: `NEW`.

## Overall Verdict

**One High and two Medium findings are open, so the rule of "Finishing a Task" is not met.**

For one Spring project in an editor the feature does its job: the real jdtls hands the Spring server the classpath, `application.properties` and `application.yml` complete, the `.yml` also when a Java file is opened first, also in a multi-module build, a plain project is left alone, and nothing runs after quitting. The two classes follow the design rules.

- [SPR-1](spring-boot.md#spr-1) 🔴: with a second Java project open, Spring completion is silently dead. The plugin takes the first client of each kind, and this config has one per project.
- [SPR-2](spring-boot.md#spr-2) 🟠: each first open of a Spring project shows an error from jdtls and waits for a key.
- [SPR-3](spring-boot.md#spr-3) 🟠: the Spring server opens an unauthenticated MCP endpoint on localhost and announces it.

The tests use a stand-in for jdtls and could see none of the three ([TST-13](spring-boot.md#tst-13)).

## Findings by Feature

| Feature | 🔴 | 🟠 | 🟡 | 🔵 | File |
|---|---|---|---|---|---|
| Spring Boot | 1 | 2 | 1 | 4 | [spring-boot.md](spring-boot.md) |
| Platform, config and deployment | 0 | 0 | 1 | 0 | [platform-config.md](platform-config.md) |
| **Total new** | **1** | **2** | **2** | **4** | |

**Carried, not probed:** JDT-6 🟡; Info: EDT-4, EDT-5, JDT-3, JDT-5, JDT-8, SRV-2, SRV-3, SRV-5, LOM-3, LOM-4, JDK-1, ROOT-4, ROOT-9, ROOT-10, BLD-1, BLD-2, RUN-6, RUN-7, DBG-3, DBG-4, RUN-9. The findings of [Sprint 6 v1](../../sprint6/v1/README.md), and TRM-1 and RUN-8 of [Sprint 5 v2](../../sprint5/v2/README.md), were addressed in later commits; their re-verification is not part of this review.

## Feature × Category Matrix

✅ checked, no finding · ⚠️ Medium, Low or Info finding · ❌ High finding · n/a not applicable

| Category | Spring Boot | Platform, config |
|---|---|---|
| 1 Business logic | ❌ | n/a |
| 2 End-to-end flow | ❌ | ⚠️ |
| 3 Security | ⚠️ | ✅ |
| 4 Transactions and data | n/a | n/a |
| 5 Concurrency and idempotency | ❌ | n/a |
| 6 Error handling and resources | ⚠️ | ⚠️ |
| 7 External integration | ❌ | ✅ |
| 8 Performance | ⚠️ | ✅ |
| 9 Design | ✅ | ✅ |
| 10 Language idioms | ✅ | ✅ |
| 11 Testing | ⚠️ | ✅ |
| 12 Operations and build | ⚠️ | ✅ |

## Remediation Priorities

1. [SPR-1](spring-boot.md#spr-1) 🔴, with a two-project test.
2. [SPR-2](spring-boot.md#spr-2) and [SPR-3](spring-boot.md#spr-3) 🟠: a few lines each; both fixes were tried in a probe.
3. [TST-13](spring-boot.md#tst-13), together with 1 and 2.
4. [PRE-2](platform-config.md#pre-2) 🟡.

## Comparison with Sprint 6 v1

| Finding | Result |
|---|---|
| SPR-1 to SPR-7, TST-13, PRE-2 | new |
| Carried findings above | unchanged, not probed |

Nothing was upgraded or refuted.

## Experiments Run

All temporary, in a copy under `/tmp`, since deleted. In that copy `tests/sandbox.sh` was changed to lay a writable temporary overlay over `~/.m2/repository` (jdtls resolved nothing from the read-only mount; the real repository was not written) and, for PRE-2, to hide the package.

| Experiment | Result |
|---|---|
| `.yml`, `.properties` and Java first, with the handshake logged | works; SPR-2 |
| Two Spring projects; a plain Java project before a Spring one | SPR-1 |
| 80 columns, `mode()` while starting | SPR-2, SPR-3 |
| Listening sockets; MCP `initialize`, `tools/list`, `getProjectList`; foreign `Origin` | SPR-3 |
| MCP off; no web server; the command returning `vim.NIL` | the fixes of SPR-2 and SPR-3 |
| Multi-module build; new unsaved `.yml`; `:qa!` | works; SPR-5; no process left |
| Package hidden | PRE-2 |
| Memory, plugin load time, dependency check on the `so-main` build files | SPR-4 |
| A module with Spring only through a sibling | SPR-6 |

## Review Limitations

- Offline: no artifact was downloaded, and the server's requests to `api.spring.io` failed (their message was left out of the findings). Whether it sends such requests unasked with a network, and what they carry, was not examined.
- Only small generated projects on Spring Boot 4.0.1 were run. No project of the user was copied or opened; only their layout and build files were read. Gradle, Spring Boot 2.x and 3.x, and Java older than 25 as the project's version were not tried.
- The import of `so-main`, `:LspRestart` with a running Spring server, and the two-project case with the Spring project first and a plain one second were not run.
- The machine was loaded (load 10 to 19, the user working in the same tree). The classpath reached the Spring server about 25 s after the first open.
- The fix for SPR-1 was not tried.
- The plan was not changed, as asked. The line for Task 7: `**Review:** [Sprint 7 v1](../../../review-project/sprint7/v1/README.md)`.
