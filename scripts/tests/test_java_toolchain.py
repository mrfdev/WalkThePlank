"""Exercise the actual POSIX launcher with disposable installed-JDK fixtures."""

import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile
import unittest


TOOLCHAIN = Path(__file__).resolve().parents[1] / "java-toolchain.sh"
JAVA_ENVIRONMENT = (
    "JAVA_HOME", "ONE_MB_BUILD_JAVA_HOME", "ONE_MB_TEST_JAVA_HOME",
    "ONE_MB_ORACLE_TOOLCHAIN", "JAVA_OPTS", "GRADLE_OPTS",
    "JAVA_TOOL_OPTIONS", "JDK_JAVA_OPTIONS", "_JAVA_OPTIONS",
)
JVM_OPTIONS = (
    "JAVA_OPTS", "GRADLE_OPTS", "JAVA_TOOL_OPTIONS", "JDK_JAVA_OPTIONS",
    "_JAVA_OPTIONS",
)


class JavaToolchainTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="wtp java toolchain ")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.build_home = self.make_jdk("build home", 25)
        self.test_home = self.make_jdk("test home", 27)
        self.project = self.root / "project"
        self.project.mkdir()
        self.environment = {
            key: value for key, value in os.environ.items()
            if key not in JAVA_ENVIRONMENT
        }
        self.environment.update({
            "ONE_MB_BUILD_JAVA_HOME": str(self.build_home),
            "ONE_MB_TEST_JAVA_HOME": str(self.test_home),
        })

    def make_jdk(self, name, major, vendor="Oracle Corporation", compiler=None,
                 properties=None):
        home = self.root / name
        (home / "bin").mkdir(parents=True, exist_ok=True)
        if properties is None:
            properties = (
                f"    java.specification.version = {major}\n"
                f"    java.vendor = {vendor}\n"
                f"    java.version = {major}.0.99\n"
            )
        self.executable(home / "bin/java", (
            '[ "$*" = "-XshowSettings:properties -version" ] || exit 91\n'
            f"printf '%s' {shlex.quote(properties)} >&2\n"
        ))
        compiler = str(major) if compiler is None else str(compiler)
        self.executable(home / "bin/javac", (
            '[ "$*" = "-version" ] || exit 92\n'
            f"printf '%s\\n' {shlex.quote('javac ' + compiler + '.0.99')}\n"
        ))
        return home

    @staticmethod
    def executable(path, body):
        path.write_text("#!/bin/sh\n" + body, encoding="utf-8")
        path.chmod(0o755)

    def run_shell(self, body, *arguments, environment=None):
        return subprocess.run(
            ["/bin/sh", "-c", '. "$1"\nshift\n' + body,
             "toolchain-test", str(TOOLCHAIN), *map(str, arguments)],
            env=self.environment if environment is None else environment,
            text=True, capture_output=True, timeout=10, check=False,
        )

    def assert_rejected(self, result, diagnostic):
        self.assertNotEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertIn("Oracle toolchain:", result.stderr)
        self.assertIn(diagnostic, result.stderr)
        self.assertNotIn("UNEXPECTED_SUCCESS", result.stdout)

    def test_resolves_spaces_and_symlinks_and_exports_to_child_process(self):
        alias = self.root / "selected build link"
        alias.symlink_to(self.build_home, target_is_directory=True)
        self.environment["ONE_MB_BUILD_JAVA_HOME"] = str(alias)
        self.environment["JAVA_HOME"] = "/missing/stale/shell/java"
        result = self.run_shell(
            """one_mb_resolve_java
/bin/sh -c 'printf "%s\\n" "$JAVA_HOME" "$ONE_MB_BUILD_JAVA_HOME" "$ONE_MB_TEST_JAVA_HOME" "$ONE_MB_ORACLE_TOOLCHAIN" "${PATH%%:*}"'
"""
        )
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual([
            str(self.build_home.resolve()), str(self.build_home.resolve()),
            str(self.test_home.resolve()), "1", str(self.build_home.resolve() / "bin"),
        ], result.stdout.splitlines())
        self.assertIn("Java 25.0.99, Oracle Corporation", result.stderr)
        self.assertIn("Java 27.0.99, Oracle Corporation", result.stderr)

    def test_rejects_missing_installation_without_using_shell_java(self):
        for variable in ("ONE_MB_BUILD_JAVA_HOME", "ONE_MB_TEST_JAVA_HOME"):
            with self.subTest(variable=variable):
                environment = dict(self.environment, JAVA_HOME=str(self.build_home))
                environment[variable] = str(self.root / "not installed")
                result = self.run_shell("one_mb_resolve_java\n", environment=environment)
                self.assert_rejected(result, variable + " must select an installed Oracle JDK")

    def test_rejects_wrong_vendor_or_major_for_either_role(self):
        for variable, major in (("ONE_MB_BUILD_JAVA_HOME", 25),
                                ("ONE_MB_TEST_JAVA_HOME", 27)):
            for actual_major, vendor in ((major + 1, "Oracle Corporation"),
                                         (major, "Eclipse Adoptium")):
                with self.subTest(variable=variable, major=actual_major, vendor=vendor):
                    home = self.make_jdk("invalid selection", actual_major, vendor)
                    environment = dict(self.environment, **{variable: str(home)})
                    result = self.run_shell("one_mb_resolve_java\n", environment=environment)
                    self.assert_rejected(result, f"requires Oracle Corporation Java {major}")

    def test_rejects_missing_or_inconsistent_compiler(self):
        for variable, major in (("ONE_MB_BUILD_JAVA_HOME", 25),
                                ("ONE_MB_TEST_JAVA_HOME", 27)):
            with self.subTest(variable=variable, failure="wrong compiler"):
                home = self.make_jdk("invalid compiler", major, compiler=major + 1)
                environment = dict(self.environment, **{variable: str(home)})
                result = self.run_shell("one_mb_resolve_java\n", environment=environment)
                self.assert_rejected(result, f"Expected javac {major}")
            with self.subTest(variable=variable, failure="missing compiler"):
                (home / "bin/javac").unlink()
                result = self.run_shell("one_mb_resolve_java\n", environment=environment)
                self.assert_rejected(result, "java and javac required")

    def test_accepts_javac_version_after_jvm_environment_banner(self):
        for variable in ("JAVA_TOOL_OPTIONS", "_JAVA_OPTIONS"):
            with self.subTest(variable=variable):
                environment = dict(self.environment, **{variable: "-Xmx256m"})
                for home, major in ((self.build_home, 25), (self.test_home, 27)):
                    banner = f"Picked up {variable}: -Xmx256m"
                    self.executable(home / "bin/javac", (
                        f"printf '%s\\n' {shlex.quote(banner)} >&2\n"
                        f"printf '%s\\n' 'javac {major}.0.99'\n"
                    ))
                result = self.run_shell("one_mb_resolve_java\n", environment=environment)
                self.assertEqual(0, result.returncode, result.stderr)
                self.assertIn("Java 25.0.99, Oracle Corporation", result.stderr)
                self.assertIn("Java 27.0.99, Oracle Corporation", result.stderr)

    def test_rejects_multiple_javac_versions_even_when_first_matches(self):
        for second_version in ("25.0.99", "27.0.99"):
            with self.subTest(second_version=second_version):
                self.executable(self.build_home / "bin/javac", (
                    "printf '%s\\n' 'Picked up JAVA_TOOL_OPTIONS: -Xmx256m' >&2\n"
                    f"printf '%s\\n' 'javac 25.0.99' 'javac {second_version}'\n"
                ))
                self.assert_rejected(self.run_shell("one_mb_resolve_java\n"),
                                     "Ambiguous javac version")

    def test_rejects_javac_output_with_only_jvm_banner(self):
        self.executable(self.test_home / "bin/javac", (
            "printf '%s\\n' 'Picked up JAVA_TOOL_OPTIONS: -Xmx256m' >&2\n"
        ))
        self.assert_rejected(self.run_shell("one_mb_resolve_java\n"),
                             "Expected javac 27")

    def test_rejects_unexecutable_or_failing_java(self):
        java = self.test_home / "bin/java"
        java.chmod(0o644)
        self.assert_rejected(self.run_shell("one_mb_resolve_java\n"), "java and javac required")
        self.executable(java, "exit 1\n")
        self.assert_rejected(self.run_shell("one_mb_resolve_java\n"), "Cannot execute")

    def test_rejects_missing_or_ambiguous_runtime_metadata(self):
        for properties in (
            "    java.vendor = Oracle Corporation\n",
            "    java.specification.version = 27\n",
            "    java.specification.version = 27\n"
            "    java.specification.version = 25\n"
            "    java.vendor = Oracle Corporation\n",
        ):
            with self.subTest(properties=properties):
                self.make_jdk("test home", 27, properties=properties)
                self.assert_rejected(self.run_shell("one_mb_resolve_java\n"),
                                     "requires Oracle Corporation Java 27")

    def test_rejects_comma_in_installation_path(self):
        home = self.make_jdk("java,27", 27)
        self.environment["ONE_MB_TEST_JAVA_HOME"] = str(home)
        self.assert_rejected(self.run_shell("one_mb_resolve_java\n"),
                             "JDK paths cannot contain commas")

    def test_rejects_toolchain_overrides_in_every_jvm_environment(self):
        for variable in JVM_OPTIONS:
            with self.subTest(variable=variable):
                environment = dict(self.environment, **{
                    variable: "-Xmx256m -Dorg.gradle.java.installations.auto-download=true",
                })
                result = self.run_shell("one_mb_resolve_java\n", environment=environment)
                self.assert_rejected(result, "JVM/toolchain property overrides are forbidden")
                self.assertNotIn("Java 25.0.99", result.stderr)

    def test_rejects_argument_files_hiding_jvm_property_overrides(self):
        argument_file = self.root / "hidden jvm arguments"
        argument_file.write_text(
            "-Dorg.gradle.java.installations.auto-download=true\n", encoding="utf-8")
        for variable in JVM_OPTIONS:
            with self.subTest(variable=variable):
                environment = dict(self.environment, **{
                    variable: '-Xmx256m @"' + str(argument_file) + '"',
                })
                result = self.run_shell("one_mb_resolve_java\n", environment=environment)
                self.assert_rejected(result, "JVM argument files are unsupported")
                self.assertNotIn("Java 25.0.99", result.stderr)

    def test_rejects_protected_cli_properties(self):
        arguments = (
            "-Dorg.gradle.java.home=/wrong",
            "-Porg.gradle.java.installations.auto-download=true",
            "-Dorg.gradle.java.installations.auto-detect=true",
            "-Dorg.gradle.java.installations.fromEnv=JAVA_HOME",
            "-Dorg.gradle.java.installations.paths=/wrong",
            "-Dorg.gradle.jvmargs=-Djava.home=/wrong",
            "-Dorg.gradle.jvm.version=26",
            "-Djava.home=/wrong", "-Djava.vendor=Oracle Corporation",
            "-Djava.version=25", "-Djava.specification.version=25",
            "-Dos.name=Linux",
        )
        for argument in arguments:
            with self.subTest(argument=argument):
                result = self.run_shell(
                    'one_mb_resolve_java\none_mb_guard_gradle_args "$@"\n'
                    "printf 'UNEXPECTED_SUCCESS\\n'\n", self.project, argument,
                )
                self.assert_rejected(result, "JVM/toolchain property overrides are forbidden")
        result = self.run_shell(
            'one_mb_resolve_java\none_mb_guard_gradle_args "$@"\n',
            self.project, "-D", "org.gradle.java.home=/wrong",
        )
        self.assert_rejected(result, "JVM/toolchain property overrides are forbidden")

    def test_accepts_normal_gradle_arguments_and_jvm_memory_options(self):
        environment = dict(self.environment, JAVA_OPTS="-Xms64m -Xmx256m")
        result = self.run_shell(
            'one_mb_resolve_java\none_mb_guard_gradle_args "$@"\n',
            self.project, "clean", "build", "--no-daemon", "-PjavaTarget=25",
            environment=environment,
        )
        self.assertEqual(0, result.returncode, result.stderr)

    def test_rejects_quoted_and_escaped_property_names_before_wrapper_parsing(self):
        options = (
            '-Dorg.gradle.jv"m"args=-Xmx512m',
            r'-Dorg.gradle.java\.home=/wrong',
            '-Djava.ven"dor"=Other',
            "-Dorg.gradle.java.installations.auto-'download'=true",
        )
        for variable in JVM_OPTIONS:
            for option in options:
                with self.subTest(variable=variable, option=option):
                    environment = dict(self.environment, **{variable: option})
                    result = self.run_shell("one_mb_resolve_java\n", environment=environment)
                    self.assert_rejected(result, "JVM/toolchain property overrides are forbidden")
                    self.assertNotIn("Java 25.0.99", result.stderr)

    def test_accepts_only_canonical_project_root_in_every_directory_option(self):
        alias = self.root / "project alias"
        alias.symlink_to(self.project, target_is_directory=True)
        spellings = (str(self.project), str(alias), os.path.relpath(self.project))
        for directory in spellings:
            for arguments in (("-p", directory), ("-p" + directory,),
                              ("--project-dir", directory), ("--project-dir=" + directory,)):
                with self.subTest(arguments=arguments):
                    result = self.run_shell(
                        'one_mb_resolve_java\none_mb_guard_gradle_args "$@"\n'
                        'printf "%s\\n" "${ONE_MB_GRADLE_PROJECT_DIR_SET-unset}"\n',
                        self.project, *arguments,
                    )
                    self.assertEqual(0, result.returncode, result.stderr)
                    self.assertEqual("1", result.stdout.strip())

    def test_rejects_foreign_project_root_in_every_directory_option(self):
        foreign = self.root / "foreign project"
        (foreign / "gradle").mkdir(parents=True)
        (foreign / "gradle/gradle-daemon-jvm.properties").write_text(
            "toolchainVersion=27\n", encoding="utf-8")
        for arguments in (("-p", str(foreign)), ("-p" + str(foreign),),
                          ("--project-dir", str(foreign)),
                          ("--project-dir=" + str(foreign),),
                          ("-p", str(self.project), "-p", str(foreign))):
            with self.subTest(arguments=arguments):
                result = self.run_shell(
                    'one_mb_resolve_java\none_mb_guard_gradle_args "$@"\n'
                    "printf 'UNEXPECTED_SUCCESS\\n'\n", self.project, *arguments,
                )
                self.assert_rejected(result, "project-dir")

    def test_rejects_missing_or_nonexistent_project_directory(self):
        for arguments in (("-p",), ("--project-dir",), ("--project-dir=",),
                          ("-p", ""), ("-p", str(self.root / "missing")),
                          ("--project-dir", "--no-daemon")):
            with self.subTest(arguments=arguments):
                result = self.run_shell(
                    'one_mb_resolve_java\none_mb_guard_gradle_args "$@"\n'
                    "printf 'UNEXPECTED_SUCCESS\\n'\n", self.project, *arguments,
                )
                self.assert_rejected(result, "project-dir")

    def test_project_directory_flag_is_reset_when_no_option_is_supplied(self):
        result = self.run_shell(
            'one_mb_resolve_java\nONE_MB_GRADLE_PROJECT_DIR_SET=1\n'
            'one_mb_guard_gradle_args "$@"\n'
            'printf "%s\\n" "${ONE_MB_GRADLE_PROJECT_DIR_SET-unset}"\n',
            self.project, "help", "--offline",
        )
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual("unset", result.stdout.strip())

    def test_project_directory_options_after_separator_do_not_select_a_root(self):
        result = self.run_shell(
            'one_mb_resolve_java\none_mb_guard_gradle_args "$@"\n'
            'printf "%s\\n" "${ONE_MB_GRADLE_PROJECT_DIR_SET-unset}"\n',
            self.project, "help", "--", "-p", str(self.project),
            "--project-dir=" + str(self.project),
        )
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual("unset", result.stdout.strip())

    def test_wrapper_pins_its_project_when_invoked_from_another_directory(self):
        wrapper = self.project / "gradlew"
        shutil.copy2(TOOLCHAIN.parent.parent / "gradlew", wrapper)
        (self.project / "scripts").mkdir()
        shutil.copy2(TOOLCHAIN, self.project / "scripts/java-toolchain.sh")
        capture = self.root / "wrapper arguments"
        properties = (
            "    java.specification.version = 25\n"
            "    java.vendor = Oracle Corporation\n"
            "    java.version = 25.0.99\n"
        )
        self.executable(self.build_home / "bin/java", (
            'if [ "$*" = "-XshowSettings:properties -version" ]; then\n'
            f"  printf '%s' {shlex.quote(properties)} >&2\n"
            'else\n  printf "%s\\n" "$@" > "$ONE_MB_CAPTURE_ARGS"\nfi\n'
        ))
        outside = self.root / "outside invocation"
        (outside / "gradle").mkdir(parents=True)
        (outside / "gradle/gradle-daemon-jvm.properties").write_text(
            "toolchainVersion=27\n", encoding="utf-8")
        environment = dict(self.environment, ONE_MB_CAPTURE_ARGS=str(capture))
        required = (
            "--project-dir=" + str(self.project.resolve()),
            "-Dorg.gradle.java.home=" + str(self.build_home.resolve()),
            "-Dorg.gradle.java.installations.fromEnv=ONE_MB_BUILD_JAVA_HOME,ONE_MB_TEST_JAVA_HOME",
            "-Dorg.gradle.java.installations.paths=",
            "-Dorg.gradle.java.installations.auto-detect=false",
            "-Dorg.gradle.java.installations.auto-download=false",
        )
        for invocation in (("--version",), ("help", "--", "-p", str(self.project))):
            with self.subTest(invocation=invocation):
                result = subprocess.run(
                    [str(wrapper), *invocation], cwd=outside, env=environment,
                    text=True, capture_output=True, timeout=10, check=False,
                )
                self.assertEqual(0, result.returncode, result.stderr)
                arguments = capture.read_text(encoding="utf-8").splitlines()
                for option in required:
                    self.assertIn(option, arguments)
                    if "--" in invocation:
                        self.assertLess(arguments.index(option), arguments.index("--"))

    def test_rejects_daemon_criteria_that_take_priority_over_selected_home(self):
        criteria = self.project / "gradle/gradle-daemon-jvm.properties"
        criteria.parent.mkdir()
        criteria.write_text("toolchainVersion=26\n", encoding="utf-8")
        result = self.run_shell(
            'one_mb_resolve_java\none_mb_guard_gradle_args "$@"\n', self.project,
        )
        self.assert_rejected(result, "daemon criteria override the validated build JDK")

    def test_other_platform_explicit_selection_never_falls_back_to_shell_java(self):
        environment = dict(self.environment, JAVA_HOME=str(self.test_home))
        environment.pop("ONE_MB_TEST_JAVA_HOME")
        result = self.run_shell(
            "uname() { printf 'Linux\\n'; }\none_mb_resolve_java\n",
            environment=environment,
        )
        self.assert_rejected(result, "Set ONE_MB_TEST_JAVA_HOME to an installed Oracle JDK 27")

    def test_unconfigured_non_macos_host_preserves_shell_java(self):
        environment = dict(self.environment, JAVA_HOME="/configured/portable/java",
                           ONE_MB_ORACLE_TOOLCHAIN="1")
        environment.pop("ONE_MB_BUILD_JAVA_HOME")
        environment.pop("ONE_MB_TEST_JAVA_HOME")
        result = self.run_shell(
            "uname() { printf 'Linux\\n'; }\none_mb_resolve_java\n"
            'printf "%s\\n" "$JAVA_HOME" "${ONE_MB_ORACLE_TOOLCHAIN-unset}"\n',
            environment=environment,
        )
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(["/configured/portable/java", "unset"], result.stdout.splitlines())


if __name__ == "__main__":
    unittest.main()
