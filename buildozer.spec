[app]

# (str) Title of your application
title = CalcuBro

# (str) Package name
package.name = studymate

# (str) Package domain (needed for android/ios packaging)
package.domain = org.studymate

# (str) Source code where the main.py live
source.dir = .

# (list) Source files to include (let empty to include all the files)
source.include_exts = py,png,jpg,jpeg,webp,kv,atlas,ttf

# (list) List of inclusions using pattern matching
source.exclude_dirs = venv,.git,__pycache__,.buildozer,bin

# (str) Application versioning (method 1)
version = 1.0.0

# (str) Icon and presplash of the application
icon.filename = %(source.dir)s/img/choclito_2.png
presplash.filename = %(source.dir)s/img/choclito_2.png

# (list) Application requirements
# comma separated e.g. requirements = sqlite3,kivy
requirements = python3,kivy==2.3.0,plyer,pyjnius,android,openssl,pillow,python-dotenv,certifi

# (str) Supported orientation (one of landscape, sensorLandscape, portrait, sensorPortrait or all)
orientation = portrait

# (bool) Indicate if the application should be fullscreen or not
fullscreen = 0

# (list) Permissions
android.permissions = INTERNET,CAMERA,RECORD_AUDIO,POST_NOTIFICATIONS,FOREGROUND_SERVICE,FOREGROUND_SERVICE_DATA_SYNC,WAKE_LOCK,RECEIVE_BOOT_COMPLETED,VIBRATE,READ_MEDIA_IMAGES,READ_EXTERNAL_STORAGE

# (int) Target Android API, should be as high as possible.
android.api = 34

# (int) Minimum API your APK / AAB will support.
android.minapi = 24

# (int) Target Android API, should be as high as possible.
android.api = 34

# (int) Minimum API your APK / AAB will support.
android.minapi = 24

# (str) Android Build Tools version to use
android.build_tools_version = 34.0.0

# (str) Android NDK version to use
android.ndk = 25b

# (list) The Android archs to build for, choices: armeabi-v7a, arm64-v8a, x86, x86_64
android.archs = arm64-v8a,armeabi-v7a

# (list) List of service to declare (Name:entrypoint.py[:sticky])
services = StudyMateNotifier:service/main.py:foreground:sticky:foregroundServiceType=dataSync

# (bool) Accept SDK license agreements automatically
android.accept_sdk_license = True

[buildozer]

# (int) Log level (0 = error only, 1 = info, 2 = debug (with command output))
log_level = 2

# (int) Display warning if buildozer is run as root (0 = False, 1 = True)
warn_on_root = 1
