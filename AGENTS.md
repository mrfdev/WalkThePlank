## Agent skills

### Issue tracker

Issues are tracked in GitHub Issues for `mrfdev/WalkThePlank`. See `docs/agents/issue-tracker.md`.

### Domain docs

This repository uses a single-context domain-doc layout. See `docs/agents/domain.md`.

## Local Java build and test workflow

- Use `./gradlew` for normal builds on this Mac. It resolves installed homes with
  `/usr/libexec/java_home -F -v 25` and `/usr/libexec/java_home -F -v 27` on every
  invocation, then validates each actual Java major, `Oracle Corporation` vendor,
  and matching `javac`. Never store patch-version installation paths in build setup.
- Gradle 9.8.0, all `JavaCompile` tasks (plugin, tests, and scenario sources), and
  build-time Java tools use Oracle JDK 25. All compilation targets Java 25 with
  `--release 25`; preserve `-Xlint:all -Werror`.
- Every local `Test` task and its forked JVMs use Oracle JDK 27. The disposable
  Paper runner also uses Oracle JDK 27, including recovery restarts and direct
  `--skip-build` invocations. `testJava27` aliases `test`; `testJava26` is retired.
- Only installed JDKs are allowed. Automatic JDK detection/downloads are disabled
  for this policy. Missing or mismatched Oracle installations must fail clearly.
  `ONE_MB_BUILD_JAVA_HOME` and `ONE_MB_TEST_JAVA_HOME` may select another installed
  Oracle 25/27 pair; both overrides undergo the same validation. On another host,
  setting either override opts into this policy. GitHub CI supplies both homes from
  Oracle `setup-java` outputs using floating major selectors 25 and 27.
- The wrapper controls `JAVA_HOME` and protected Gradle selection properties,
  rejects conflicting CLI/environment JVM properties, and overrides stale Gradle
  properties. Protected-option checks normalize quotes and backslashes before
  validation so option parsing cannot hide a protected property name. Settings
  verify the actual daemon home, version, and vendor. Remove
  stale `gradle/gradle-daemon-jvm.properties` rather than bypassing that guard.
  Never re-enable downloads or substitute the shell's default Java.
- The wrapper defaults to its canonical project root, including when invoked
  from another working directory. Under the Oracle policy, `-p` and
  `--project-dir` may name that same canonical root; another build root is rejected
  before Gradle starts. Mandatory root/JDK options precede any `--` option terminator.
  These checks cover ordinary options and stale configuration, not arbitrary edits to
  trusted build/init scripts or installed JDK executables.
- Run `./gradlew javaToolchainInfo` to inspect resolved paths, versions, and vendors.
  `testJavaToolchain` runs the Python 3 JDK guard regressions as part of `build`.
  The normal local verification command is
  `./gradlew clean build controlledReleaseScenarios --no-daemon`. This supports an
  uncommitted development tree; `freezeCandidate` separately requires clean Git
  state. Preserve existing work, and do not commit, push, or deploy during a local
  toolchain-only task.
- Record compiler/test evidence, bytecode target, and verification limitations in
  [the Java toolchain build documentation](docs/JAVA-TOOLCHAIN.md). Keep
  [controlled scenario instructions](docs/CONTROLLED-SCENARIOS.md) consistent.

## Paper target updates

- The active target is Paper 26.3 STABLE. Resolve the latest STABLE build from the
  official Fill version build list when updating, then pin the exact API/server
  build and verified SHA-256 values. Current reviewed build: 263. Normal builds
  reuse those pins rather than floating to an unreviewed later build.
- Use the live Paper documentation index and exact published API sources/Javadocs
  for compatibility review. Update dependency locks, runtime-floor tests and
  active documentation together; preserve dated historical evidence.
- Run the normal clean build and controlled two-start/exit-97 recovery gate with
  Oracle 25 compilation and Oracle 27 test JVMs. Only the exact OSHI codename
  notice on the documented macOS versions is allowed; other warnings still fail.
  Local verification never implies deployment or human gameplay acceptance.
