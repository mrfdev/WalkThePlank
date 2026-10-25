#!/usr/bin/env python3
"""Fetch pinned test JARs only; never start or modify a server profile."""

import hashlib
import json
from pathlib import Path
import re
import tempfile
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parent.parent
USER_AGENT = "WalkThePlank-Compatibility/2.9.1 (https://github.com/mrfdev/WalkThePlank)"


def release_properties(path):
    values = {}
    for line in path.read_text().splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, value = line.split("=", 1)
        if key in values:
            raise ValueError(f"Duplicate release property: {key}")
        values[key] = value
    return values


def validate_pins(properties):
    target = properties["paperTarget"]
    build = properties["paperMinimumBuild"]
    if not re.fullmatch(r"26\.3", target) or not re.fullmatch(r"[1-9][0-9]*", build):
        raise ValueError("Test runtime must stay on the exact Paper 26.3 release line")
    if properties["paperChannel"] != "STABLE":
        raise ValueError("Test runtime must use the STABLE channel")
    if properties["paperApiVersion"] != f"{target}.build.{build}-stable":
        raise ValueError("Server build must match the exact stable compile API")
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", properties["placeholderApiVersion"]):
        raise ValueError("PlaceholderAPI must use an exact release")
    for key in ("paperServerSha256", "placeholderApiServerSha256"):
        if not re.fullmatch(r"[0-9a-f]{64}", properties[key]):
            raise ValueError(f"Invalid pinned SHA-256: {key}")


def paper_download(metadata, properties):
    target = properties["paperTarget"]
    build = properties["paperMinimumBuild"]
    if metadata["id"] != int(build) or metadata["channel"] != "STABLE":
        raise ValueError("Fill metadata does not identify the pinned STABLE build")
    download = metadata["downloads"]["server:default"]
    checksum = properties["paperServerSha256"]
    name = f"paper-{target}-{build}.jar"
    expected_url = f"https://fill-data.papermc.io/v1/objects/{checksum}/{name}"
    if (download["checksums"]["sha256"] != checksum
            or download["name"] != name or download["url"] != expected_url):
        raise ValueError("Fill download does not match the reviewed name, URL and checksum")
    return download["url"], name, checksum


def fetch(url):
    return urlopen(Request(url, headers={"User-Agent": USER_AGENT}), timeout=60)


def verified_download(url, destination, checksum):
    if destination.is_symlink():
        raise ValueError(f"Refusing symlinked runtime input: {destination}")
    if destination.is_file():
        if hashlib.sha256(destination.read_bytes()).hexdigest() == checksum:
            print(f"Verified cached test input: {destination.name}")
            return
        raise ValueError(f"Cached test input has an unexpected checksum: {destination}")
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as output:
            temporary = Path(output.name)
            digest = hashlib.sha256()
            with fetch(url) as response:
                while chunk := response.read(1024 * 1024):
                    output.write(chunk)
                    digest.update(chunk)
        if digest.hexdigest() != checksum:
            raise ValueError(f"Downloaded test input failed SHA-256 verification: {destination.name}")
        temporary.replace(destination)
        print(f"Downloaded and verified test input: {destination.name}")
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main():
    properties = release_properties(ROOT / "gradle.properties")
    validate_pins(properties)
    cache = ROOT / ".gradle" / "test-runtime"
    if cache.parent.is_symlink() or cache.is_symlink():
        raise ValueError("Refusing a symlinked test-runtime cache")
    cache.mkdir(parents=True, exist_ok=True)
    metadata_url = ("https://fill.papermc.io/v3/projects/paper/versions/"
                    f"{properties['paperTarget']}/builds/{properties['paperMinimumBuild']}")
    with fetch(metadata_url) as response:
        metadata = json.load(response)
    url, name, checksum = paper_download(metadata, properties)
    verified_download(url, cache / name, checksum)
    version = properties["placeholderApiVersion"]
    name = f"PlaceholderAPI-{version}.jar"
    verified_download(
        f"https://github.com/PlaceholderAPI/PlaceholderAPI/releases/download/{version}/{name}",
        cache / name, properties["placeholderApiServerSha256"])


if __name__ == "__main__":
    main()
