# Local Oracle Java build and test workflow

Use the checked-in wrapper from this project:

```sh
./gradlew javaToolchainInfo
./gradlew clean build controlledReleaseScenarios --no-daemon
```

The wrapper resolves installed JDKs afresh on every invocation with
`/usr/libexec/java_home -F -v 25` and `/usr/libexec/java_home -F -v 27`. It validates
the actual `java.specification.version`, `java.vendor=Oracle Corporation`, and
matching `javac` version before Gradle starts. A missing installation, wrong major,
or different vendor fails with an actionable diagnostic. Patch-version folders
are never configured in the build.

| Process or output | Local selection |
| --- | --- |
| Wrapper and Gradle daemon | Installed Oracle JDK 25 |
| Plugin, test, scenario harness, instrumentation and tool compilation | Oracle JDK 25, `--release 25`, `-Xlint:all -Werror` |
| Build-time scenario instrumenters (`JavaExec`) | Oracle JDK 25 |
| All Gradle `Test` tasks and their forked workers | Installed Oracle JDK 27 |
| Disposable Paper startup, shutdown, restart and crash recovery | Oracle JDK 27 |
| Every project-generated class file | Major 69, minor 0 (Java 25, no preview) |

`testJava27` aliases `test` and uses the same reports in `build/reports/tests/test/`.
The former `testJava26` task is retired. `testJavaToolchain` runs the Python JDK
guard regression suite as part of `build`; it launches shell/JDK probes but does
not compile Java sources. Python 3 must be installed for this verification task.

## Explicit installed homes and conflicting settings

To deliberately select a different installed Oracle patch, set
`ONE_MB_BUILD_JAVA_HOME` and/or `ONE_MB_TEST_JAVA_HOME`. On macOS, each omitted home
is discovered dynamically. Both selections undergo the same validation:

```sh
ONE_MB_BUILD_JAVA_HOME="$(/usr/libexec/java_home -F -v 25)" \
ONE_MB_TEST_JAVA_HOME="$(/usr/libexec/java_home -F -v 27)" \
  ./gradlew javaToolchainInfo
```

The shell's `JAVA_HOME` and `PATH` do not choose the local compiler or test runtime.
`scripts/run-controlled-scenarios.sh` shares the resolver, including direct
`--skip-build` calls, and rejects a `JAVA_BIN` pointing to another executable.

The wrapper supplies explicit `-Dorg.gradle.java.home` and installation-discovery
properties. These override stale project/user `gradle.properties` entries.
Protected command-line and JVM-environment overrides are rejected; JVM argument
files in environment options are also rejected because they could hide overrides.
The guard normalizes quotes and backslashes before checking protected property
names, covering forms that Java or wrapper option parsing would otherwise unquote.
Ordinary JVM memory flags remain supported. Automatic installation detection and
downloads are disabled, and discovery is restricted to the two validated homes.
Settings check the actual daemon home, vendor, major and effective selection
properties; the build checks the selected compiler/test toolchain paths as well.

Do not add `gradle/gradle-daemon-jvm.properties`: Gradle's daemon criteria take
precedence over `JAVA_HOME` and `org.gradle.java.home`, so this workflow rejects that
file before launch. Use `./gradlew`, including from IDE build commands; a direct
uninitialized Gradle invocation on this Mac fails rather than choosing another JDK.

The wrapper defaults to its canonical project root, even when
invoked by absolute path from another working directory. Under the Oracle policy,
`-p` and `--project-dir` are accepted only when their canonical directory is that
same root. Another build root is refused before Gradle starts, so a different
project's daemon criteria or settings cannot replace this project's checks. JDK
validation probes run before this argument guard. Mandatory root/JDK options are
placed before the user's arguments, so a `--` option terminator cannot hide them;
directory-looking task arguments after that terminator do not choose the build root.

These guards cover ordinary command-line options, environment options and stale
configuration. The build and init scripts, wrapper and installed JDK executables
remain trusted code; this workflow is not a sandbox against arbitrary malicious
changes to those files.

The configuration audit found no user-level `~/.gradle/gradle.properties`, daemon
criteria or IDE Gradle JVM override. This project has no Maven build. The old project cache
directory has a historical JDK patch in its name, but it is not a JDK selection and
is not changed. Shared JDK installations and user Gradle settings are not modified.

This policy applies automatically on macOS. Explicit Oracle home overrides opt
other POSIX hosts into it and require both homes when macOS discovery is unavailable.
GitHub CI installs Oracle 25 and 27 using floating major-version selectors and
passes the action-resolved homes through these overrides. Gradle and compilation
therefore use Oracle 25 while tests use Oracle 27. Controlled Paper scenarios also
use Oracle 27 when invoked with these homes. Hosted CI execution and the Windows launcher still need
their own verification.

## Build-tool compatibility

Gradle was upgraded from 9.6.1 to the minimum compatible 9.8.0 because
[Java 27 toolchains require Gradle 9.8.0 or newer](https://docs.gradle.org/current/userguide/compatibility.html).
Its distribution SHA-256 is pinned to the official published value. Shadow, JUnit,
Paper and the plugin's runtime dependencies retain their existing versions.

Gradle's Kotlin stdlib 2.4.10 JAR and module were added to strict dependency
verification. Both matched Maven Central's published SHA-1 sidecars; their SHA-256
values were recorded, and the JAR also matched the module's SHA-256. The repository
did not publish SHA-256 sidecars for these two files. Verification was never relaxed.
See Gradle's [toolchain configuration](https://docs.gradle.org/current/userguide/toolchains.html)
and [daemon criteria precedence](https://docs.gradle.org/current/userguide/gradle_daemon.html#sec:daemon_jvm_criteria).

## WalkThePlank build 033 verification on 2026-11-26

Gradle 9.8.0 resolved and validated these installed Oracle homes at invocation
time. The reported paths are evidence from this run. Future invocations continue
to discover the installed JDKs or use validated explicit overrides.

| Role | Observed executable or home | Version and vendor |
| --- | --- | --- |
| Gradle JVM | `/Library/Java/JavaVirtualMachines/jdk-25.0.5.1.jdk/Contents/Home` | `25.0.5.1+4-LTS-20`, Oracle Corporation |
| Plugin, test, scenario and tool compiler | `/Library/Java/JavaVirtualMachines/jdk-25.0.5.1.jdk/Contents/Home/bin/javac` | `25.0.5.1+4-LTS-20`, Oracle Corporation |
| Forked test JVM and disposable Paper | `/Library/Java/JavaVirtualMachines/jdk-27.0.1.1.jdk/Contents/Home/bin/java` | `27.0.1.1+4-22`, Oracle Corporation |

The compiler used `--release 25`. `verifyCompiledBytecode` checked all 418
project-generated classes, including the test and scenario outputs, for major
69 and minor 0. See [the Paper compatibility record](PAPER-26.3-MIGRATION.md#build-263-compatibility-review-on-2026-11-26)
for the exact server and integration verification.

## Mixed-working-tree verification on 2026-10-25

The initial verification below included the separate, uncommitted Paper 26.3
migration. Its test counts and Paper smoke results describe that working tree,
not the isolated JDK-only commit, which retains the Paper 26.2 baseline.

These are observed installation paths, not configuration defaults:

| Role | Observed home | Version | Vendor |
| --- | --- | --- | --- |
| Gradle and compiler | `/Library/Java/JavaVirtualMachines/jdk-25.0.5.0.3.jdk/Contents/Home` | `25.0.5.0.3+1-LTS-2` | Oracle Corporation |
| Test worker and Paper | `/Library/Java/JavaVirtualMachines/jdk-27.0.1.0.3.jdk/Contents/Home` | `27.0.1.0.3+1-2` | Oracle Corporation |

The compiler executable is `bin/javac` beneath the build home; Gradle and build
tools use its `bin/java`. The test worker and every Paper process use `bin/java`
beneath the test home. Gradle metadata normalizes the vendor display to `Oracle`;
the directly queried JVM vendor is `Oracle Corporation`.

The JUnit suite passed **328 tests across 81 classes**, with zero failures, errors,
or skips. Its worker identity test asserted the actual Oracle 27 major, vendor and
canonical home inside the forked JVM. The initial Python suite passed **24 tests**, covering
runtime input pins and toolchain validation/rejection, including paths with spaces,
wrong vendors/majors, missing installations, conflicting JVM arguments and daemon
criteria. A real `JAVA_TOOL_OPTIONS=-Xmx256m` probe also passed.

Bytecode verification passed for **418 generated classes**: 304 plugin, 91 test,
14 scenario harness, four instrumentation and five instrumenter classes. Every
class had major 69 and minor 0. Strict compilation, archive metadata, dependency
verification, documentation drift, production/scenario isolation and independent
instrumented-JAR reproducibility checks passed.

The complete `clean build controlledReleaseScenarios javaToolchainInfo` invocation
passed. Paper **26.3 build 175 STABLE** ran all four server processes on the selected
Oracle 27 installation. The two-start scenario passed PlaceholderAPI absence and
presence, component/container/PDC round trips, reload, terminal disable, durable
restart state, clean shutdown and port release. The forced
`config.after_runtime_commit` halt exited **97** as required; recovery restarted and
shut down cleanly. Every SQLite evidence check reported schema 4 and `quick_check=ok`.

A final `build testJava27 javaToolchainInfo javaToolchains --offline --warning-mode all`
also passed using an isolated temporary Gradle home containing deliberately stale
`org.gradle.java.home`, installation paths/fromEnv, and enabled detection/download
properties, plus a missing shell `JAVA_HOME` and a conflicting project-property
environment variable. The validated Oracle 25/27 paths still won; Gradle reported
both auto-detection and auto-download **Disabled** and listed only those two JDKs.
No Kotlin-script or Gradle deprecation warnings remained. The production JAR and
both scenario JARs stayed byte-identical to the artifacts exercised by Paper.
Real wrapper invocations also rejected missing/wrong test JDKs, protected `-D`/`-P`
overrides and hidden JVM argument files before Gradle could build.

Current local reports are in `build/reports/tests/test/`,
`build/reports/java-toolchain/review-build.log`,
`build/reports/java-toolchain/review-overrides.log`, and the two scenario directories
under `build/controlled-scenarios/*/scenario-logs/`. A future `clean` removes these
generated reports.

This was local development verification with the existing uncommitted changes
preserved. No commit, push, release freeze, deployment or other-server sync was
performed. CI and Windows were not run. Real-player gameplay, multiplayer GUI
abuse, live reward providers and hardware power-loss behavior remain outside the
automated suite, as documented in the acceptance checklist.

## Review follow-up on 2026-10-25

The review covered the working-tree JDK setup against the Oracle 25/27 requirements,
including the incoming Oracle CI configuration. All changes stayed local.

| Review axis | Finding | Fix |
| --- | --- | --- |
| Spec | `-p` or a foreign working directory could select another project's Java 27 daemon criteria before this project's settings checks. Appended mandatory options were also ineffective after `--`. | Anchor the wrapper to its canonical root, validate every supported explicit project-directory form, and put mandatory options before the user's arguments. Arguments after `--` cannot select a root. |
| Spec | Raw option checks missed quoted/escaped property names that the wrapper later normalized. Final fixed properties still protected some values, so this was a rejection gap, not proof of every JDK-selection bypass. | Normalize quotes/backslashes for validation without changing the actual arguments. |
| Standards | Help/comments described the Java 25 portable fallback as current CI, although CI now supplies Oracle 25/27. | Describe it as an unconfigured non-macOS invocation; preserve the Oracle CI workflow. |

Seven added regression tests cover the reproduced gaps. The full Python suite now
passes **31 tests**. These include every supported `-p`/`--project-dir`
form, canonical/symlink/relative roots, missing/foreign paths, quoting/escaping,
per-invocation state reset, foreign working directories and `--` placement.

The mixed-working-tree clean build and full Java suite passed again: **328 tests**, no failures, errors
or skips, and **418 classes** at Java 25 major 69/minor 0. Both controlled Paper
scenarios passed again on Oracle 27, including exit 97 and clean recovery.

A final real Gradle invocation from a foreign directory with Java 27 daemon criteria
also passed with a `--` separator and an isolated Gradle home containing stale Java
homes, installation paths, fromEnv settings, enabled detection/download properties,
and a daemon JVM argument attempting to enable downloads. A conflicting project
environment property and invalid shell `JAVA_HOME` were also present. Gradle still
reported Oracle 25 for itself/compiler, Oracle 27 for tests, and disabled detection
and downloads. The test alias, expanded Python suite and documentation checks passed.
Actual wrapper calls rejected foreign roots and normalized protected-property
overrides. A stale init script attempting to change the compiler toolchain after
evaluation was independently rejected by Gradle's finalized language-version property.

No unresolved findings remained in the reviewed settings/argument paths. Arbitrary
trusted code changes, hosted CI execution and Windows remain outside this verification.

## Isolated JDK-only commit verification on 2026-10-25

The staged JDK changes were exported to `build/jdk-commit-check/` and built
independently of the remaining working-tree changes. This snapshot retains
Paper 26.2 build 84, plugin build 031, the original dependency lockfile and
production/scenario sources. Only the required Kotlin 2.4.10 verification entries
were added. The Paper 26.3 migration remains outside this commit.

`./gradlew clean build javaToolchainInfo --no-daemon` passed with strict dependency
verification: **323 JUnit tests across 81 classes**, zero failures/errors/skips,
and **24 Python toolchain guard tests** through the dedicated `testJavaToolchain`
task. All **417 generated classes** had major 69/minor 0: 304 plugin, 91 test,
13 scenario harness, four instrumentation and five instrumenter classes. Archive,
release-documentation drift, production/scenario isolation and instrumenter
reproducibility checks passed. The actual Oracle compiler, Gradle and test JVM
identities matched the installation table above.

The initial offline attempt lacked older dependency metadata in the default
cache. Validation used an isolated Gradle home assembled from existing caches,
with a metadata refresh under strict verification; JDK downloads remained disabled.
Its log is `/private/tmp/walktheplank-jdk-staged-build.log`, with test reports in
`build/jdk-commit-check/build/reports/tests/test/`. These are disposable local files.

This isolated snapshot did not rerun the Paper 26.2 server scenarios. The completed
Oracle 27 Paper startup/recovery tests above apply to the mixed Paper 26.3 working
tree. Hosted CI, Windows and human gameplay acceptance remain unverified. The
local commit contains only the JDK setup and review fixes; unrelated working-tree
changes remain unstaged. No push, deployment or server synchronization is part
of this commit workflow.

## Active Paper 26.3 build 222 verification on 2026-10-25

The active migration now targets the latest reviewed Paper 26.3 **STABLE build 222**,
with matching API, runtime floor and SHA-256-pinned server input. The normal command
`./gradlew clean build controlledReleaseScenarios javaToolchainInfo --no-daemon`
passed on the installed Oracle 25/27 pair without any temporary runner patch.

All 328 JUnit tests and 34 Python checks passed, and all 418 generated classes
were Java 25 major 69/minor 0. All four Paper processes used Oracle 27 with exact
Paper/API build 222. The two-start and forced-exit-97 recovery scenarios passed,
including metadata round trips, clean shutdown/port release and schema-v4 SQLite
`quick_check=ok`. The runner permanently accepts only the documented exact OSHI
notice on macOS 27.0/27.0.1; regression tests prove other warnings remain visible.
No allowance for outdated Paper releases was added.

See [the current migration record](PAPER-26.3-MIGRATION.md) for the verified build
identity, API review and remaining human/CI/Windows limitations. Development logs
are in `build/reports/paper263-build222/`; clean committed-artifact verification
is recorded separately after the local commit. No push or deployment is part of
this workflow. Earlier Paper 26.2 and build-175 evidence above remains historical.

### Committed production smoke test, 2026-10-25

The unchanged production JAR from commit
`7d719fabfb99c3f58f2fbd4fff3e3a960f01586d` (`sourceDirty=false`, Java 25 target)
passed a separate disposable-server smoke test on Paper **26.3 build 222 STABLE**.
Both JVMs used dynamically resolved Oracle `27.0.1.0.3+1-2`, vendor
`Oracle Corporation`; no rebuild or JDK download was needed. Cold startup, clean
restart, **29 command checks** and plugin reload in both JVMs passed. Both clean
shutdowns exited **0**, released their ports and left schema-v4 SQLite databases
with `quick_check=ok`. No unexpected warnings or errors were found.

See [the production smoke record](PAPER-26.3-MIGRATION.md#committed-production-smoke-test-2026-10-25)
for the artifact checksum, observed runtime path, command coverage and limitations.
Detailed local evidence is in `build/reports/production-smoke-7d719fa-paper263-222/`
and is removed by a future root `clean`. Real-player gameplay, GUI interactions
and external provider integrations were not exercised. Unrelated changes were
preserved; no push, deployment or normal-server synchronization occurred.
