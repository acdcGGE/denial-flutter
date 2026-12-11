# Simplified .gclient for loong64 engine build.
# Excludes android, fuchsia, esbuild downloads (not needed for linux loong64).
# depot_tools is cloned separately (see workflow step).

solutions = [{
  "managed": False,
  "name": ".",
  "url": "https://github.com/acdcGGE/denial-flutter.git",
  "custom_vars": {
    "download_linux_deps": True,
    "download_android_deps": False,
    "download_windows_deps": False,
    "download_emsdk": False,
    "download_fuchsia_deps": False,
  }
}]
