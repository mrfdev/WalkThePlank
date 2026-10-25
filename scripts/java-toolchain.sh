#!/bin/sh
# Shared by gradlew and the disposable Paper runner. Source this file, then resolve.

one_mb_java_error() {
    printf 'Oracle toolchain: %s\n' "$*" >&2
    exit 1
}

one_mb_guard_java_options() {
    for one_mb_option in "$@"; do
        # gradlew's xargs parser (and Java's option parser) remove quoting/escaping.
        # Normalize only the guard's copy; preserve the original arguments verbatim.
        one_mb_normalized_option=$(printf '%s\n' "$one_mb_option" | tr -d '\\\047\042')
        case "$one_mb_normalized_option" in
            *org.gradle.java.*|*org.gradle.jvm*|*java.home*|*java.vendor*|*java.version*|*java.specification.version*|*os.name*)
                one_mb_java_error "JVM/toolchain property overrides are forbidden; use ONE_MB_BUILD_JAVA_HOME and ONE_MB_TEST_JAVA_HOME."
                ;;
        esac
    done
}

one_mb_validate_jdk() (
    one_mb_home=$1
    one_mb_major=$2
    one_mb_override=$3
    [ -d "$one_mb_home" ] && [ -x "$one_mb_home/bin/java" ] && [ -x "$one_mb_home/bin/javac" ] ||
        one_mb_java_error "$one_mb_override must select an installed Oracle JDK $one_mb_major (java and javac required): $one_mb_home"
    one_mb_home=$(cd -P "$one_mb_home" && pwd -P) || exit 1
    case "$one_mb_home" in
        *,*) one_mb_java_error "JDK paths cannot contain commas (Gradle installation list separator)." ;;
    esac
    one_mb_properties=$("$one_mb_home/bin/java" -XshowSettings:properties -version 2>&1) ||
        one_mb_java_error "Cannot execute $one_mb_home/bin/java"
    one_mb_actual_major=$(printf '%s\n' "$one_mb_properties" | sed -n 's/^[[:space:]]*java.specification.version = //p')
    one_mb_vendor=$(printf '%s\n' "$one_mb_properties" | sed -n 's/^[[:space:]]*java.vendor = //p')
    one_mb_version=$(printf '%s\n' "$one_mb_properties" | sed -n 's/^[[:space:]]*java.version = //p')
    [ "$one_mb_actual_major" = "$one_mb_major" ] && [ "$one_mb_vendor" = 'Oracle Corporation' ] ||
        one_mb_java_error "$one_mb_override requires Oracle Corporation Java $one_mb_major; found $one_mb_vendor Java $one_mb_version at $one_mb_home"
    one_mb_javac_output=$("$one_mb_home/bin/javac" -version 2>&1) ||
        one_mb_java_error "Cannot execute $one_mb_home/bin/javac"
    one_mb_javac=$(printf '%s\n' "$one_mb_javac_output" | sed -n '/^javac /p')
    [ "$(printf '%s\n' "$one_mb_javac" | wc -l | tr -d ' ')" = 1 ] ||
        one_mb_java_error "Ambiguous javac version at $one_mb_home: $one_mb_javac_output"
    case "$one_mb_javac" in
        "javac $one_mb_major"|"javac $one_mb_major."*|"javac $one_mb_major-"*) ;;
        *) one_mb_java_error "Expected javac $one_mb_major at $one_mb_home; found $one_mb_javac" ;;
    esac
    printf 'Oracle toolchain: Java %s, %s, %s\n' "$one_mb_version" "$one_mb_vendor" "$one_mb_home" >&2
    printf '%s\n' "$one_mb_home"
)

one_mb_find_jdk() (
    one_mb_requested=$1
    one_mb_major=$2
    one_mb_override=$3
    if [ -z "$one_mb_requested" ]; then
        [ "$(uname -s)" = Darwin ] && [ -x /usr/libexec/java_home ] ||
            one_mb_java_error "Set $one_mb_override to an installed Oracle JDK $one_mb_major on this platform."
        one_mb_requested=$(/usr/libexec/java_home -F -v "$one_mb_major" 2>/dev/null) ||
            one_mb_java_error "Installed Oracle JDK $one_mb_major unavailable; install it or set $one_mb_override. No JDK will be downloaded."
    fi
    one_mb_validate_jdk "$one_mb_requested" "$one_mb_major" "$one_mb_override"
)

one_mb_resolve_java() {
    # Explicit homes opt non-macOS hosts into this policy, including GitHub CI.
    unset ONE_MB_ORACLE_TOOLCHAIN
    if [ "$(uname -s)" != Darwin ] && [ -z "${ONE_MB_BUILD_JAVA_HOME:-}${ONE_MB_TEST_JAVA_HOME:-}" ]; then
        return 0
    fi
    one_mb_guard_java_options "${JAVA_OPTS:-}" "${GRADLE_OPTS:-}" \
        "${JAVA_TOOL_OPTIONS:-}" "${JDK_JAVA_OPTIONS:-}" "${_JAVA_OPTIONS:-}"
    for one_mb_options in "${JAVA_OPTS:-}" "${GRADLE_OPTS:-}" \
        "${JAVA_TOOL_OPTIONS:-}" "${JDK_JAVA_OPTIONS:-}" "${_JAVA_OPTIONS:-}"; do
        case "$one_mb_options" in
            *@*) one_mb_java_error "JVM argument files are unsupported; set JVM options directly so toolchain overrides can be checked." ;;
        esac
    done
    ONE_MB_BUILD_JAVA_HOME=$(one_mb_find_jdk "${ONE_MB_BUILD_JAVA_HOME:-}" 25 ONE_MB_BUILD_JAVA_HOME) || exit 1
    ONE_MB_TEST_JAVA_HOME=$(one_mb_find_jdk "${ONE_MB_TEST_JAVA_HOME:-}" 27 ONE_MB_TEST_JAVA_HOME) || exit 1
    JAVA_HOME=$ONE_MB_BUILD_JAVA_HOME
    PATH="$JAVA_HOME/bin:$PATH"
    ONE_MB_ORACLE_TOOLCHAIN=1
    export ONE_MB_BUILD_JAVA_HOME ONE_MB_TEST_JAVA_HOME ONE_MB_ORACLE_TOOLCHAIN JAVA_HOME PATH
}

one_mb_check_gradle_project_dir() {
    one_mb_requested_project=$1
    case "$one_mb_requested_project" in
        /*) ;;
        *) one_mb_requested_project="$PWD/$one_mb_requested_project" ;;
    esac
    [ -d "$one_mb_requested_project" ] ||
        one_mb_java_error "--project-dir requires an existing directory in this project: $1"
    one_mb_requested_project=$(cd -P "$one_mb_requested_project" && pwd -P) || exit 1
    [ "$one_mb_requested_project" = "$one_mb_project" ] ||
        one_mb_java_error "This wrapper only builds $one_mb_project; a different --project-dir could bypass its daemon/JDK guards."
    ONE_MB_GRADLE_PROJECT_DIR_SET=1
}

one_mb_guard_gradle_args() {
    unset ONE_MB_GRADLE_PROJECT_DIR_SET
    one_mb_project=$(cd -P "$1" && pwd -P) || exit 1
    shift
    # Pin the default root on every platform; the Oracle policy also forbids redirects.
    if [ "${ONE_MB_ORACLE_TOOLCHAIN:-}" != 1 ]; then
        for one_mb_argument in "$@"; do
            case "$one_mb_argument" in
                --) break ;;
                -p|--project-dir|--project-dir=*|-p?*)
                    # Read by gradlew after sourcing this helper.
                    # shellcheck disable=SC2034
                    ONE_MB_GRADLE_PROJECT_DIR_SET=1
                    ;;
            esac
        done
        return 0
    fi
    one_mb_guard_java_options "$@"
    one_mb_project_dir_pending=false
    for one_mb_argument in "$@"; do
        if [ "$one_mb_project_dir_pending" = true ]; then
            [ -n "$one_mb_argument" ] || one_mb_java_error "--project-dir requires a directory."
            one_mb_check_gradle_project_dir "$one_mb_argument"
            one_mb_project_dir_pending=false
            continue
        fi
        case "$one_mb_argument" in
            --) break ;;
            -p|--project-dir) one_mb_project_dir_pending=true ;;
            --project-dir=*)
                [ -n "${one_mb_argument#*=}" ] || one_mb_java_error "--project-dir requires a directory."
                one_mb_check_gradle_project_dir "${one_mb_argument#*=}"
                ;;
            -p?*) one_mb_check_gradle_project_dir "${one_mb_argument#-p}" ;;
        esac
    done
    [ "$one_mb_project_dir_pending" = false ] || one_mb_java_error "--project-dir requires a directory."
    [ ! -e "$one_mb_project/gradle/gradle-daemon-jvm.properties" ] ||
        one_mb_java_error "Remove stale gradle/gradle-daemon-jvm.properties; daemon criteria override the validated build JDK."
}
