# LoongArch64 ICU data (`icudtl.dat`)

This directory is the single source of the `icudtl.dat` shipped by the
LoongArch64 engine. `tooling/loong64/prepare_engine.py` symlinks it into
`engine/src/flutter/third_party/icu/flutter/icudtl.dat`, which is the path
referenced by upstream `build/archives/BUILD.gn` and
`impeller/toolkit/interop/BUILD.gn`. No second copy of the data is stored in
the repository.

## Provenance

* Source: the ICU 80.0.1 tree pinned in `DEPS`
  (`engine/src/flutter/third_party/icu` at
  `6939a0c91457f5915c1cd20c1f3f37323a3656c9`).
* Item list: `items.txt` in this directory (31 items).
  * The original loong64 data file was an ICU 77 trimmed package with 20 items.
  * `brkitr/word_ja.brk` is not shipped by ICU 80, so it was dropped.
  * ICU 80's `brkitr/ja.res`, `brkitr/root.res`, and `zone/tzdbNames.res`
    reference additional break-iterator/zone items; their dependency closure
    was added so `icupkg` reports no missing dependencies.
* Table-of-contents prefix: `icudt80l`.
* SHA-256: `06aad421749f7e1fb37ff0585724f2b14b5bc810b8d1c2bab67ae38f8decdda2`.

## Regeneration

Build ICU 80 from the pinned source and use its `icupkg` (the bundled ICU 80
`icupkg` matches the data version; system ICU tools may be older):

```sh
# 1. Configure/build host ICU 80 (only icupkg + data are needed).
cd engine/src/flutter/third_party/icu/icu4c/source
./configure --disable-samples --disable-tests --disable-extras
make -j"$(nproc)"

# 2. Create the trimmed package with the same TOC prefix ICU 80 expects.
./bin/icupkg \
  -s data/out/build/icudt80l \
  --toc_prefix icudt80l \
  -a ../../../../loong64/icu/flutter/items.txt \
  new ../../../../loong64/icu/flutter/icudtl.dat

sha256sum ../../../../loong64/icu/flutter/icudtl.dat
```

The package should build without dependency warnings. Verify it with both a
host ICU 80 build and the target sysroot ICU (currently ICU 78.3 in the
loong64 trixie sysroot): `udata_setCommonData` must succeed and
`ucnv_open("windows-1252")`, `ures_open("en")`, and `ubrk_open(UBRK_WORD,
"en", ...)` must return valid objects.
