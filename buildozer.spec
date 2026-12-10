[app]
title = Pocket Envelope Tracker
package.name = pocketenvelopetracker
package.domain = org.nuwan.tracker
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json
version = 1.0
requirements = python3==3.11.5,kivy==2.3.0
orientation = portrait
fullscreen = 0

# Android SDK / NDK locked to pre-installed versions
android.archs = arm64-v8a
android.api = 33
android.minapi = 21
android.ndk = 25b
android.build_tools = 34.0.0
android.skip_update = True
android.accept_sdk_license = True

# Pin python-for-android to a stable release compatible with Python 3.11 + Kivy 2.3.0
p4a.branch = release-2024.01.21

[buildozer]
log_level = 2
warn_on_root = 1
