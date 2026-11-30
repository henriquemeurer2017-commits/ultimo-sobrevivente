"""Conversa com o servidor do jogo (Supabase): nomes unicos e amizades.

Cada aparelho tem uma CHAVE secreta (guardada no recorde) que prova quem e o dono do nome.
Os pedidos vao em segundo plano: o jogo nunca trava esperando a internet.
"""
import json
import os
import sys
import threading
import uuid

SUPA_URL = "https://unhrkhisgyguqiezahgf.supabase.co"
SUPA_KEY = "sb_publishable_mbKUph-vCY6eXbZXoSjLTw_wBgOa7Jr"  # chave publica (feita para ir dentro do jogo)
NAVEGADOR = sys.platform == "emscripten"
ANDROID = "ANDROID_ARGUMENT" in os.environ


def contexto():
    """Conexao segura. No Android os certificados vem do pacote certifi. A conferencia NUNCA e desligada."""
    import ssl
    if ANDROID:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    return ssl.create_default_context()


class Online:
    def __init__(self, ligado=True):
        self.ligado = ligado
        self.n = 0
        self.esperando = {}   # id -> funcao que recebe (ok, resposta)
        self.prontos = []     # respostas que chegaram (no computador)
        self.trava = threading.Lock()

    def chamar(self, fn, args, quando_chegar):
        """Chama uma funcao do servidor. quando_chegar(ok, resposta) roda depois, sem travar o jogo."""
        if not self.ligado:
            quando_chegar(False, "desligado")
            return
        self.n += 1
        id_ = f"r{self.n}"
        self.esperando[id_] = quando_chegar
        corpo = json.dumps(args)
        if NAVEGADOR:
            try:
                import platform
                platform.window.supaRpc(id_, fn, corpo)
            except Exception as e:
                self.esperando.pop(id_, None)
                quando_chegar(False, str(e))
            return

        def ir():
            import urllib.request
            try:
                req = urllib.request.Request(f"{SUPA_URL}/rest/v1/rpc/{fn}", data=corpo.encode("utf-8"), method="POST",
                                             headers={"apikey": SUPA_KEY, "Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=12, context=contexto()) as r:
                    res = (True, json.loads(r.read().decode("utf-8")))
            except Exception as e:
                res = (False, str(e))
            with self.trava:
                self.prontos.append((id_, res))
        threading.Thread(target=ir, daemon=True).start()

    def atualizar(self):
        """Chamar todo quadro: entrega as respostas que chegaram."""
        if not self.esperando:
            return
        chegou = []
        if NAVEGADOR:
            try:
                import platform
                for id_ in list(self.esperando):
                    s = str(platform.window.supaPegar(id_) or "")
                    if s and s not in ("null", "undefined"):
                        d = json.loads(s)
                        try:
                            resp = json.loads(d.get("txt") or "null")
                        except Exception:
                            resp = d.get("txt")
                        chegou.append((id_, (bool(d.get("ok")), resp)))
            except Exception:
                pass
        else:
            with self.trava:
                chegou, self.prontos = self.prontos, []
        for id_, (ok, resp) in chegou:
            f = self.esperando.pop(id_, None)
            if f:
                try:
                    f(ok, resp)
                except Exception as e:
                    print("online: erro na resposta", e)


def nova_chave():
    return uuid.uuid4().hex + uuid.uuid4().hex


class GrupoSite:
    """Canal ao vivo do grupo (jogar junto). Cada mundo tem uma SALA com o nome do dono do mundo.
    Por enquanto so funciona no site (navegador)."""

    def __init__(self, ligado=True):
        self.ligado = ligado and NAVEGADOR
        self.sala = None

    def entrar(self, sala, eu=""):
        self.sair()
        if not self.ligado or not sala:
            return
        try:
            import platform
            platform.window.grupoEntrar(str(sala), str(eu))
            self.sala = sala
        except Exception as e:
            print("grupo: nao entrou", e)

    def sair(self):
        if self.sala is None:
            return
        self.sala = None
        try:
            import platform
            platform.window.grupoSair()
        except Exception:
            pass

    def enviar(self, evento, dados):
        if self.sala is None:
            return
        try:
            import platform
            platform.window.grupoEnviar(evento, json.dumps(dados))
        except Exception:
            pass

    def mic(self, liga):
        """Liga ou desliga o seu microfone (os amigos te escutam)."""
        try:
            import platform
            platform.window.vozMic(bool(liga))
        except Exception:
            pass

    def estado_mic(self):
        try:
            import platform
            return str(platform.window.vozEstado())
        except Exception:
            return "desligado"

    def falando(self):
        """Os amigos que estao falando agora."""
        try:
            import platform
            return set(json.loads(str(platform.window.vozFalando() or "[]")))
        except Exception:
            return set()

    def pegar(self):
        """As mensagens que chegaram dos outros: lista de {"event": ..., "payload": {...}}."""
        if self.sala is None:
            return []
        try:
            import platform
            return json.loads(str(platform.window.grupoPegar() or "[]"))
        except Exception:
            return []


class GrupoNativo:
    """O mesmo canal ao vivo, direto do Python (app nativo, sem pagina). Ainda sem microfone."""

    def __init__(self, ligado=True):
        self.ligado, self.sala, self.canal = ligado, None, None

    def entrar(self, sala, eu=""):
        self.sair()
        if self.ligado and sala:
            self.sala = sala
            self.canal = _Canal(str(sala))

    def sair(self):
        if self.canal:
            self.canal.vivo = False
        self.sala = self.canal = None

    def enviar(self, evento, dados):
        c = self.canal
        if c and c.pronto and len(c.saida) < 200:
            c.saida.append((evento, json.loads(json.dumps(dados))))

    def pegar(self):
        c = self.canal
        if not c:
            return []
        with c.trava:
            lista, c.msgs = c.msgs, []
        return lista

    def mic(self, liga):
        pass

    def estado_mic(self):
        return "indisponivel"

    def falando(self):
        return set()


class _Canal:
    def __init__(self, sala):
        from urllib.parse import quote
        self.topico = "realtime:grupo-" + quote(sala.lower(), safe="!~*'()")
        self.vivo, self.pronto, self.msgs, self.saida = True, False, [], []
        self.trava = threading.Lock()
        threading.Thread(target=self.rodar, daemon=True).start()

    def rodar(self):
        import time
        while self.vivo:
            try:
                self.conversar()
            except Exception as e:
                print("grupo:", type(e).__name__, e)
            self.pronto = False
            self.saida = []
            if self.vivo:
                time.sleep(3)

    def conversar(self):
        import time
        import websocket
        ws = websocket.create_connection(
            SUPA_URL.replace("https", "wss") + f"/realtime/v1/websocket?apikey={SUPA_KEY}&vsn=1.0.0",
            timeout=12, sslopt={"context": contexto()})
        ref = 0

        def manda(topico, evento, corpo):
            nonlocal ref
            ref += 1
            ws.settimeout(12)
            ws.send(json.dumps({"topic": topico, "event": evento, "ref": str(ref), "payload": corpo}))
            ws.settimeout(0.02)

        try:
            manda(self.topico, "phx_join", {"config": {"broadcast": {"self": False}, "presence": {"key": ""},
                                                       "private": False}})
            batida = time.time()
            while self.vivo:
                while self.saida:
                    evento, d = self.saida.pop(0)
                    manda(self.topico, "broadcast", {"type": "broadcast", "event": evento, "payload": d})
                if time.time() - batida > 25:
                    batida = time.time()
                    manda("phoenix", "heartbeat", {})
                try:
                    txt = ws.recv()
                except websocket.WebSocketTimeoutException:
                    continue
                if not txt:
                    return
                m = json.loads(txt)
                if m.get("event") == "phx_reply" and m.get("topic") == self.topico:
                    if (m.get("payload") or {}).get("status") == "error":
                        return
                    self.pronto = True
                elif m.get("event") == "broadcast":
                    p = m.get("payload") or {}
                    if p.get("event") != "voz":
                        with self.trava:
                            self.msgs.append({"event": p.get("event"), "payload": p.get("payload") or {}})
                            del self.msgs[:-300]
        finally:
            ws.close()


Grupo = GrupoNativo if ANDROID or getattr(sys, "frozen", False) else GrupoSite
