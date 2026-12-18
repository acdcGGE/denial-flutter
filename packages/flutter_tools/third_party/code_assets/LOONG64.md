# LoongArch64 vendored code_assets

This directory is a copy of `code_assets` 2.1.0 (the version required by
`packages/flutter_tools/pubspec.yaml`) from
https://pub.dev/packages/code_assets/versions/2.1.0, with LoongArch64 support
and stock-Dart-SDK compatibility added:

* `Architecture.loong64` constant and `Architecture.values` entry.
* `Architecture.fromAbi` matches `linux_loong64` / `fuchsia_loong64` by ABI
  string instead of referencing `Abi.linuxLoong64` / `Abi.fuchsiaLoong64`
  (stock Dart SDKs do not declare those constants).
* `ArchitectureSyntax` knows `loong64` for hook protocol serialization.
* ELF validator recognizes `EM_LOONGARCH` (258) as `Architecture.loong64`.
* PE validator recognizes `IMAGE_FILE_MACHINE_LOONGARCH64` (0x6264).

Vendoring keeps the dependency pinned and auditable inside this repository and
lets `flutter_tools` analysis and tests run with stock Dart SDKs as well as the
patched loong64 SDK.
