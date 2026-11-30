#!/bin/bash
# Joga de verdade no Android de mentira: nome, mundo, andar, fechar e abrir. SEM internet (nao cria jogador no servidor).
mkdir -p fotos
P=io.github.ultimosobrevivente.nativo
foto() { adb exec-out screencap -p > "fotos/$1.png"; }
X() { echo $((OX + $1 * ESC / 2)); }  # ESC = escala x 2
Y() { echo $((OY + $1 * ESC / 2)); }
toque() { adb shell input tap $(X $1) $(Y $2); }
abrir() { adb shell am start -W -n $P/org.kivy.android.PythonActivity; }
adb shell svc wifi disable; adb shell svc data disable; adb shell cmd connectivity airplane-mode enable
sleep 5
adb shell ping -c1 -W3 8.8.8.8 > /dev/null 2>&1 && { echo "AINDA TEM INTERNET: nao testo"; exit 1; }
adb shell settings put secure immersive_mode_confirmations confirmed
adb install -r nativo/bin/*.apk || exit 1
adb logcat -G 16M; adb logcat -c
abrir; sleep 35; foto 1_abriu
toque 640 362; sleep 4; foto 2_teclado
adb shell input text ClaudeTeste; sleep 3; foto 3_digitou
adb shell input keyevent 66; sleep 20; foto 4_menu
toque 640 315; sleep 4; foto 5_mundos
toque 500 530; sleep 4; foto 6_teclado_mundo
adb shell input text Teste; sleep 2
adb shell input keyevent 66; sleep 75; foto 7_jogo
for i in 1 2 3; do
  adb shell input touchscreen swipe $(X 200) $(Y 450) $(X 320) $(Y 450) 2500
done
foto 8_andou; sleep 10
adb shell input keyevent 3; sleep 4
adb shell run-as $P find files/dados -type f | tee fotos/saves.txt
adb shell am force-stop $P; sleep 2
abrir; sleep 25; foto 9_abriu_de_novo
toque 640 315; sleep 4; foto 10_mundo_continua
adb logcat -d > fotos/logcat.txt
grep -E "NATIVO|Error|Traceback|FATAL| File " fotos/logcat.txt | grep -i "python\|AndroidRuntime" | tail -n 90
grep -q "NATIVO: aparelho $ESPERADO" fotos/logcat.txt || { echo "APARELHO ERRADO"; exit 1; }
grep -q "NATIVO: ERRO" fotos/logcat.txt && { echo "O JOGO DEU ERRO"; exit 1; }
grep -q "mundos/mundo_1.json\|save.json" fotos/saves.txt || { echo "NAO SALVOU"; exit 1; }
echo "TESTE COMPLETO"
