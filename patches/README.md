# Patch sets

Only patches listed as **active** are applied by `tooling/loong64/prepare_engine.py`
and by the `loong64-engine.yml` workflow.

## Active

* `flutter/0010-loong64-sysroot-compat.patch`
  * Rewrites `third_party/icu/...` includes to sysroot `<unicode/...>` headers,
    guards pango autoptr helpers, and replaces `std::*f` math calls with the C
    overloads for the loong64 sysroot toolchain.
* `dart/0001-add-loongarch64-support.patch`
  * LoongArch64 Dart VM/compiler/runtime support, including the corrected
    loong64 runtime offsets, QuadStackSlot handling, and
    `SubtractImmediateBranchOverflow` INT64_MIN fix.

## Optional / not applied by default

* `dart/optional/0002-fix-unwinding-records-for-windows-linux-loong64-cross-build.patch`
  * Allows cross-building the Linux loong64 `gen_snapshot` on Windows/macOS
    hosts. CI builds on Ubuntu only, so it is not applied by default.

## Removed stale patches

The flutter-ci patch set (`patches/flutter/0000`, `0002`, `0004`, `0007`,
`0009`) was removed: `0000` and `0009` no longer apply to this branch, and the
branch already carries the loong64 toolchain/sysroot support. Applying `0004`
would instantiate arm/arm64 toolchains whose sysroots are not installed.
