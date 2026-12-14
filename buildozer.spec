[app]
title = Matnchin License Manager
package.name = matnchinmanager
package.domain = ir.matnchin
source.dir = .
source.include_exts = py,png,jpg,kv,atlas
source.exclude_dirs = .git,bin,__pycache__
version = 1.0.1
requirements = python3,kivy,cryptography
orientation = portrait
fullscreen = 0

# Android settings belong in the [app] section.
android.api = 35
android.minapi = 23
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True
android.permissions = READ_EXTERNAL_STORAGE
p4a.branch = develop

[buildozer]
log_level = 2
warn_on_root = 1
