# LoongArch64 engine overlay

This directory contains the LoongArch64-specific overlay for the synced
Flutter engine. `tooling/loong64/prepare_engine.py` applies the patches and
copies these files into place both locally and in the
`.github/workflows/loong64-engine.yml` CI job.

## Layout

* `third_party_gn/`
  * `BUILD.gn` files for third-party dependencies whose upstream mirrors do
    not ship Flutter's GN build files (or whose files were stripped from the
    public mirrors).
  * `icu/BUILD.gn` links the toolchain sysroot's prebuilt `icuuc`/`icui18n`
    instead of building bundled ICU sources, and keeps headers aligned with
    the linked library via `<unicode/...>` (see
    `patches/flutter/0010-loong64-sysroot-compat.patch`).
  * `flatbuffers/copy_flatc.py` builds flatc from the vendored flatbuffers
    sources instead of relying on a prebuilt `/tmp/flatc`.
* `third_party_files/`
  * Extra files missing from upstream mirrors, e.g.
    `boringssl/src/include/openssl/target.h`.
* `third_party_stubs/swiftshader/`
  * Test-only SwiftShader stub. The real SwiftShader triggers LLVM assertions
    on loong64 and is not needed for engine archives.
* `icu/flutter/`
  * `icudtl.dat` and its `items.txt`/`README.md` provenance notes. This is
    the single stored copy; the prepare script symlinks it into
    `third_party/icu/flutter/icudtl.dat`.

## What the prepare script does

1. Applies `patches/flutter/0010-loong64-sysroot-compat.patch` to the Flutter
   tree (ICU/pango/math sysroot compatibility).
2. Applies `patches/dart/0001-add-loongarch64-support.patch` to
   `third_party/dart` (LoongArch64 VM/compiler support, QuadStackSlot,
   `SubtractImmediateBranchOverflow` INT64_MIN handling, and corrected loong64
   runtime offsets).
3. Symlinks `third_party/icu/source -> icu4c/source` to match Flutter's
   expected path.
4. Copies `third_party_gn/`, `third_party_files/`, and the SwiftShader stub
   into `third_party/`.
5. Symlinks the single `icu/flutter/icudtl.dat` into
   `third_party/icu/flutter/icudtl.dat`.
6. Replaces `build/linux/debian_bullseye_amd64-sysroot` with symlinks to the
   host `/usr`, `/lib`, and `/lib64` so host tools use the host libstdc++
   (`std::bit_cast`).
7. With `--fetch-angle`, sparse-fetches ANGLE headers at pinned commit
   `a8d74ca3e5e9e4ffa241330ceedcbe302443e472` from
   `https://github.com/google/angle.git` into `third_party/angle/include`.

## Other source fixes

* `engine/src/flutter/impeller/renderer/backend/vulkan/debug_report_vk.h`
  includes `<memory>` for `std::unique_ptr`.
* The older dirty-checkout edits to `third_party/canvaskit/BUILD.gn` and
  `third_party/tonic/BUILD.gn` were not carried over: `canvaskit` is a
  wasm-only target and `tonic/filesystem/filesystem/windows_utils.h` is
  Windows-only and present in this branch, so neither affects the Linux
  loong64 build.
