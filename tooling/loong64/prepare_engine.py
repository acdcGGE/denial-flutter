#!/usr/bin/env python3
"""Prepare a synced denial-flutter checkout for a LoongArch64 engine build.

This applies the same patches/overlays locally and in CI:
  * patches/flutter/0010-loong64-sysroot-compat.patch
  * patches/dart/0001-add-loongarch64-support.patch
  * engine/src/flutter/loong64/ overlay files

Run from the repository root (or pass --root <repo>).
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path

ANGLE_COMMIT = "a8d74ca3e5e9e4ffa241330ceedcbe302443e472"
ANGLE_REPO = "https://github.com/google/angle.git"

# vulkan-deps tracks these as git submodules, but gclient does not initialize
# submodules. Fetch the exact gitlink commits from GitHub so the directories
# referenced by Flutter's GN files exist.
VULKAN_SUBMODULES = {
    "glslang/src": "https://github.com/KhronosGroup/glslang.git",
    "spirv-cross/src": "https://github.com/KhronosGroup/SPIRV-Cross.git",
    "spirv-headers/src": "https://github.com/KhronosGroup/SPIRV-Headers.git",
    "spirv-tools/src": "https://github.com/KhronosGroup/SPIRV-Tools.git",
    "vulkan-headers/src": "https://github.com/KhronosGroup/Vulkan-Headers.git",
}


def run(cmd: list[str], cwd: Path | None = None) -> None:
    print("+", " ".join(cmd))
    subprocess.run(cmd, cwd=cwd, check=True)


def apply_patch(repo: Path, patch: Path, marker: Path | None = None) -> None:
    if marker is not None and marker.exists():
        print(f"skip {patch.name}: {marker} already exists")
        return
    check = subprocess.run(
        ["git", "-C", str(repo), "apply", "--check", "--whitespace=nowarn", str(patch)],
        capture_output=True,
        text=True,
    )
    if check.returncode == 0:
        run(["git", "-C", str(repo), "apply", "--whitespace=nowarn", str(patch)])
        return
    reverse = subprocess.run(
        ["git", "-C", str(repo), "apply", "--check", "--reverse", "--whitespace=nowarn", str(patch)],
        capture_output=True,
        text=True,
    )
    if reverse.returncode == 0:
        print(f"skip {patch.name}: already applied")
        return
    raise RuntimeError(f"cannot apply {patch}:\n{check.stderr}")


def apply_overlay(repo: Path) -> None:
    flutter = repo / "engine" / "src" / "flutter"
    loong64 = flutter / "loong64"
    third_party = flutter / "third_party"

    # Upstream unicode-org/icu uses icu4c/source; flutter sources reference
    # third_party/icu/source.
    icu_source = third_party / "icu" / "source"
    icu_source.parent.mkdir(parents=True, exist_ok=True)
    if icu_source.exists() or icu_source.is_symlink():
        if icu_source.is_symlink():
            icu_source.unlink()
        else:
            shutil.rmtree(icu_source)
    icu_source.symlink_to("icu4c/source")

    # BUILD.gn files and helper scripts missing from upstream mirrors.
    shutil.copytree(loong64 / "third_party_gn", third_party, dirs_exist_ok=True)

    extra_files = loong64 / "third_party_files"
    if extra_files.is_dir():
        shutil.copytree(extra_files, third_party, dirs_exist_ok=True)

    # swiftshader triggers LLVM asserts on loong64 and is test-only.
    stub = loong64 / "third_party_stubs" / "swiftshader"
    if stub.is_dir():
        target = third_party / "swiftshader"
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(stub, target)

    # Keep a single icudtl.dat source under loong64/icu; upstream BUILD.gn
    # files reference //flutter/third_party/icu/flutter/icudtl.dat.
    icu_data = third_party / "icu" / "flutter" / "icudtl.dat"
    icu_data.parent.mkdir(parents=True, exist_ok=True)
    if icu_data.is_symlink() or icu_data.exists():
        icu_data.unlink()
    icu_data.symlink_to("../../../loong64/icu/flutter/icudtl.dat")

    # Host toolchain must use the host /usr instead of the bullseye sysroot
    # (its libstdc++ lacks std::bit_cast required by Dart).
    host_sysroot = repo / "engine" / "src" / "build" / "linux" / "debian_bullseye_amd64-sysroot"
    if host_sysroot.exists():
        shutil.rmtree(host_sysroot)
    host_sysroot.mkdir(parents=True)
    for name, target in (("usr", "/usr"), ("lib", "/lib"), ("lib64", "/lib64")):
        (host_sysroot / name).symlink_to(target)


def ensure_vulkan_deps(repo: Path) -> None:
    vulkan_deps = repo / "engine" / "src" / "flutter" / "third_party" / "vulkan-deps"
    if not vulkan_deps.is_dir():
        raise RuntimeError(f"missing vulkan-deps checkout: {vulkan_deps}")
    for rel, url in VULKAN_SUBMODULES.items():
        target = vulkan_deps / rel
        if target.is_dir() and any(target.iterdir()):
            print(f"skip vulkan-deps/{rel}: already populated")
            continue
        commit = subprocess.check_output(
            ["git", "-C", str(vulkan_deps), "rev-parse", f"HEAD:{rel}"],
            text=True,
        ).strip()
        print(f"fetch vulkan-deps/{rel} @ {commit}")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            run(["git", "init", "-q"], cwd=tmp_path)
            run(["git", "remote", "add", "origin", url], cwd=tmp_path)
            run(["git", "fetch", "--depth", "1", "origin", commit], cwd=tmp_path)
            run(["git", "checkout", "-q", "FETCH_HEAD"], cwd=tmp_path)
            if target.exists():
                shutil.rmtree(target)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(tmp_path, target)


def fetch_angle(repo: Path) -> None:
    flutter = repo / "engine" / "src" / "flutter"
    dest = flutter / "third_party" / "angle" / "include"
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        run(["git", "init", "-q"], cwd=tmp_path)
        run(["git", "remote", "add", "origin", ANGLE_REPO], cwd=tmp_path)
        run(["git", "sparse-checkout", "init", "--cone"], cwd=tmp_path)
        run(["git", "sparse-checkout", "set", "include"], cwd=tmp_path)
        run(
            ["git", "fetch", "--depth", "1", "--filter=blob:none", "origin", ANGLE_COMMIT],
            cwd=tmp_path,
        )
        run(["git", "checkout", "-q", "FETCH_HEAD"], cwd=tmp_path)
        if dest.exists():
            shutil.rmtree(dest)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(tmp_path / "include", dest)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help="Path to the denial-flutter repository",
    )
    parser.add_argument(
        "--fetch-angle",
        action="store_true",
        help=f"Fetch pinned ANGLE headers ({ANGLE_COMMIT[:12]}) into third_party/angle",
    )
    args = parser.parse_args()
    repo = args.root.resolve()

    apply_patch(repo, repo / "patches" / "flutter" / "0010-loong64-sysroot-compat.patch")
    apply_patch(
        repo / "engine" / "src" / "flutter" / "third_party" / "dart",
        repo / "patches" / "dart" / "0001-add-loongarch64-support.patch",
        marker=repo
        / "engine"
        / "src"
        / "flutter"
        / "third_party"
        / "dart"
        / "runtime"
        / "vm"
        / "compiler"
        / "backend"
        / "flow_graph_compiler_loong64.cc",
    )
    apply_overlay(repo)
    ensure_vulkan_deps(repo)
    if args.fetch_angle:
        fetch_angle(repo)
    print("LoongArch64 engine sources prepared.")


if __name__ == "__main__":
    main()
