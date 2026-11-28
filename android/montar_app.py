"""Monta o app Android (APK) do Ultimo Sobrevivente, sem Android Studio.

Uso:  python android/montar_app.py
Saida: android/saida/UltimoSobrevivente.apk  (instala direto no celular)

Precisa das ferramentas em C:/Users/MEURER/android-ferramentas (Java 17 e Android SDK).
A chave que assina o app fica em android-ferramentas/chave (NAO perder: a Play Store exige a mesma chave
para as atualizacoes).
"""
import glob
import os
import secrets
import shutil
import subprocess
import sys
import zipfile

AQUI = os.path.dirname(os.path.abspath(__file__))
FER = r"C:\Users\MEURER\android-ferramentas"
JDK = glob.glob(os.path.join(FER, "jdk", "*"))[0]
SDK = os.path.join(FER, "sdk")
BT = sorted(glob.glob(os.path.join(SDK, "build-tools", "*")))[-1]
ANDROID_JAR = sorted(glob.glob(os.path.join(SDK, "platforms", "android-*", "android.jar")))[-1]
TMP = os.path.join(AQUI, "saida", "tmp")
SAIDA = os.path.join(AQUI, "saida")
CHAVE_DIR = os.path.join(FER, "chave")
CHAVE = os.path.join(CHAVE_DIR, "ultimo.keystore")
SENHA = os.path.join(CHAVE_DIR, "senha.txt")


def rodar(*args):
    vis = ["***" if ("pass" in str(a) and ":" in str(a)) or (i > 0 and "pass" in str(args[i - 1])) else str(a)
           for i, a in enumerate(args)]  # nao mostra a senha da chave
    print(">", os.path.basename(vis[0]), " ".join(vis[1:])[:140])
    subprocess.run([str(a) for a in args], check=True)


def bt(nome):
    for ext in (".exe", ".bat", ""):
        p = os.path.join(BT, nome + ext)
        if os.path.exists(p):
            return p
    p = os.path.join(BT, "lib", nome + ".jar")
    return p


def main():
    shutil.rmtree(TMP, ignore_errors=True)
    os.makedirs(os.path.join(TMP, "classes"))
    os.makedirs(os.path.join(TMP, "res"))
    env_java = os.path.join(JDK, "bin")
    os.environ["JAVA_HOME"] = JDK
    os.environ["PATH"] = env_java + os.pathsep + os.environ["PATH"]

    # 1) imagens e arquivos do app
    rodar(bt("aapt2"), "compile", "--dir", os.path.join(AQUI, "res"), "-o", os.path.join(TMP, "res.zip"))
    base = os.path.join(TMP, "base.apk")
    rodar(bt("aapt2"), "link", "-o", base, "-I", ANDROID_JAR, "--manifest", os.path.join(AQUI, "AndroidManifest.xml"),
          "--min-sdk-version", "24", "--target-sdk-version", "34", os.path.join(TMP, "res.zip"))

    # 2) o codigo (Java -> dex)
    fontes = glob.glob(os.path.join(AQUI, "src", "**", "*.java"), recursive=True)
    rodar(os.path.join(env_java, "javac"), "-encoding", "UTF-8", "--release", "8", "-classpath", ANDROID_JAR,
          "-d", os.path.join(TMP, "classes"), *fontes)
    classes = glob.glob(os.path.join(TMP, "classes", "**", "*.class"), recursive=True)
    rodar(bt("d8"), "--min-api", "24", "--lib", ANDROID_JAR, "--output", TMP, *classes)

    # 3) junta tudo num APK
    sem_assinar = os.path.join(TMP, "sem_assinar.apk")
    shutil.copy(base, sem_assinar)
    with zipfile.ZipFile(sem_assinar, "a", zipfile.ZIP_DEFLATED) as z:
        z.write(os.path.join(TMP, "classes.dex"), "classes.dex")
    alinhado = os.path.join(TMP, "alinhado.apk")
    rodar(bt("zipalign"), "-f", "-p", "4", sem_assinar, alinhado)

    # 4) chave do app (criada uma vez so)
    os.makedirs(CHAVE_DIR, exist_ok=True)
    if not os.path.exists(CHAVE):
        senha = secrets.token_urlsafe(18)
        with open(SENHA, "w") as f:
            f.write(senha)
        rodar(os.path.join(env_java, "keytool"), "-genkeypair", "-keystore", CHAVE, "-alias", "ultimo",
              "-keyalg", "RSA", "-keysize", "2048", "-validity", "10000", "-storepass", senha, "-keypass", senha,
              "-dname", "CN=Ultimo Sobrevivente, O=Ultimo Sobrevivente, C=BR")
    senha = open(SENHA).read().strip()

    # 5) assina
    os.makedirs(SAIDA, exist_ok=True)
    final = os.path.join(SAIDA, "UltimoSobrevivente.apk")
    rodar(bt("apksigner"), "sign", "--ks", CHAVE, "--ks-key-alias", "ultimo", "--ks-pass", "pass:" + senha,
          "--key-pass", "pass:" + senha, "--out", final, alinhado)
    rodar(bt("apksigner"), "verify", final)
    shutil.rmtree(TMP, ignore_errors=True)
    print("PRONTO:", final, os.path.getsize(final) // 1024, "KB")


if __name__ == "__main__":
    sys.exit(main())
