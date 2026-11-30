"""Monta a versao de navegador: copia o jogo para versao_web/ e roda o pygbag.

Uso:  python montar_web.py          (so monta, resultado em versao_web/build/web)
      python montar_web.py --testar (monta e abre um servidor em http://localhost:8000)
"""
import os
import shutil
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(AQUI, "versao_web")

for nome in ("jogo.py", "config.py", "graficos.py", "mundo.py", "online.py", "icone.png"):
    shutil.copy2(os.path.join(AQUI, nome), os.path.join(WEB, nome))

args = [sys.executable, "-m", "pygbag", "--title", "Ultimo Sobrevivente", "--icon", "icone.png"]
if "--testar" not in sys.argv:
    args.append("--build")
args.append(WEB)
subprocess.run(args, cwd=WEB, check=True)

# ajusta a pagina: fundo preto, comeca sozinho (sem clique) e entra em tela cheia no primeiro toque
pagina = os.path.join(WEB, "build", "web", "index.html")
if os.path.exists(pagina):
    with open(pagina, encoding="utf-8") as f:
        html = f.read()
    # cada versao nova tem um "carimbo" no nome do arquivo do jogo: o navegador nao usa a versao velha guardada
    import time as _t
    carimbo = str(int(_t.time()))
    for arq_ in ("versao_web.apk", "versao_web.tar.gz"):
        html = html.replace(f'platform.fopen("{arq_}"', f'platform.fopen("{arq_}?v={carimbo}"')
    html = html.replace("ume_block : 1,", "ume_block : 0,")
    # o jogo comecava com metade do tamanho (gui_divider 2) e as vezes ficava pequeno e achatado
    html = html.replace("gui_divider : 2,", "gui_divider : 1,")
    html = html.replace("#7f7f7f", "#000000")  # o que sobra da tela fica preto (era cinza)
    # uma regra so de tamanho da pagina (eram duas, e uma desmanchava a outra)
    html = html.replace('<meta name="viewport" content="height=device-height, initial-scale=1.0">', "")
    html = html.replace('content="width=device-width, initial-scale=1.0"',
                        'content="width=device-width, initial-scale=1.0, maximum-scale=1.0, viewport-fit=cover"')
    ajuste = """
<script>
// sempre encher a tela: refaz a conta do tamanho quando a janela muda, ao entrar em tela cheia
// e algumas vezes logo depois que a pagina abre (antes do jogo saber o tamanho certo)
// O jogo fica sempre do maior tamanho que cabe (16:9). Com o TECLADO do celular aberto a janela encolhe: nessa hora
// ele NAO encolhe junto (antes ficava pela metade).
let __larg = 0, __alt = 0;
function tamanhoJanela() {
    const w = Math.round(window.innerWidth), h = Math.round(window.innerHeight);
    const e = document.activeElement;
    const digitando = e && (e.tagName === "INPUT" || e.tagName === "TEXTAREA");
    if (digitando && w === __larg && h < __alt) return [__larg, __alt];
    __larg = w; __alt = h;
    return [w, h];
}
function margens() {   // o recorte da camera do celular: os botoes nao ficam embaixo dele
    let d = document.getElementById("__margens");
    if (!d) {
        d = document.createElement("div"); d.id = "__margens";
        d.style.cssText = "position:fixed;visibility:hidden;pointer-events:none;padding-left:env(safe-area-inset-left);padding-right:env(safe-area-inset-right)";
        document.body.appendChild(d);
    }
    const c = getComputedStyle(d);
    return [parseFloat(c.paddingLeft) || 0, parseFloat(c.paddingRight) || 0];
}
function ajustarTela() {
    try {
        if (window.config) window.config.gui_divider = 1;
        const c = document.getElementById("canvas");
        if (!c || !c.width || !c.height) return;
        if (Math.abs(c.width / c.height - 1280 / 720) > 0.01) { c.width = 1280; c.height = 720; }
        const t = tamanhoJanela(), m = margens();
        const W = t[0] - m[0] - m[1], k = Math.min(W / 1280, t[1] / 720);
        let w = Math.floor(1280 * k), h = Math.floor(720 * k);
        if (window.celular && W > t[1]) {   // celular/tablet deitado: estica um pouquinho para encher a tela
            w = Math.min(Math.floor(W), Math.floor(w * 1.25));
            h = Math.min(Math.floor(t[1]), Math.floor(h * 1.12));
        }
        const por = {position: "fixed", right: "auto", bottom: "auto", margin: "0", width: w + "px", height: h + "px",
                     left: Math.floor(m[0] + (W - w) / 2) + "px", top: Math.floor((t[1] - h) / 2) + "px"};
        for (const n in por) if (c.style[n] !== por[n]) c.style[n] = por[n];
        if (window.scrollX || window.scrollY) window.scrollTo(0, 0);
    } catch (e) {}
}
["resize", "orientationchange", "pageshow", "focus"].forEach(n => window.addEventListener(n, () => {
    ajustarTela(); [60, 300, 800].forEach(ms => setTimeout(ajustarTela, ms)); }));
document.addEventListener("fullscreenchange", () => [0, 150, 500, 1200].forEach(ms => setTimeout(ajustarTela, ms)));
if (window.visualViewport) window.visualViewport.addEventListener("resize", ajustarTela);
setInterval(ajustarTela, 300);   // confere SEMPRE (antes parava depois de 30 segundos)
</script>
</body>"""
    if "function ajustarTela" not in html:
        html = html.replace("</body>", ajuste, 1)
    # contador de jogadores: cada navegador conta 1 vez (so guarda um numero, nenhum dado da pessoa)
    contador = """
<script>
window.jogadoresTotal = 0;
(function () {
    const base = "https://abacus.jasoncameron.dev/";
    // o Leandro (dono do jogo), o Claude e o piloto NAO contam: so pessoas de fora.
    // Abrir o site com ?eu=1 marca este aparelho como "da casa" para sempre.
    if (new URLSearchParams(location.search).has("eu")) localStorage.setItem("ultimo_nao_contar", "1");
    let nick = "";
    try { nick = String(JSON.parse(localStorage.getItem("ultimo_recorde") || "{}").nick || "").toLowerCase(); } catch (e) {}
    const daCasa = !!localStorage.getItem("ultimo_nao_contar") || nick.startsWith("henrique1234") || nick === "tanque de guerra" ||
                   nick.startsWith("piloto") || navigator.webdriver;
    const JA_ERAM_NOSSOS = 4;   // aparelhos nossos que ja tinham sido contados antes desta regra
    const ja = localStorage.getItem("ultimo_contado") || daCasa;
    const url = base + (ja ? "get" : "hit") + "/ultimo-sobrevivente-jogo/jogadores";
    fetch(url).then(r => r.json()).then(d => {
        if (d && d.value) {
            window.jogadoresTotal = Math.max(1, d.value - JA_ERAM_NOSSOS);
            if (!ja) localStorage.setItem("ultimo_contado", "1");
        }
    }).catch(() => {});
    // quem esta jogando AGORA: cada jogo aberto avisa "estou aqui" uma vez por minuto (so soma um numero)
    window.jogandoAgora = 0;
    function online() {
        const m = Math.floor(Date.now() / 60000);
        const k = base + "%s/ultimo-sobrevivente-jogo/on";
        if (!daCasa && localStorage.getItem("ultimo_on_minuto") !== String(m)) {  // cada aparelho conta 1 vez por minuto
            localStorage.setItem("ultimo_on_minuto", String(m));
            fetch(k.replace("%s", "hit") + m).catch(() => {});
        }
        Promise.all([m - 1, m].map(x => fetch(k.replace("%s", "get") + x).then(r => r.json()).catch(() => ({}))))
            .then(l => { window.jogandoAgora = (l[0] && l[0].value) || 0; });  // o minuto que ja terminou
    }
    online();
    setInterval(online, 60000);
})();
</script>
</body>"""
    if "jogadoresTotal" not in html:
        html = html.replace("</body>", contador, 1)
    html = html.replace("background-color:powderblue;", "background-color:#000; overflow:hidden;")
    html = html.replace('''            background: green;
            color: blue;''', '''            background: #1a1414;
            color: #e8d8c8;
            border-radius: 8px;
            left: 50%; top: 50%; transform: translate(-50%, -50%);''')
    html = html.replace("Loading, please wait ...", "Carregando o Último Sobrevivente... (na primeira vez demora uns 30 segundos)")
    extra = """
<script>
// tela cheia no primeiro clique ou tecla (o navegador so deixa depois de um toque)
function telaCheia() {
    const el = document.documentElement;
    if (!document.fullscreenElement && el.requestFullscreen) el.requestFullscreen().catch(() => {});
}
document.addEventListener("pointerdown", telaCheia, {once: true});
document.addEventListener("keydown", telaCheia, {once: true});
</script>
</body>"""
    if "function telaCheia" not in html:
        html = html.replace("</body>", extra, 1)
    # --ah = 1% da altura que aparece DE VERDADE (no Safari, "vh" conta tambem a parte atras da barra de endereco)
    altura = """<script>
(function () {
    function f() { const h = Math.min(window.innerHeight, (window.visualViewport && !document.activeElement.matches("input,textarea")
        && window.visualViewport.height) || window.innerHeight);
        document.documentElement.style.setProperty("--ah", (h / 100) + "px"); }
    function g() { try { f(); } catch (e) { document.documentElement.style.setProperty("--ah", (innerHeight / 100) + "px"); } }
    g(); ["resize", "orientationchange", "pageshow", "load"].forEach(n => addEventListener(n, g)); setInterval(g, 300);
    if (window.visualViewport) visualViewport.addEventListener("resize", g);
})();
</script>
</head>"""
    if "--ah" not in html:
        html = html.replace("</head>", altura, 1)
    # tela de carregamento com cara de jogo de zumbi (some quando o jogo aparece)
    carga = """
<div id="telacarga">
  <div class="tc-sangue"></div>
  <img src="favicon.png" class="tc-zumbi" alt="">
  <div class="tc-titulo">ÚLTIMO SOBREVIVENTE</div>
  <div class="tc-sub">um apocalipse zumbi em mundo aberto</div>
  <div class="tc-barra"><div class="tc-enche"></div></div>
  <div class="tc-txt" id="tc-txt">Carregando o jogo...</div>
  <div class="tc-aviso">Na primeira vez demora uns 30 segundos: o navegador está baixando o jogo.<br>
  Não é vírus, não precisa instalar nada.</div>
  <div class="tc-dica" id="tc-dica"></div>
</div>
<style>
#telacarga { position: fixed; inset: 0; box-sizing: border-box; padding: max(6px, env(safe-area-inset-top)) 8px max(6px, env(safe-area-inset-bottom)); z-index: 9999999; background: radial-gradient(circle at 50% 40%, #2a0d0d 0%, #0b0606 60%, #000 100%);
  display: flex; flex-direction: column; align-items: center; justify-content: center; font-family: Arial, sans-serif; color: #e8d8c8;
  overflow: hidden; }
.tc-sangue { position: absolute; top: 0; left: 0; right: 0; height: 90px; background:
  repeating-linear-gradient(90deg, #6a0000 0 18px, transparent 18px 46px); opacity: .55;
  -webkit-mask-image: linear-gradient(#000, transparent); mask-image: linear-gradient(#000, transparent); animation: pinga 4s ease-in-out infinite alternate; }
@keyframes pinga { from { height: 60px } to { height: 120px } }
.tc-zumbi { width: min(150px, calc(var(--ah, 1vh) * 22)); height: min(150px, calc(var(--ah, 1vh) * 22)); flex: none; image-rendering: pixelated; filter: drop-shadow(0 0 22px #a00);
  animation: balanca 1.6s ease-in-out infinite; }
@keyframes balanca { 0%,100% { transform: rotate(-6deg) translateY(0) } 50% { transform: rotate(6deg) translateY(-8px) } }
.tc-titulo { font-size: min(64px, 7vw, calc(var(--ah, 1vh) * 12)); line-height: 1.1; white-space: nowrap; text-align: center; font-weight: 900; color: #e3271b; letter-spacing: .04em; margin-top: min(14px, calc(var(--ah, 1vh) * 2));
  text-shadow: 4px 5px 0 #300, 0 0 26px #ff1a1a88; animation: treme 3s infinite; }
@keyframes treme { 0%,92%,100% { transform: translate(0,0) } 94% { transform: translate(-3px,2px) } 96% { transform: translate(3px,-2px) } }
.tc-sub { font-size: min(18px, calc(var(--ah, 1vh) * 4.4), 4.6vw); color: #b9a99a; margin-bottom: min(26px, calc(var(--ah, 1vh) * 3)); }
.tc-barra { width: min(520px, 80vw); height: min(18px, calc(var(--ah, 1vh) * 4.5)); flex: none; border: 2px solid #7a1a14; border-radius: 10px; background: #1a0a0a; overflow: hidden; }
.tc-enche { height: 100%; width: 0%; background: linear-gradient(90deg, #7a0d08, #e3271b); box-shadow: 0 0 14px #e3271b;
  animation: enche 32s cubic-bezier(.2,.7,.4,1) forwards; }
@keyframes enche { to { width: 96% } }
.tc-txt { margin-top: min(12px, calc(var(--ah, 1vh) * 2)); font-size: min(18px, calc(var(--ah, 1vh) * 4.6), 5vw); font-weight: bold; }
.tc-aviso { margin-top: min(10px, calc(var(--ah, 1vh) * 1.6)); padding: 0 12px; font-size: min(14px, calc(var(--ah, 1vh) * 3.7), 3.6vw); color: #a89888; text-align: center; line-height: 1.35; }
.tc-dica { margin-top: min(26px, calc(var(--ah, 1vh) * 3)); font-size: min(16px, calc(var(--ah, 1vh) * 4.2), 4.4vw); color: #f0c070; text-align: center; max-width: 80vw; min-height: 22px; }
</style>
<script>
(function () {
  const dicas = ["Dica: zumbi de costas não te vê.", "Dica: no capim alto você fica quase invisível.",
    "Dica: aperte V para abrir a mochila.", "Dica: a bancada dos bunkers melhora suas armas.",
    "Dica: deitado (T) quase ninguém te vê.", "Dica: o SHOPPING fica no meio da cidade grande.",
    "Dica: a besta não faz barulho.", "Dica: beba água! A sede mata."];
  const passos = ["Carregando o jogo...", "Acordando os zumbis...", "Espalhando armas pelo mapa...",
    "Construindo a cidade grande...", "Quase lá..."];
  let i = 0, j = 0;
  const d = document.getElementById("tc-dica"), t = document.getElementById("tc-txt");
  d.textContent = dicas[Math.floor(Math.random() * dicas.length)];
  window.__tcTimer = setInterval(() => {
    i++; d.textContent = dicas[(i + Math.floor(Math.random() * 3)) % dicas.length];
    if (j < passos.length - 1) { j++; t.textContent = passos[j]; }
  }, 5000);
  window.esconderTelaCarga = function () {
    const el = document.getElementById("telacarga");
    if (el) { el.style.transition = "opacity .6s"; el.style.opacity = "0"; setTimeout(() => el.remove(), 700); }
    clearInterval(window.__tcTimer);
  };
})();
</script>
</body>"""
    if 'id="telacarga"' not in html:
        html = html.replace("</body>", carga, 1)
    # sair do jogo: sai da tela cheia, tenta fechar a janela; se nao der, mostra uma tela de "ate logo"
    sair = """
<div id="telasair" style="display:none">
  <img src="favicon.png" alt="">
  <div class="ts-titulo">ATÉ A PRÓXIMA, SOBREVIVENTE</div>
  <div class="ts-txt">Seu jogo foi salvo.</div>
  <button id="ts-fechar">Fechar o jogo</button>
  <button id="ts-voltar">Voltar a jogar</button>
  <div class="ts-dica">Se a janela não fechar, aperte <b>Alt + F4</b>.</div>
</div>
<style>
#telasair { position: fixed; inset: 0; z-index: 99999999; background: radial-gradient(circle at 50% 40%, #2a0d0d, #000 80%);
  display: flex; flex-direction: column; align-items: center; justify-content: center; font-family: Arial, sans-serif; color: #e8d8c8; }
#telasair img { width: 120px; height: 120px; image-rendering: pixelated; filter: drop-shadow(0 0 18px #a00); }
.ts-titulo { font-size: min(44px, 9vw); font-weight: 900; color: #e3271b; margin: 14px 0 6px; text-shadow: 3px 4px 0 #300; text-align: center; }
.ts-txt { font-size: 18px; margin-bottom: 22px; }
#telasair button { font-size: 20px; font-weight: bold; padding: 12px 36px; margin: 6px; border-radius: 10px; cursor: pointer;
  background: #5a1a14; color: #f0e0d0; border: 2px solid #c0503c; min-width: 280px; }
#telasair button:hover { background: #8a2a20; }
.ts-dica { margin-top: 18px; font-size: 15px; color: #a89888; }
</style>
<script>
window.sairDoJogo = function () {
  try { if (document.fullscreenElement) document.exitFullscreen(); } catch (e) {}
  const t = document.getElementById("telasair");
  t.style.display = "flex";
  try { window.close(); } catch (e) {}
};
document.getElementById("ts-fechar").onclick = function () {
  try { window.close(); } catch (e) {}
  setTimeout(() => { document.querySelector("#telasair .ts-dica").innerHTML =
    "O navegador não deixou fechar sozinho: aperte <b>Alt + F4</b> (ou o X lá em cima)."; }, 300);
};
document.getElementById("ts-voltar").onclick = function () { location.reload(); };
</script>
</body>"""
    if 'id="telasair"' not in html:
        html = html.replace("</body>", sair, 1)
    # celular em pe: pede para deitar o celular (o jogo e largo)
    girar = """
<div id="girar"><div style="font-size:64px">📱↻</div><div>Vire o celular <b>deitado</b> para jogar</div>
<div style="font-size:16px;opacity:.75;margin-top:10px">Esquerda: joystick para andar · Direita: toque para mirar e atirar</div></div>
<style>
#girar { display: none; position: fixed; inset: 0; z-index: 999999999; background: #000; color: #fff;
  flex-direction: column; align-items: center; justify-content: center; text-align: center;
  font: 24px sans-serif; padding: 24px; }
@media (orientation: portrait) and (pointer: coarse) { #girar { display: flex; } }
</style>
</body>"""
    # toques na tela (celular): a pagina guarda onde cada dedo esta, e o jogo le isso a cada quadro
    toques = """
<style>canvas, body { touch-action: none; }</style>
<script>
(function () {
  window.toquesJSON = "[]";
  window.celular = matchMedia("(pointer: coarse)").matches || ("ontouchstart" in window && navigator.maxTouchPoints > 0);
  let viuTouch = false;
  const ponteiros = new Map();
  function tela() {
    const c = document.getElementById("canvas") || document.querySelector("canvas");
    return c ? c.getBoundingClientRect() : null;
  }
  function atualiza(ev) {   // dedos pelo "touch" (a maioria dos celulares)
    viuTouch = true;
    const r = tela();
    if (!r || !r.width) return;
    const l = [];
    for (const t of ev.touches) l.push([t.identifier, (t.clientX - r.left) / r.width, (t.clientY - r.top) / r.height]);
    window.toquesJSON = JSON.stringify(l);
  }
  function ponteiro(ev) {  // reserva: celulares que so mandam "pointer"
    if (ev.pointerType !== "touch" || viuTouch) return;
    const r = tela();
    if (!r || !r.width) return;
    if (ev.type === "pointerup" || ev.type === "pointercancel") ponteiros.delete(ev.pointerId);
    else ponteiros.set(ev.pointerId, [ev.pointerId, (ev.clientX - r.left) / r.width, (ev.clientY - r.top) / r.height]);
    window.toquesJSON = JSON.stringify([...ponteiros.values()]);
  }
  ["touchstart", "touchmove", "touchend", "touchcancel"].forEach(n =>
    window.addEventListener(n, atualiza, { capture: true, passive: true }));
  ["pointerdown", "pointermove", "pointerup", "pointercancel"].forEach(n =>
    window.addEventListener(n, ponteiro, { capture: true, passive: true }));
})();
</script>
</body>"""
    if "toquesJSON" not in html:
        html = html.replace("</body>", toques, 1)
    if 'id="girar"' not in html:
        html = html.replace("</body>", girar, 1)
    # APP NO CELULAR (Android e iPhone): o site vira um app instalavel, com icone na tela inicial,
    # abrindo em tela cheia e deitado, sem a barra do navegador
    pasta_web = os.path.dirname(pagina)
    import json as _json
    from PIL import Image as _Img
    _ic = _Img.open(os.path.join(AQUI, "icone.png")).convert("RGBA")
    for _t2 in (180, 192, 512):
        _fundo = _Img.new("RGBA", (_t2, _t2), (12, 8, 8, 255))   # fundo escuro (o iPhone nao aceita transparente)
        _i = _ic.resize((int(_t2 * 0.86),) * 2, _Img.LANCZOS)
        _fundo.alpha_composite(_i, ((_t2 - _i.width) // 2, (_t2 - _i.height) // 2))
        _fundo.convert("RGB").save(os.path.join(pasta_web, f"app-{_t2}.png"))
    with open(os.path.join(pasta_web, "manifest.json"), "w", encoding="utf-8") as f:
        _json.dump({
            "name": "Último Sobrevivente", "short_name": "Sobrevivente",
            "description": "Um apocalipse zumbi em mundo aberto",
            "start_url": "./", "scope": "./", "display": "fullscreen", "orientation": "landscape",
            "background_color": "#000000", "theme_color": "#000000",
            "icons": [{"src": "app-192.png", "sizes": "192x192", "type": "image/png"},
                      {"src": "app-512.png", "sizes": "512x512", "type": "image/png"},
                      {"src": "app-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}],
        }, f, ensure_ascii=False, indent=1)
    # "ajudante" do app: nao guarda nada velho (sempre pega a versao nova do site)
    with open(os.path.join(pasta_web, "sw.js"), "w", encoding="utf-8") as f:
        f.write("self.addEventListener('install', e => self.skipWaiting());\n"
                "self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));\n"
                "self.addEventListener('fetch', e => {});\n")
    cabeca = """
    <link rel="manifest" href="manifest.json">
    <link rel="apple-touch-icon" href="app-180.png">
    <meta name="apple-mobile-web-app-title" content="Sobrevivente">
    <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
    <meta name="theme-color" content="#000000">
</head>"""
    if 'rel="manifest"' not in html:
        html = html.replace("</head>", cabeca, 1)
    instalar = """
<div id="instalar"><div class="in-caixa">
  <img src="app-192.png" alt="">
  <div class="in-txt"><b>Instale o jogo no celular!</b><br><span id="in-como">Fica com ícone na tela, igual um app.</span></div>
  <button id="in-sim">Instalar</button><button id="in-nao">✕</button>
</div></div>
<style>
#instalar { display: none; position: fixed; left: 0; right: 0; top: 8px; z-index: 99999999; justify-content: center; }
#instalar .in-caixa { display: flex; align-items: center; gap: 10px; background: #1a1414; color: #f0e4d8;
  border: 2px solid #c8963c; border-radius: 12px; padding: 8px 10px; font: 14px sans-serif; max-width: 96vw; }
#instalar img { width: 40px; height: 40px; border-radius: 8px; }
#instalar button { border: 0; border-radius: 8px; padding: 8px 12px; font: bold 14px sans-serif; }
#in-sim { background: #c8963c; color: #1a1010; }
#in-nao { background: #3a3030; color: #ddd; }
</style>
<script>
(function () {
    if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {});
    const app = window.matchMedia("(display-mode: fullscreen)").matches ||
                window.matchMedia("(display-mode: standalone)").matches || navigator.standalone;
    const celular = window.matchMedia("(pointer: coarse)").matches;
    const noApp = navigator.userAgent.includes("UltimoSobreviventeApp");  // ja esta no app Android
    if (app || noApp || !celular || localStorage.getItem("ultimo_nao_instalar")) return;
    const ios = /iphone|ipad|ipod/i.test(navigator.userAgent) ||
                (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
    const caixa = document.getElementById("instalar");
    let pedido = null;
    function mostrar() { caixa.style.display = "flex"; }
    function fechar() { caixa.style.display = "none"; }
    document.getElementById("in-nao").onclick = e => {
        e.stopPropagation(); fechar(); localStorage.setItem("ultimo_nao_instalar", "1"); };
    document.getElementById("in-sim").onclick = e => {
        e.stopPropagation();
        if (!ios) {  // Android: baixa o APP de verdade (abre sem navegador)
            location.href = "UltimoSobrevivente.apk";
            document.getElementById("in-como").innerHTML =
                "Baixando o app... Abra o arquivo <b>UltimoSobrevivente.apk</b> e toque em <b>Instalar</b>. " +
                "Se pedir, permita <b>instalar apps desta fonte</b>.";
        }
        else if (pedido) { pedido.prompt(); pedido.userChoice.finally(() => { pedido = null; fechar(); }); }
        else if (ios) document.getElementById("in-como").innerHTML =
            "No <b>Safari</b>: toque em <b>Compartilhar</b> (quadrado com seta ↑) e depois em <b>Adicionar à Tela de Início</b>.";
        else document.getElementById("in-como").innerHTML =
            "No <b>Chrome</b>: toque nos <b>3 pontinhos ⋮</b> e depois em <b>Instalar app</b> ou <b>Adicionar à tela inicial</b>.";
    };
    window.addEventListener("beforeinstallprompt", e => { e.preventDefault(); pedido = e; mostrar(); });
    setTimeout(mostrar, 4000);   // iPhone (e Android sem o aviso): mostra o botao com o passo a passo
    window.addEventListener("appinstalled", fechar);
})();
</script>
</body>"""
    baixar = """
<script>
// salva o mundo num arquivo (vai para a pasta Downloads)
window.baixarMundo = function (texto, nome) {
    const url = URL.createObjectURL(new Blob([String(texto)], {type: "application/json"}));
    const l = document.createElement("a");
    l.href = url; l.download = String(nome);
    document.body.appendChild(l); l.click(); l.remove();
    setTimeout(() => URL.revokeObjectURL(url), 5000);
};
</script>
</body>"""
    servidor = """
<script>
// servidor do jogo (nomes unicos e amizades): o jogo pede, a resposta fica guardada ate o jogo pegar
window.supaRes = {};
window.supaRpc = function (id, fn, args) {
    fetch("https://unhrkhisgyguqiezahgf.supabase.co/rest/v1/rpc/" + fn, {method: "POST",
        headers: {"apikey": "sb_publishable_mbKUph-vCY6eXbZXoSjLTw_wBgOa7Jr", "Content-Type": "application/json"},
        body: String(args)})
      .then(r => r.text().then(t => { window.supaRes[id] = JSON.stringify({ok: r.ok, txt: t}); }))
      .catch(e => { window.supaRes[id] = JSON.stringify({ok: false, txt: JSON.stringify(String(e))}); });
};
window.supaPegar = function (id) {
    const v = window.supaRes[id];
    if (v === undefined) return "";
    delete window.supaRes[id];
    return v;
};
</script>
</body>"""
    grupo_js = """
<script>
// JOGAR JUNTO: canal ao vivo do Supabase (cada mundo e uma sala). O jogo manda e pega mensagens por aqui.
(function () {
    const URLW = "wss://unhrkhisgyguqiezahgf.supabase.co/realtime/v1/websocket?apikey=sb_publishable_mbKUph-vCY6eXbZXoSjLTw_wBgOa7Jr&vsn=1.0.0";
    let ws = null, sala = null, pronto = false, ref = 0, batida = null, msgs = [];
    function topico() { return "realtime:grupo-" + sala; }
    function abrir() {
        if (!sala) return;
        pronto = false;
        ws = new WebSocket(URLW);
        const meu = ws;
        ws.onopen = () => meu.send(JSON.stringify({topic: topico(), event: "phx_join", ref: String(++ref),
            payload: {config: {broadcast: {self: false}, presence: {key: ""}, private: false}}}));
        ws.onmessage = e => {
            const m = JSON.parse(e.data);
            if (m.event === "phx_reply" && m.topic === topico()) pronto = true;
            if (m.event === "broadcast" && m.payload) {
                const pl = m.payload.payload || {};
                if (m.payload.event === "voz") { vozSinal(pl); return; }   // conversa do microfone: fica aqui no JS
                if (m.payload.event === "pos" && pl.nick) vozViu(pl.nick);
                msgs.push({event: m.payload.event, payload: pl});
                if (msgs.length > 300) msgs.splice(0, msgs.length - 300);
            }
        };
        ws.onclose = () => { pronto = false; if (meu === ws && sala) setTimeout(() => { if (meu === ws) abrir(); }, 3000); };
        clearInterval(batida);
        batida = setInterval(() => { if (ws && ws.readyState === 1)
            ws.send(JSON.stringify({topic: "phoenix", event: "heartbeat", payload: {}, ref: String(++ref)})); }, 25000);
    }
    window.grupoEntrar = function (s, nome) { window.grupoSair(); sala = encodeURIComponent(String(s).toLowerCase());
        eu = String(nome || ""); abrir(); };
    window.grupoSair = function () { sala = null; pronto = false; clearInterval(batida); msgs = []; vozFecharTudo();
        if (ws) { const w = ws; ws = null; try { w.close(); } catch (e) {} } };
    window.grupoEnviar = function (ev, json) {
        if (!ws || !pronto || ws.readyState !== 1) return;
        ws.send(JSON.stringify({topic: topico(), event: "broadcast", ref: String(++ref),
            payload: {type: "broadcast", event: String(ev), payload: JSON.parse(String(json))}}));
    };
    window.grupoPegar = function () { const s = JSON.stringify(msgs); msgs = []; return s; };

    // ---------------- MICROFONE: a voz vai direto de um jogador para o outro (WebRTC), o canal so apresenta um ao outro
    let eu = "", mic = null, micLigado = false, estadoVoz = "desligado";
    const pares = {};   // nome do amigo -> {pc, visto, audio, pend}
    const ICE = [{urls: "stun:stun.l.google.com:19302"}, {urls: "stun:stun1.l.google.com:19302"}];
    function sinal(obj) {
        if (!ws || !pronto || ws.readyState !== 1) return;
        ws.send(JSON.stringify({topic: topico(), event: "broadcast", ref: String(++ref),
            payload: {type: "broadcast", event: "voz", payload: obj}}));
    }
    function trilha() { return micLigado && mic ? mic.getAudioTracks()[0] : null; }
    function criar(nick, ofertante) {
        const pc = new RTCPeerConnection({iceServers: ICE});
        const par = {pc, visto: Date.now(), criado: Date.now(), audio: null, pend: [], ofertante};
        pares[nick] = par;
        if (ofertante) {
            const t = pc.addTransceiver("audio", {direction: "sendrecv"});
            t.sender.replaceTrack(trilha()).catch(() => {});
        }
        pc.onicecandidate = e => { if (e.candidate) sinal({de: eu, para: nick, tipo: "ice", c: e.candidate.toJSON()}); };
        pc.ontrack = e => {
            const a = new Audio();
            a.autoplay = true;
            a.srcObject = (e.streams && e.streams[0]) || new MediaStream([e.track]);
            par.audio = a;
            a.play().catch(() => {});
        };
        pc.onconnectionstatechange = () => { if (pc.connectionState === "failed" || pc.connectionState === "closed") fechar(nick); };
        return par;
    }
    function fechar(nick) {
        const par = pares[nick];
        if (!par) return;
        delete pares[nick];
        try { par.pc.close(); } catch (e) {}
        if (par.audio) { par.audio.srcObject = null; }
    }
    function vozFecharTudo() { for (const n of Object.keys(pares)) fechar(n); }
    async function vozViu(nick) {
        if (!eu || nick === eu) return;
        const par = pares[nick];
        if (par) { par.visto = Date.now(); return; }
        if (eu < nick) {   // o de nome "menor" liga para o outro (assim os dois nao ligam ao mesmo tempo)
            const p = criar(nick, true);
            try {
                await p.pc.setLocalDescription(await p.pc.createOffer());
                sinal({de: eu, para: nick, tipo: "offer", sdp: p.pc.localDescription.sdp});
            } catch (e) { fechar(nick); }
        }
    }
    async function vozSinal(d) {
        if (!eu || d.para !== eu || !d.de) return;
        let par = pares[d.de];
        try {
            if (d.tipo === "offer") {
                if (par) fechar(d.de);
                par = criar(d.de, false);
                await par.pc.setRemoteDescription({type: "offer", sdp: d.sdp});
                const t = par.pc.getTransceivers()[0];
                if (t) { t.direction = "sendrecv"; t.sender.replaceTrack(trilha()).catch(() => {}); }
                await par.pc.setLocalDescription(await par.pc.createAnswer());
                sinal({de: eu, para: d.de, tipo: "answer", sdp: par.pc.localDescription.sdp});
                par.pend.forEach(c => par.pc.addIceCandidate(c).catch(() => {}));
                par.pend = [];
            } else if (d.tipo === "answer" && par && par.ofertante) {
                await par.pc.setRemoteDescription({type: "answer", sdp: d.sdp});
                par.pend.forEach(c => par.pc.addIceCandidate(c).catch(() => {}));
                par.pend = [];
            } else if (d.tipo === "ice" && par) {
                if (par.pc.remoteDescription) par.pc.addIceCandidate(d.c).catch(() => {});
                else par.pend.push(d.c);
            }
        } catch (e) { console.log("voz:", e); }
    }
    // amigo sumiu: desliga. Ligacao que nao pegou: tenta de novo
    setInterval(() => {
        const agora = Date.now();
        for (const n of Object.keys(pares)) {
            const p = pares[n];
            if (agora - p.visto > 10000) fechar(n);
            else if (p.ofertante && p.pc.connectionState !== "connected" && agora - p.criado > 15000) fechar(n);
        }
    }, 3000);
    // o navegador so deixa tocar som depois de um clique: a cada clique, garante que a voz dos amigos esta tocando
    document.addEventListener("pointerdown", () => {
        for (const n in pares) if (pares[n].audio && pares[n].audio.paused) pares[n].audio.play().catch(() => {});
    });
    window.vozMic = async function (liga) {
        if (liga) {
            try {
                if (!mic) {
                    estadoVoz = "pedindo";
                    mic = await navigator.mediaDevices.getUserMedia({audio: {echoCancellation: true, noiseSuppression: true}});
                }
                micLigado = true;
                estadoVoz = "ligado";
            } catch (e) { estadoVoz = "negado"; micLigado = false; return; }
        } else { micLigado = false; estadoVoz = "desligado"; }
        for (const n in pares) {
            const t = pares[n].pc.getTransceivers()[0];
            if (t) t.sender.replaceTrack(trilha()).catch(() => {});
            if (pares[n].audio) pares[n].audio.play().catch(() => {});
        }
    };
    window.vozEstado = function () { return estadoVoz; };
    // quem esta falando agora (o volume que chega de cada amigo)
    window.vozFalando = function () {
        const r = [];
        for (const n in pares) {
            try {
                const t = pares[n].pc.getTransceivers()[0];
                const f = t && t.receiver.getSynchronizationSources ? t.receiver.getSynchronizationSources() : [];
                if (f.length && f[0].audioLevel > 0.03 && Date.now() - f[0].timestamp < 600) r.push(n);
            } catch (e) {}
        }
        return JSON.stringify(r);
    };
    window.vozConectados = function () {
        return Object.keys(pares).filter(n => pares[n].pc.connectionState === "connected").length;
    };
})();
</script>
</body>"""
    if "window.grupoEntrar" not in html:
        html = html.replace("</body>", grupo_js, 1)
    if "window.supaRpc" not in html:
        html = html.replace("</body>", servidor, 1)
    if "window.baixarMundo" not in html:
        html = html.replace("</body>", baixar, 1)
    iphone = """
<div id="iphone"><div class="ip-caixa">
  <div class="ip-t">Jogue em TELA CHEIA no iPhone</div>
  <div class="ip-s">No Safari, o endereço e as abas tampam parte do jogo. Faça isto <b>antes de colocar seu nome</b>:</div>
  <div class="ip-p"><b>1.</b> Toque em <b>Compartilhar</b> (quadrado com a seta &#8593;)</div>
  <div class="ip-p"><b>2.</b> Toque em <b>Adicionar à Tela de Início</b></div>
  <div class="ip-p"><b>3.</b> Abra o jogo pelo <b>ícone novo</b></div>
  <div class="ip-s">O ícone guarda nome e mundos separados do Safari.</div>
  <button id="ip-nao">Jogar no Safari mesmo</button>
</div></div>
<style>
#iphone { display: none; position: fixed; inset: 0; z-index: 99999998; background: #000000e8; align-items: center;
  justify-content: center; font-family: Arial, sans-serif; color: #f0e4d8; padding: 4px; box-sizing: border-box; }
body.aviso-iphone #instalar { display: none !important; }
.ip-caixa { background: #1a1414; border: 2px solid #c8963c; border-radius: 14px; padding: min(16px, calc(var(--ah, 1vh) * 3)) 18px; max-width: 620px;
  max-height: calc(var(--ah, 1vh) * 98); overflow: auto; box-sizing: border-box; text-align: center; }
.ip-t { font-size: min(24px, calc(var(--ah, 1vh) * 8)); font-weight: 900; color: #ffcf70; }
.ip-s { font-size: min(14px, calc(var(--ah, 1vh) * 5.4)); color: #c8b8a8; margin: min(6px, calc(var(--ah, 1vh) * 1.5)) 0; }
.ip-p { font-size: min(18px, calc(var(--ah, 1vh) * 6.6)); margin: min(7px, calc(var(--ah, 1vh) * 1.2)) 0; text-align: left; }
#ip-nao { border: 0; border-radius: 9px; padding: min(10px, calc(var(--ah, 1vh) * 2.2)) 18px; background: #4a3a34; color: #f0e4d8;
  font: bold min(15px, calc(var(--ah, 1vh) * 5.6)) Arial; }
</style>
<script>
(function () {
    const ios = /iphone|ipod/i.test(navigator.userAgent);
    let temNome = false;
    try { temNome = !!JSON.parse(localStorage.getItem("ultimo_recorde") || "{}").nick; } catch (e) {}
    // quem ja tem nome no Safari nao ve: o icone comeca do zero e a pessoa perderia o nome
    if (!ios || navigator.standalone || temNome) return;
    const c = document.getElementById("iphone");
    c.style.display = "flex";
    document.body.classList.add("aviso-iphone");
    ["touchstart", "touchend", "pointerdown", "mousedown"].forEach(n => c.addEventListener(n, e => e.stopPropagation()));
    document.getElementById("ip-nao").onclick = e => { e.stopPropagation(); c.style.display = "none"; };
})();
</script>
</body>"""
    if 'id="iphone"' not in html:
        html = html.replace("</body>", iphone, 1)
    if 'id="instalar"' not in html:
        html = html.replace("</body>", instalar, 1)
    with open(pagina, "w", encoding="utf-8") as f:
        f.write(html)
    print("pagina ajustada: tela cheia e sem clique para comecar")
