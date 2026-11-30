"""Assina o app nativo no computador do Leandro. Uso: python nativo/assinar.py entrada.apk saida.apk
A senha vai por arquivo: nunca aparece na tela nem na linha de comando."""
import glob, os, secrets, subprocess, sys
F = r"C:\Users\MEURER\android-ferramentas"
JDK = glob.glob(os.path.join(F, "jdk", "*"))[0]
BT = os.path.join(F, "sdk", "build-tools", "34.0.0")
D = os.path.join(F, "chave-nativo")
KS, SE = os.path.join(D, "nativo.keystore"), os.path.join(D, "senha.txt")
J = os.path.join(JDK, "bin", "java.exe")
os.makedirs(D, exist_ok=True)
if not os.path.exists(KS):
    if not os.path.exists(SE):
        with open(SE, "w") as f:
            f.write(secrets.token_urlsafe(24))
    subprocess.run([os.path.join(JDK, "bin", "keytool.exe"), "-genkeypair", "-keystore", KS, "-alias", "nativo",
                    "-keyalg", "RSA", "-keysize", "3072", "-validity", "10000", "-storepass:file", SE,
                    "-dname", "CN=Ultimo Sobrevivente, C=BR"], check=True)
A = [J, "-jar", os.path.join(BT, "lib", "apksigner.jar")]
tmp = sys.argv[2] + ".tmp"
subprocess.run([os.path.join(BT, "zipalign.exe"), "-f", "-p", "4", sys.argv[1], tmp], check=True)
subprocess.run(A + ["sign", "--ks", KS, "--ks-key-alias", "nativo", "--ks-pass", "file:" + SE, "--out", sys.argv[2], tmp],
               check=True)
os.remove(tmp)
subprocess.run(A + ["verify", sys.argv[2]], check=True)
print("assinado e conferido")
