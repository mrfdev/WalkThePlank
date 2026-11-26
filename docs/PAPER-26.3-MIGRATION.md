# Paper 26.3 stable compatibility

WalkThePlank build 033 targets **Paper 26.3 build 263 STABLE**. The compile API,
minimum runtime build and disposable test server use that exact build. The
earlier build-222 and build-175 results below describe their respective artifacts.

Historical migration verification was completed on 2026-10-11. The JDK versions and results below describe that run; the current local Oracle 25/27 workflow is documented in [Java toolchain setup and verification](JAVA-TOOLCHAIN.md). The Minecraft target remains **26.3**. The plugin identity stays
`InfinityParkour`, with the same data directory, configuration, permissions and SQLite schema v4.

## Build 263 compatibility review on 2026-11-26

Paper's Fill API identified build 263 as the latest published build and the latest
STABLE build at the time of review.
[Fill build list](https://fill.papermc.io/v3/projects/paper/versions/26.3/builds) ·
[Build 263 record](https://fill.papermc.io/v3/projects/paper/versions/26.3/builds/263)

| Input | Verified identity |
| --- | --- |
| Paper server | `26.3-263-main@894b2e1`, published `2026-11-26T11:36:06Z` |
| Server SHA-256 | `949a1b05063d5bfd9ca324509d1d4726f2051e5bc81bc5f6f5d96f56f3a6e392` |
| API / runtime floor | `26.3.build.263-stable` / Paper 26.3 build 263 |
| API JAR SHA-256 | `703db04762b706a21e648d19d03cbc376d0cb841df8e1caf70bcf7bdbf75f652` |
| API module SHA-256 | `6373702a8838fefb8a4036718234f9fefa6889771c6c6150266d05d2cd808cc6` |
| Exact source JAR SHA-256 | `784a4ef47af23bf66543652334c86db97d7463feb676688c6702c552847fcb5b` |
| Exact Javadoc JAR SHA-256 | `dce878c98144d869d9d7708cd0c65259030ac981c64f92278964f1c26e46bed2` |

The live documentation index led to the current lifecycle, scheduler,
plugin descriptor and server configuration guidance.
[Documentation index](https://docs.papermc.io/llms.txt) ·
[Lifecycle](https://docs.papermc.io/paper/dev/command-api/basics/registration/) ·
[Scheduler](https://docs.papermc.io/paper/dev/scheduler/) ·
[Plugin descriptor](https://docs.papermc.io/paper/dev/plugin-yml/) ·
[Server configuration](https://docs.papermc.io/paper/reference/global-configuration/)

The hosted 26.3 Javadocs displayed build 258. The checksum-verified build-263
Javadoc and source JARs supplied the exact contracts for `ServerBuildInfo`,
`LifecycleEvents.COMMANDS`, Bukkit inventory creation and dispatch, event priority,
and structure serialization. The Maven API JAR matches the server's embedded API
byte for byte. The declared API dependency graph matches build 222, and strict
Gradle dependency verification covers the new module and API JAR.
[Hosted Javadocs](https://jd.papermc.io/paper/26.3/) ·
[Exact Javadoc artifact](https://repo.papermc.io/repository/maven-public/io/papermc/paper/paper-api/26.3.build.263-stable/paper-api-26.3.build.263-stable-javadoc.jar)

### Integration versions

| Integration | Verified version and source | WalkThePlank use |
| --- | --- | --- |
| PlaceholderAPI | [2.12.3](https://github.com/PlaceholderAPI/PlaceholderAPI/releases/tag/2.12.3), latest stable | Optional linked API and built-in expansion |
| Multiverse-Core | [5.8.2](https://github.com/Multiverse/Multiverse-Core/releases/tag/5.8.2), latest stable | Loads configured arena worlds before startup validation |
| CMI | [9.8.12.0](https://voxel.shop/product/228/cmi/updates#update-82221), latest official release | Optional console reward root and `/cmi sound` cue provider |
| CMILib | [1.6.1.4 from Zrips](https://www.zrips.net/cmilib/). The [Spigot channel](https://api.spigotmc.org/legacy/update.php?resource=87610) reported 1.6.1.3. | Required by CMI |
| UltimateFireworks | [3.2.8](https://api.spigotmc.org/legacy/update.php?resource=30201), reported by Spigot's update endpoint | Optional `uf` console reward root |
| PyroWelcomesPro | Local licensed build `0.5.1`. The latest Pro release could not be independently confirmed through the publisher's private channel. | Optional `welcomes` console reward root |
| PyroLib | [1.6.0](https://api.spigotmc.org/legacy/update.php?resource=98255), reported by Spigot's update endpoint | Required by PyroWelcomesPro |

LuckPerms is applicable only when an operator configures a LuckPerms reward
command or uses it to grant Bukkit permission nodes. WalkThePlank has no linked
LuckPerms API, bundled LuckPerms command or installed-version requirement.

### Local checks

- Clean Gradle compilation and all 328 JUnit tests passed. Archive composition,
  strict dependency verification, documentation and lock consistency, scenario
  isolation, instrumenter reproducibility, and Java 25 bytecode checks passed.
  The JDK selection and runtime pin suites have 35 Python checks, including the
  exact OSHI `27.2` codename notice observed on macOS 27.2.1. The runner retains
  that message in the logs and continues rejecting other unexpected warnings.
- The disposable Paper gate covered PlaceholderAPI absent and present, service
  registration, reload, terminal disable, restart-marker consumption, and
  structure/container/data-component/foreign-PDC round trips. SQLite reported
  schema 4 and `quick_check=ok` after each graceful stop.
- The `config.after_runtime_commit` scenario halted with exit `97`, released the
  loopback port, then restarted on the same data and stopped cleanly. The four
  JVMs across the two scenarios reported Oracle JDK 27.0.1.1 and Paper 26.3
  build 263. Each post-process SQLite inspection returned `quick_check=ok`.
- The uninstrumented production JAR ran with the versions above and the local
  Vault `1.7.3-CMI` companion. The CMI and CMILib pair enabled, a Multiverse arena
  loaded and passed validation, PlaceholderAPI returned the queue value, and
  Doctor confirmed that `cmi`, `uf` and `welcomes` were registered. A disposable
  Java protocol client entered the arena using `/walk play` and received the
  configured CMI sound packet at the expected volume and pitch.
- UltimateFireworks enabled and registered its command while reporting the
  server version as `UNKNOWN` and triggering Paper's plugin logger warning.
  Registration establishes command availability. Provider reward delivery,
  visual effects, audible playback, and the human Java and Floodgate gameplay
  matrix still need the applicable staging checks below.

## Earlier stable refresh, 2026-10-25

The official [26.3 build list](https://fill.papermc.io/v3/projects/paper/versions/26.3/builds)
and [build 222 record](https://fill.papermc.io/v3/projects/paper/versions/26.3/builds/222)
identify **222** as the latest **STABLE** build at this review. Normal builds use
reviewed fixed coordinates; selecting a later release requires another explicit update.

| Input | Current identity |
| --- | --- |
| Paper server | `26.3-222-main@e3ba7b1`; full commit `e3ba7b1dc801e0c385051c34781ab30b226abee3` |
| Published | `2026-10-24T13:18:21Z` |
| Server SHA-256 | `f649771a2190214306fb0cfba22c7b2cbac5df6308b1158309593603ed07d488` |
| API / runtime floor | `26.3.build.222-stable` / Paper 26.3 build 222 |
| API JAR SHA-256 | `5ce358580a9ea816fe0a0f7629804b657077575eb8d277d931744b7e882705c4` |
| API module SHA-256 | `20eb480e69bcb603182f53e00924beeac15b3cbdf195e9a6bae22f43de15a60a` |
| Exact source JAR SHA-256 | `fe4910882ac822f107df3d96f56c6569ac44e97487d54f096fb9b8044e132284` |
| Exact Javadoc JAR SHA-256 | `517bfa320adef14c830ff92c9f7fb8d22d1d7089a841f429b6d0003c92ba6f50` |
| Gradle/compiler | Oracle `25.0.5.0.3+1-LTS-2`; Gradle 9.8.0; `--release 25` |
| Test/Paper JVMs | Oracle `27.0.1.0.3+1-2` |

The API module, JAR, source and Javadoc artifacts matched official SHA-256
sidecars; all three JARs also matched the module's hashes. Strict Gradle dependency
verification remains enabled. API transitive versions match the earlier build-175
migration, so this refresh changes only the exact Paper API lock entry.

The live documentation index, update guidance, roadmap, configuration references
and exact API were reviewed again. Hosted `/paper/26.3/` Javadocs reported build
219, and the build-specific hosted URL returned 404, so the checksum-verified
build-222 source/Javadoc artifacts supplied the exact contracts. `ServerBuildInfo`,
lifecycle command registration, main-thread scheduling/inventory rules,
structure serialization and item/PDC round trips remain supported. Strict
compilation required no production API workaround or warning suppression.

The published changes between builds 175 and 222 include the JDK 27 UnixSystem
startup fix (193), inventory stack-size validation (205), shutdown fixes (187/209)
and running-task cancellation state (221). The clean-start, shutdown, reload and
recovery gates exercise the relevant runtime paths; player-dependent behavior
still needs the manual acceptance matrix below.

`./gradlew clean build controlledReleaseScenarios javaToolchainInfo --no-daemon`
passed using the normal runner, without an isolated warning patch:

- **328 JUnit tests across 81 classes**, zero failures/errors/skips, on Oracle 27.
- **34 Python tests**: 24 JDK-selection/override checks, seven runtime-input checks,
  and three warning-policy checks that retain plugin warnings/errors and changed notices.
- All **418 generated classes** at Java 25 major 69/minor 0, with strict compiler,
  dependency, archive, documentation/lock drift, isolation and reproducibility checks.
- Two-start PlaceholderAPI absence/presence, structure/container/component/foreign-PDC
  preservation, reload, terminal disable, durable restart marker and clean shutdown.
- Exactly one ARMED/REACHED pair, exit **97**, then clean startup/shutdown after
  `config.after_runtime_commit`. All four processes reported Oracle 27 and exact
  Paper/API build 222; each port was released and SQLite returned schema 4/`quick_check=ok`.

Build 222's bundled library manifest still identifies OSHI 6.9.0. Only its exact
missing-macOS-27.0-codename notice is accepted on macOS 27.0 or 27.0.1, and it stays
in every log. No outdated-Paper warning allowance was added. Generated configuration
kept piston/permanent-block/end-portal exploits and tripwire bypasses disabled,
with no oversized-component sanitizer exclusions.

Development evidence is under `build/reports/paper263-build222/`. It precedes the
local source commit; clean committed-artifact evidence is recorded separately after
that commit. These generated records are removed by a future root `clean`.
No live/staging server was changed and no GitHub workflow was dispatched.

### Committed production smoke test, 2026-10-25

**PASS:** the existing production artifact from commit
`7d719fabfb99c3f58f2fbd4fff3e3a960f01586d` (`sourceDirty=false`) was tested on
Paper **26.3 build 222 STABLE**, `26.3-222-main@e3ba7b1`. The JAR was
`1MB-WalkThePlank-v2.9.1-032-j25-26.3.jar`, SHA-256
`01055fa6161596f331d42686fe245e95d6cc9dd10d254c10062033ff438aadfa`.
It was reused without rebuilding or modification; input and installed-copy hashes
remained unchanged. This record identifies that source commit and artifact,
independently of the later documentation commit.

Both server JVMs used Oracle `27.0.1.0.3+1-2`, vendor `Oracle Corporation`.
The shared JDK resolver dynamically selected and validated the installed Oracle
25/27 homes using `/usr/libexec/java_home -F -v 25` and `-v 27`; no JDK was
downloaded. The observed runtime executable was
`/Library/Java/JavaVirtualMachines/jdk-27.0.1.0.3.jdk/Contents/Home/bin/java`.
That path records this run only; future invocations continue to use discovery.

A fresh disposable server used generated worlds/data, loopback binding, ephemeral
ports and an empty whitelist. Only the production plugin was installed, with no
scenario harness, failpoint instrumentation or test JVM properties.

- Cold startup and a clean restart both enabled the expected plugin successfully.
- **29 command checks** passed, covering `walk info`, all three aliases, help,
  status, top, validation, Doctor, event controls and plugin reload.
- `walk admin reload` succeeded in both JVMs. Subsequent validation and Doctor
  checks passed; Doctor passed **four times** overall.
- Event enablement survived reload and the full restart; the event was disabled
  through its command before the final stop.
- Both `stop` commands completed clean plugin disable/restoration and exited **0**.
  Both processes exited and their loopback ports were released. SQLite checks
  after each shutdown returned schema **4** and `quick_check=ok`.
- Only the expected offline-mode notices and exact OSHI codename notice appeared.
  There were no unexpected warnings, plugin errors, linkage errors or exceptions.

Local evidence is in `build/reports/production-smoke-7d719fa-paper263-222/`, including
`SUMMARY.md`, `results.json`, command responses, JVM settings, both phase logs and
SQLite reports. A future root `clean` removes these generated records. The smoke
test preserved tracked files and unrelated changes; no push, deployment or normal
server synchronization occurred. This was a standalone console smoke test;
real-player gameplay, GUI interactions and external provider integrations remain
outside its coverage.

## Published platform and dependency identities at migration verification

| Input | Exact identity |
| --- | --- |
| Paper server | **26.3 build 175, STABLE**, commit `bd9daa8fba19cb288d690c1621ad1749de3e0a78` |
| Fill publication | `2026-10-11T15:32:14Z` |
| Server SHA-256 | `ece5afb6d0cdf0c930489618bf92341e33d2ebcd4f21e6d365daff6ed26dafb0` |
| Compile/test dependency | `io.papermc.paper:paper-api:26.3.build.175-stable` |
| API JAR SHA-256 | `5696d79a63b4b741e1300f1620b5a76c30b40926a370c73cdbfa33d761f57dd8` |
| Descriptor API version | `26.3`, expanded into the production and harness `plugin.yml` |
| Build/default test JDK | Oracle Java `25.0.4.1+1-LTS-5`, macOS aarch64, `--release 25` |
| Additional test runtime | Oracle Java `26.0.2.1+1-7`, macOS aarch64 |
| Existing tools/dependencies | Gradle 9.6.1, Shadow 9.5.1, JUnit 6.1.2, SQLite JDBC 3.53.2.0, PlaceholderAPI 2.12.3 |
| Changed API transitives | Brigadier 1.3.11, JOML 1.10.9, Checker Qual 4.2.3 |
| Unchanged Adventure baseline | 5.2.0 |
| Plugin artifact | `build/libs/1MB-WalkThePlank-v2.9.1-032-j25-26.3.jar` |

Discovery began with the live [Paper documentation index](https://docs.papermc.io/llms.txt).
The [Fill version build list](https://fill.papermc.io/v3/projects/paper/versions/26.3/builds)
and [exact build record](https://fill.papermc.io/v3/projects/paper/versions/26.3/builds/175)
identified build 175 as the latest published stable build at verification time; build 174 was BETA.
The coordinate was independently present in [Maven metadata](https://repo.papermc.io/repository/maven-public/io/papermc/paper/paper-api/maven-metadata.xml)
and the [published module](https://repo.papermc.io/repository/maven-public/io/papermc/paper/paper-api/26.3.build.175-stable/paper-api-26.3.build.175-stable.module).
That module requires Java 25, consistent with [Paper's Java requirements](https://docs.papermc.io/paper/getting-started/).
There is no paperweight/dev-bundle or production NMS dependency to migrate.

The [hosted 26.3 Javadocs](https://jd.papermc.io/paper/26.3/) still identified themselves as
`26.3.build.157-beta` on this date, and the build-specific URL returned 404. Exact API review
therefore also used the published build-175 [Javadoc artifact](https://repo.papermc.io/repository/maven-public/io/papermc/paper/paper-api/26.3.build.175-stable/paper-api-26.3.build.175-stable-javadoc.jar)
and [source artifact](https://repo.papermc.io/repository/maven-public/io/papermc/paper/paper-api/26.3.build.175-stable/paper-api-26.3.build.175-stable-sources.jar),
verified against the module's SHA-256 values. Neither documentation index nor full documentation
was vendored into the repository.

## Historical compatibility review (build 175)

- The existing `JavaPlugin` command registration through `LifecycleEvents.COMMANDS` remains
  supported in `onEnable`; aliases and permission requirements are unchanged. See
  [command registration](https://docs.papermc.io/paper/dev/command-api/basics/registration/).
- `ServerBuildInfo` still exposes Minecraft ID and optional build number, but no release-channel
  accessor. Startup continues to require exactly Minecraft 26.3 and build 175 or newer, with an
  absent build failing closed. Build/test tooling separately requires STABLE metadata and checksums.
  A future runtime build is not automatically evidence of tested compatibility.
- Exact inventory click/drag Javadocs still require view changes to be scheduled for the next
  tick. The existing custom holder, UUID/session identity, permission revalidation and scheduled
  actions remain in place. Listener priority/cancellation contracts run in the regression suite.
- [Scheduling](https://docs.papermc.io/paper/dev/scheduler/) and
  [teleportation](https://docs.papermc.io/paper/dev/entity-teleport/) rules are unchanged: live world,
  player and inventory work belongs on the primary thread; queued database/journal/export work
  uses the existing workers, and completions revalidate on the primary thread. No blocking wait
  on a teleport future was introduced.
- The [roadmap](https://docs.papermc.io/paper/dev/roadmap/) recommends `ItemStack.of` and public API
  wrappers. The project compiles under `-Xlint:all -Werror` without new warnings, suppressions,
  reflection workarounds, or production behavioral changes. Adventure is already 5.2.0; its
  [5.x migration guidance](https://docs.papermc.io/adventure/migration/adventure-4.x/) did not require
  another text migration.
- The harness now probes one-block structure serialization/restoration and nested shulker item
  byte serialization, preserving amount, display/lore/glint components and foreign namespaced
  PDC. See [PDC guidance](https://docs.papermc.io/paper/dev/pdc/) and
  [data components](https://docs.papermc.io/paper/dev/data-component-api/). This does not replace
  the client-driven recovery and inventory-abuse matrix.
- No LuckPerms integration is configured or linked in this project. Existing reward templates
  can use `{{playerUuid}}`, supplied from the authoritative run/player UUID; names remain display
  metadata, including dot-prefixed Bedrock identities. No online identity lookup or name-based
  LuckPerms fallback was added. External command dispatch acceptance remains distinct from delivery.
- Generated Paper defaults retained disabled piston/headless-piston duplication, permanent-block
  breaking, unsafe end-portal teleportation and tripwire-validation bypasses, with an empty
  oversized-component sanitizer exclusion list. No unsafe setting was enabled for testing.

## Current local verification command

The wrapper now resolves installed Oracle JDK 25 for Gradle/compilation and Oracle
JDK 27 for automated tests and Paper. Run from the repository without selecting a
patch-version path:

```bash
./gradlew javaToolchainInfo
./gradlew clean build controlledReleaseScenarios --no-daemon
```

Gradle 9.8.0 supports the Java 27 test launcher. The bytecode target remains 25.
See [Java toolchain setup and verification](JAVA-TOOLCHAIN.md) for current evidence;
the original Java 25/26 results below are retained as historical migration evidence.

`prepareTestRuntime` downloads only reviewed JARs into `.gradle/test-runtime`; it never starts
Paper or touches another server. The scenario tasks run in `build/controlled-scenarios`, bind
only to loopback on an ephemeral port, create fresh worlds/data, and retain raw/clean logs plus
SQLite evidence. GitHub CI supplies Oracle 25 for Gradle/compilation and Oracle 27 for tests and
controlled scenarios, then uploads logs. This update does not dispatch CI.

## Historical verification results, 2026-10-11

- Java 25 and Java 26 unit suites: 327 tests across 80 classes each, zero failures/errors/skips.
- Final `clean build testJava26 releaseInfo` passed with strict compilation, dependency verification,
  documentation/lock drift checks, Java 25 class-file checks, standalone JAR checks and production
  scenario-isolation checks. The cleanly rebuilt production and both scenario JARs were byte-identical
  to the exact artifacts exercised by the runtime tests. This verifies a reproducible dirty-tree
  development build; it does not claim a clean Git release-candidate freeze.
- Runtime download validation: seven Python tests cover wrong Minecraft/channel/API, substituted
  Fill downloads, corrupt downloads/cache, verified cache reuse and symlink rejection.
- Newly resolved dependency artifacts: all eight matched official SHA-256 sidecars.
- Paper two-start scenarios passed on **both Java 25 and Java 26**: plugin/API registration,
  PlaceholderAPI absent/present, structure/item metadata preservation, configuration reload,
  terminal disable/service removal, durable restart marker, fresh-process enable and clean stop.
- Both Java runtimes passed `config.after_runtime_commit`: the armed process exited **97**, then
  the same disposable profile recovered and stopped with exit **0**. Every stopped phase retained
  SQLite schema v4 and `quick_check=ok`, and each ephemeral port was released.
- The uninstrumented production JAR passed a Java 25 start and Java 26 restart, Doctor's off-thread
  integrity probe, event enable/reload/status/disable, season creation/persistence, retained-run
  queries, two-row leaderboard export and clean shutdown. A stopped disposable database was seeded
  with two synthetic Java/Bedrock-style UUID-owned rows; UUID/name/score tuples were unchanged
  after restart. No real player joined, no production database was copied, and no external reward
  provider was installed in this smoke.
- The initial new chest fixture failed before structure capture because updating its older
  snapshot overwrote a live inventory edit. It now uses `getSnapshotInventory()` before `update`,
  with a pre-capture assertion retained. The full round trip then passed on both JVMs; no production
  recovery change was needed.
- Paper 175 still includes OSHI 6.9.0. Its known cosmetic `Unable to parse version 27.0 to a codename.`
  warning was observed on macOS 27.0.1 and confirmed against upstream's major/minor lookup.
  The exact existing log allowance now includes that observed host patch version. Logs retain it;
  other warnings, plugin failures and linkage/thread-access errors still fail the controlled gate.

That run recorded runtime logs and the production smoke driver/summary under
`build/compatibility-evidence/`, with separate `java25`, `java26` and `production-smoke` directories.
Its clean build reports used `build/reports/tests/test/` and `testJava26/`; subsequent clean builds may replace build-directory evidence, and `testJava26` is now retired.
The GitHub Actions workflow was updated but was not dispatched to GitHub during this migration.

## Remaining manual acceptance

Use the [full compatibility checklist](../checklist-walktheplank.md) and
[player-assisted harness](CONTROLLED-SCENARIOS.md), only with disposable worlds and data:

1. Join with Java and Floodgate/Bedrock clients. Rehearse simultaneous admission, queue readiness,
   sequential landings, 110→111→112 scoring, quit/reconnect, kick/death/world changes and permission
   revocation. Confirm original server UUIDs own scores and recovery after names change.
2. Exercise normal/shift/double/hotbar/offhand/drop/creative clicks, drag, close/quit and stale GUI
   sessions. Use full inventories, nested containers and third-party PDC/component-heavy items;
   confirm no duplication, extraction or metadata loss through gameplay and recovery.
3. Install the intended compatible reward providers and optional AutoSell/CMI/Floodgate plugins
   in isolation. Check missing roots, permission denial, full inventory, dispatch failure and
   delivery uncertainty. For any operator-supplied LuckPerms user command, use the authoritative
   UUID token, verify Java/Bedrock/renamed recipients, and verify no retry replays delivered steps.
4. Run player-driven teleport/block/journal/reward failpoints, missing-world/conflicting-block
   recovery and plugin-disable cases. A successful API round trip or unit test does not prove
   packet behavior or live provider delivery. Rehearse an operator-approved disposable data copy
   and rollback before deployment; this migration does not use production data or services.

The working-tree JAR embeds its source commit and dirty flag. `freezeCandidate`, signed-off human
acceptance, and a deployment are separate steps; no release commit, tag or production approval
is implied by these development checks.
