[app]
title = Pocket Envelope Tracker
package.name = pocketenvelopetracker
package.domain = org.nuwan.tracker
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json
version = 1.0
requirements = python3,kivy==2.3.0
orientation = portrait
fullscreen = 0

# Android SDK / NDK locked to pre-installed versions (prevents 38.0.0rc1 bug)
android.archs = arm64-v8a
android.api = 33
android.minapi = 21
android.ndk = 25b
android.build_tools = 34.0.0
android.skip_update = True
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
