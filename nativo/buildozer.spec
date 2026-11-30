[app]
title = Ultimo Sobrevivente
package.name = nativo
package.domain = io.github.ultimosobrevivente
source.dir = app
source.include_exts = py,png
version = 1.5
android.numeric_version = 1024600
requirements = python3==3.10.12,hostpython3==3.10.12,pygame,numpy,openssl,certifi,websocket-client
icon.filename = %(source.dir)s/icone.png
orientation = landscape
fullscreen = 1
android.permissions = INTERNET
android.api = 34
android.minapi = 24
android.ndk = 25b
android.accept_sdk_license = True
android.archs = arm64-v8a
p4a.branch = v2024.01.21

[buildozer]
log_level = 2
warn_on_root = 0
