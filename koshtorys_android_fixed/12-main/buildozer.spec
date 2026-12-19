[app]
title = Кошторис
package.name = koshtorys
package.domain = org.koshtorys
source.dir = progekt_caculate
source.include_exts = py
version = 1.0.0
requirements = python3,kivy==2.3.1,pyjnius,android
orientation = portrait
fullscreen = 0
android.permissions = (name=android.permission.WRITE_EXTERNAL_STORAGE;maxSdkVersion=28)
android.api = 35
android.minapi = 24
android.archs = arm64-v8a, armeabi-v7a
android.allow_backup = False
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
