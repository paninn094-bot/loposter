[app]
title = loposter
package.name = loposter
package.domain = org.loposter
source.dir = .
source.include_exts = py,png
source.exclude_dirs = data,bin,.buildozer,.github
version = 1.0

requirements = python3==3.11.13,hostpython3==3.11.13,kivy==2.3.1,pillow,libwebp,pyjnius,android,sqlite3,openssl,filetype

icon.filename = %(source.dir)s/icon.png
presplash.filename = %(source.dir)s/presplash.png
android.presplash_color = #0E0E11

orientation = portrait
fullscreen = 0

android.api = 34
android.minapi = 29
android.ndk = 28c
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True
p4a.branch = v2026.05.09

[buildozer]
log_level = 2
warn_on_root = 0
