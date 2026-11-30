#!/bin/bash
# Instala o app no Android de mentira, joga um pouco, tira fotos e guarda os avisos do sistema.
mkdir -p fotos
P=io.github.ultimosobrevivente.nativo
foto() { adb exec-out screencap -p > "fotos/$1.png"; }
adb install -r nativo/bin/*.apk || exit 1
adb logcat -c
adb shell am start -W -n $P/org.kivy.android.PythonActivity
sleep 40; foto 1_abriu
adb shell wm size
adb shell input tap 960 525; sleep 4; foto 2_toque_no_nome
adb shell input text ClaudeTeste; sleep 3; foto 3_digitou
adb shell input keyevent 66; sleep 8; foto 4_depois_do_enter
adb shell pidof $P > fotos/pid.txt && echo "app aberto: $(cat fotos/pid.txt)" || echo "APP FECHOU"
adb logcat -d > fotos/logcat.txt
grep -E "python|SDL|AndroidRuntime|FATAL|DEBUG  " fotos/logcat.txt | tail -n 120
