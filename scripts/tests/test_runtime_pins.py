import copy
import hashlib
import importlib.util
import io
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch


SPEC = importlib.util.spec_from_file_location(
    "runtime", Path(__file__).resolve().parents[1] / "prepare-test-runtime.py")
runtime = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(runtime)


class RuntimePinsTest(unittest.TestCase):
    def setUp(self):
        self.pins = runtime.release_properties(runtime.ROOT / "gradle.properties")
        checksum = self.pins["paperServerSha256"]
        name = f"paper-{self.pins['paperTarget']}-{self.pins['paperMinimumBuild']}.jar"
        self.metadata = {
            "id": int(self.pins["paperMinimumBuild"]),
            "channel": "STABLE",
            "downloads": {"server:default": {
                "name": name,
                "checksums": {"sha256": checksum},
                "url": f"https://fill-data.papermc.io/v1/objects/{checksum}/{name}",
            }},
        }

    def test_rejects_wrong_target_channel_or_api_before_download(self):
        runtime.validate_pins(self.pins)
        for key, value in (("paperTarget", "26.2"), ("paperTarget", "26.4"),
                           ("paperChannel", "BETA"),
                           ("paperApiVersion", "26.3.build.174-beta"),
                           ("paperMinimumBuild", "174"),
                           ("paperServerSha256", "unverified")):
            with self.subTest(key=key, value=value):
                with self.assertRaises(ValueError):
                    runtime.validate_pins(dict(self.pins, **{key: value}))

    def test_fill_must_confirm_stable_channel_and_exact_build(self):
        runtime.paper_download(self.metadata, self.pins)
        for key, value in (("channel", "BETA"), ("channel", "ALPHA"), ("id", 174)):
            with self.subTest(key=key):
                with self.assertRaises(ValueError):
                    runtime.paper_download(dict(self.metadata, **{key: value}), self.pins)

    def test_fill_cannot_substitute_download(self):
        for field in ("name", "url", "checksums"):
            with self.subTest(field=field):
                metadata = copy.deepcopy(self.metadata)
                metadata["downloads"]["server:default"][field] = (
                    {"sha256": "0" * 64} if field == "checksums" else "unexpected")
                with self.assertRaises(ValueError):
                    runtime.paper_download(metadata, self.pins)

    def test_corrupt_download_is_never_published(self):
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "server.jar"
            with patch.object(runtime, "fetch", return_value=io.BytesIO(b"bad")):
                with self.assertRaises(ValueError):
                    runtime.verified_download("unused", destination, "0" * 64)
            self.assertEqual([], list(Path(directory).iterdir()))

    def test_verified_cache_is_reused_without_download(self):
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "server.jar"
            payload = b"fixture"
            checksum = hashlib.sha256(payload).hexdigest()
            with patch.object(runtime, "fetch", return_value=io.BytesIO(payload)) as fetch:
                runtime.verified_download("unused", destination, checksum)
                runtime.verified_download("unused", destination, checksum)
                self.assertEqual(1, fetch.call_count)
            self.assertEqual(payload, destination.read_bytes())

    def test_corrupt_cache_is_rejected_without_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "server.jar"
            destination.write_bytes(b"altered")
            with patch.object(runtime, "fetch") as fetch:
                with self.assertRaises(ValueError):
                    runtime.verified_download("unused", destination, "0" * 64)
                fetch.assert_not_called()
            self.assertEqual(b"altered", destination.read_bytes())

    def test_symlink_is_rejected_without_touching_target(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "target"
            target.write_bytes(b"untouched")
            destination = Path(directory) / "server.jar"
            destination.symlink_to(target)
            with self.assertRaises(ValueError):
                runtime.verified_download("unused", destination, "0" * 64)
            self.assertEqual(b"untouched", target.read_bytes())


class PlatformWarningTest(unittest.TestCase):
    NOTICE = (
        "[12:34:56 WARN]: [oshi.software.os.mac.MacOperatingSystem] "
        "Unable to parse version 27.0 to a codename."
    )

    def filter_warnings(self, lines, system="Darwin", version="27.0.1"):
        script = (runtime.ROOT / "scripts/run-controlled-scenarios.sh").read_text()
        start = script.index("exclude_known_platform_warning() {")
        end = script.index("\nassert_normal_log() {", start)
        result = subprocess.run(
            ["/bin/bash", "-c", script[start:end] + "\n"
             'uname() { printf "%s\\n" "$WTP_SYSTEM"; }\n'
             + 'sw_vers() { printf "%s\\n" "$WTP_VERSION"; }\n'
             + "exclude_known_platform_warning\n"],
            input="\n".join(lines) + "\n", text=True, capture_output=True,
            env={"PATH": "/usr/bin:/bin", "WTP_SYSTEM": system, "WTP_VERSION": version},
            timeout=5, check=False,
        )
        self.assertIn(result.returncode, (0, 1), result.stderr)
        return result.stdout.splitlines()

    def test_only_exact_oshi_notice_is_allowed_on_observed_macos_versions(self):
        for version in ("27.0", "27.0.1"):
            with self.subTest(version=version):
                self.assertEqual([], self.filter_warnings([self.NOTICE], version=version))

    def test_macos_27_2_notice_is_allowed_only_on_27_2_1(self):
        new_notice = self.NOTICE.replace("27.0 to", "27.2 to")
        self.assertEqual([self.NOTICE], self.filter_warnings([self.NOTICE, new_notice], version="27.2.1"))
        for version in ("27.0.1", "27.2", "27.2.2"):
            with self.subTest(version=version):
                self.assertEqual([new_notice], self.filter_warnings([new_notice], version=version))

    def test_notice_remains_unexpected_on_other_hosts(self):
        for system, version in (("Linux", "27.0.1"), ("Darwin", "27.0.2"), ("Darwin", "28.0")):
            with self.subTest(system=system, version=version):
                self.assertEqual([self.NOTICE], self.filter_warnings([self.NOTICE], system, version))

    def test_other_notices_plugin_warnings_and_errors_are_not_hidden(self):
        unexpected = [
            self.NOTICE.replace("27.0 to", "28.0 to"),
            self.NOTICE.replace("MacOperatingSystem]", "DifferentLogger]"),
            "[12:34:56 WARN]: [1MB-WalkThePlank] Unexpected plugin warning",
            "[12:34:56 ERROR]: [1MB-WalkThePlank] Failed to enable",
            "[12:34:56 WARN]: *** Please update to the latest stable version on https://papermc.io/downloads/paper ***",
        ]
        self.assertEqual(unexpected, self.filter_warnings([self.NOTICE, *unexpected]))


if __name__ == "__main__":
    unittest.main()
