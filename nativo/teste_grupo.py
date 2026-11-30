"""Dois jogadores de mentira conversam numa sala sorteada do canal ao vivo. Nao grava nada no servidor."""
import os
import sys
import time
import uuid

os.environ["ANDROID_ARGUMENT"] = "1"
sys.path.insert(0, os.getcwd())
import online  # noqa: E402

sala = "teste-claude-" + uuid.uuid4().hex
a, b = online.GrupoNativo(), online.GrupoNativo()
a.entrar(sala, "A")
b.entrar(sala, "B")
fim = time.time() + 25
while time.time() < fim and not (a.canal.pronto and b.canal.pronto):
    time.sleep(0.1)
assert a.canal.pronto and b.canal.pronto, "nao conectou"
t0, recebi = time.time(), []
a.enviar("pos", {"nick": "A", "x": 1})
b.enviar("pos", {"nick": "B", "x": 2})
ra, rb = [], []
while time.time() - t0 < 10 and not (ra and rb):
    ra += a.pegar()
    rb += b.pegar()
    time.sleep(0.01)
print("A recebeu", ra, "| B recebeu", rb, "| segundos", round(time.time() - t0, 2))
assert ra and ra[0]["payload"]["x"] == 2 and rb and rb[0]["payload"]["x"] == 1
a.sair()
b.sair()
print("GRUPO OK")
